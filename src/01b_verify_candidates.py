"""Stage 01b: 3-Tier candidate verification and atomic claim ledger (fact_check.json)."""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import (
    call_gemini_json,
    load_json,
    normalize_whitespace,
    request_with_backoff,
    save_json,
)


def _domain_matches(url: str, allowed_domains: list[str]) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith(f".{d}") for d in allowed_domains)


def text_similarity(text_a: str, text_b: str) -> float:
    """Measure normalized text similarity to detect verbatim press-release syndication."""
    a = normalize_whitespace(text_a).lower()
    b = normalize_whitespace(text_b).lower()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _query_gdelt_for_domains(
    topic_title: str, domains: list[str], maxrecords: int = 15
) -> list[dict[str, Any]]:
    keywords = re.findall(r"[A-Za-z0-9]{4,}", topic_title)[:5]
    if not keywords:
        return []
    kw_expr = " ".join(keywords)
    domain_expr = " OR ".join(f"domain:{d}" for d in domains)
    query = f"({kw_expr}) ({domain_expr})"
    params = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "timespan": "7d",
        "maxrecords": maxrecords,
    }
    try:
        resp = request_with_backoff(
            "GET",
            "https://api.gdeltproject.org/api/v2/doc/doc",
            params=params,
            timeout_sec=20,
        )
        if resp.status_code != 200:
            return []
        return resp.json().get("articles", [])
    except Exception:  # noqa: BLE001
        return []


def collect_tier_evidence(
    candidate: dict[str, Any], sources_cfg: dict[str, Any]
) -> dict[str, Any]:
    """Gather Tier 1 primary and Tier 2 independent outlet evidence for a candidate."""
    tier1_domains = [
        d for entry in sources_cfg["tier1_primary"] for d in entry["domains"]
    ]
    tier2_domains = [
        d for entry in sources_cfg["tier2_independent"] for d in entry["domains"]
    ]

    tier1_hits: list[dict[str, Any]] = []
    tier2_hits: list[dict[str, Any]] = []

    for ev in candidate.get("evidence_items", []):
        url = ev.get("url", "")
        record = {
            "url": url,
            "title": ev.get("title", ""),
            "snippet": ev.get("summary", ev.get("title", "")),
            "published_date": ev.get("published_date", ""),
        }
        if _domain_matches(url, tier1_domains):
            tier1_hits.append(record)
        elif _domain_matches(url, tier2_domains):
            tier2_hits.append(record)

    if not tier1_hits:
        for art in _query_gdelt_for_domains(candidate["topic_title"], tier1_domains):
            tier1_hits.append(
                {
                    "url": art.get("url", ""),
                    "title": art.get("title", ""),
                    "snippet": art.get("title", ""),
                    "published_date": art.get("seendate", ""),
                }
            )

    if not tier2_hits:
        for art in _query_gdelt_for_domains(candidate["topic_title"], tier2_domains):
            tier2_hits.append(
                {
                    "url": art.get("url", ""),
                    "title": art.get("title", ""),
                    "snippet": art.get("title", ""),
                    "published_date": art.get("seendate", ""),
                }
            )

    # Filter out Tier 2 hits that are verbatim syndications of Tier 1 text.
    max_sim = float(
        sources_cfg.get("verification_rules", {}).get("syndication_similarity_max", 0.72)
    )
    non_syndicated_t2: list[dict[str, Any]] = []
    for t2 in tier2_hits:
        t2_text = f"{t2.get('title', '')} {t2.get('snippet', '')}"
        is_syndicated = any(
            text_similarity(t2_text, f"{t1.get('title', '')} {t1.get('snippet', '')}")
            > max_sim
            and len(normalize_whitespace(t2_text)) > 120
            for t1 in tier1_hits
        )
        if not is_syndicated:
            non_syndicated_t2.append(t2)

    return {
        "tier1": tier1_hits[:5],
        "tier2": non_syndicated_t2[:5],
    }


def extract_claim_ledger(
    candidate: dict[str, Any], evidence: dict[str, Any]
) -> list[dict[str, Any]]:
    """Tier 3: Ask Gemini to extract atomic claims strictly grounded in Tier 1 & Tier 2 evidence."""
    system_instruction = (
        "You are a strict science and journalism fact-checking clerk. "
        "Extract atomic factual claims ONLY from the provided Tier 1 and Tier 2 evidence. "
        "Never invent facts or URLs. Return valid JSON."
    )
    prompt = (
        f"Topic: {candidate['topic_title']}\n\n"
        f"Tier 1 Primary Evidence:\n{evidence['tier1']}\n\n"
        f"Tier 2 Independent Evidence:\n{evidence['tier2']}\n\n"
        "Return JSON with key 'claims', an array of objects with fields:\n"
        "- claim_id (string, e.g. 'c1')\n"
        "- claim (concise atomic factual statement)\n"
        "- source_url (must match one of the provided URLs)\n"
        "- published_date (string from evidence or 'UNKNOWN')\n"
        "- tier (integer 1 or 2)\n"
        "- status ('VERIFIED' | 'HYPOTHESIS' | 'REJECTED')\n"
    )
    result = call_gemini_json(prompt, system_instruction=system_instruction, temperature=0.1)
    claims = result.get("claims", [])
    valid_urls = {item["url"] for item in evidence["tier1"] + evidence["tier2"]}
    sanitized: list[dict[str, Any]] = []
    for idx, cl in enumerate(claims, start=1):
        status = str(cl.get("status", "REJECTED")).upper()
        if status not in {"VERIFIED", "HYPOTHESIS", "REJECTED"}:
            status = "REJECTED"
        src_url = cl.get("source_url", "")
        if src_url not in valid_urls:
            status = "REJECTED"
        sanitized.append(
            {
                "claim_id": cl.get("claim_id") or f"c{idx}",
                "claim": normalize_whitespace(cl.get("claim", "")),
                "source_url": src_url,
                "published_date": cl.get("published_date", "UNKNOWN"),
                "tier": int(cl.get("tier", 2)),
                "status": status,
            }
        )
    return sanitized


def verify_candidates(
    config_dir: Path, work_dir: Path, *, project_id: str | None = None
) -> dict[str, Any]:
    """Select the #1 candidate passing all 3 tiers and write fact_check.json."""
    sources_cfg = load_json(config_dir / "sources.json")
    radar = load_json(work_dir / "radar_candidates.json")
    min_verified = int(
        sources_cfg.get("verification_rules", {}).get("min_verified_claims", 3)
    )

    for candidate in radar.get("candidates", []):
        evidence = collect_tier_evidence(candidate, sources_cfg)
        if not evidence["tier1"] or not evidence["tier2"]:
            print(
                f"[INFO] Candidate '{candidate['topic_title']}' rejected: "
                f"tier1={len(evidence['tier1'])}, tier2={len(evidence['tier2'])}."
            )
            continue

        claims = extract_claim_ledger(candidate, evidence)
        verified_count = sum(1 for c in claims if c["status"] == "VERIFIED")
        if verified_count < min_verified:
            print(
                f"[INFO] Candidate '{candidate['topic_title']}' failed Tier 3: "
                f"verified_claims={verified_count} < {min_verified}."
            )
            continue

        slug = re.sub(r"[^a-z0-9]+", "-", candidate["topic_title"].lower()).strip("-")[:32]
        pid = project_id or f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d')}-{slug}"
        fact_check = {
            "project_id": pid,
            "verified_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "topic_title": candidate["topic_title"],
            "candidate_id": candidate["candidate_id"],
            "platforms": candidate.get("platforms", []),
            "tier1_sources": evidence["tier1"],
            "tier2_sources": evidence["tier2"],
            "claims": claims,
            "verified_claim_count": verified_count,
            "verification_passed": True,
        }
        save_json(work_dir / "fact_check.json", fact_check)
        print(f"[INFO] Selected '{candidate['topic_title']}' ({pid}) with {verified_count} verified claims.")
        return fact_check

    raise RuntimeError(
        "Fail-closed: no candidate passed Tier 1 + Tier 2 + Tier 3 verification."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 01b: 3-Tier Verification")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    parser.add_argument("--project-id", type=str, default=None)
    args = parser.parse_args()
    verify_candidates(args.config_dir, args.work_dir, project_id=args.project_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
