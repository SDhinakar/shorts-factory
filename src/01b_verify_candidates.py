"""Stage 01b: 3-Tier candidate verification and atomic claim ledger (fact_check.json)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urljoin, urlparse

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import (
    call_gemini_json,
    clean_headline,
    fetch_rss_entries,
    load_json,
    normalize_whitespace,
    request_with_backoff,
    save_json,
)

HTTP_TIMEOUT_SEC = 10
USER_AGENT = "ShortsFactoryVerifier/1.0 (+https://github.com/shorts-factory)"

KEYWORD_STOPWORDS = {
    "about", "after", "all", "and", "are", "around", "buried", "but", "can", "could",
    "discover", "discovers", "discovered", "discovery", "find", "finds", "for", "found",
    "from", "had", "has", "have", "how", "into", "just", "make", "makes", "more", "most",
    "near", "new", "newly", "not", "one", "our", "out", "over", "problem", "research",
    "researchers", "reveal", "reveals", "revealed", "says", "scientist", "scientists",
    "show", "shows", "study", "system", "that", "the", "their", "them", "they", "this",
    "through", "turn", "turns", "turned", "twist", "two", "under", "using", "was", "were",
    "what", "when", "where", "which", "while", "who", "why", "with", "year", "years",
    "you", "your",
}


class _LinkExtractor(HTMLParser):
    """Lightweight stdlib HTML anchor extractor."""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        for k, v in attrs:
            if k.lower() == "href" and v:
                self.hrefs.append(v.strip())


def extract_core_keywords(title: str, *, max_keywords: int = 6) -> list[str]:
    """Normalize headline spacing and extract 4-6 core keywords/entities."""
    cleaned = clean_headline(title)
    # Strip trailing outlet attribution like " - BBC News"
    cleaned = re.split(r"\s+[—–-]\s+(?=[A-Z][\w\s.]{1,30}$)", cleaned, maxsplit=1)[0]
    raw_tokens = re.findall(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", cleaned)

    scored: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    for idx, tok in enumerate(raw_tokens):
        low = tok.lower()
        if len(low) < 3 and not re.match(r"^[A-Za-z]?\d", tok):
            continue
        if low in KEYWORD_STOPWORDS or low in seen:
            continue
        seen.add(low)
        priority = 0
        if tok[0].isupper() and idx > 0:
            priority += 3
        if "-" in tok or "." in tok or any(ch.isdigit() for ch in tok):
            priority += 2
        if len(low) >= 6:
            priority += 1
        scored.append((priority, -idx, tok))

    scored.sort(reverse=True)
    chosen = [tok for _, _, tok in scored[:max_keywords]]
    if len(chosen) < 4:
        for tok in raw_tokens:
            low = tok.lower()
            if len(low) >= 3 and low not in seen and low not in {"the", "and", "for", "with"}:
                seen.add(low)
                chosen.append(tok)
            if len(chosen) >= 4:
                break
    return chosen[:max_keywords]


def _domain_matches(
    url: str, allowed_domains: list[str], allowed_suffixes: list[str] | None = None
) -> bool:
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return False
    if any(host == d or host.endswith(f".{d}") for d in allowed_domains):
        return True
    if allowed_suffixes:
        return any(host.endswith(suf.lower()) for suf in allowed_suffixes)
    return False


def text_similarity(text_a: str, text_b: str) -> float:
    """Measure normalized text similarity to detect verbatim press-release syndication."""
    a = normalize_whitespace(text_a).lower()
    b = normalize_whitespace(text_b).lower()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def load_rss_cache(sources_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch configured Tier-1 and Tier-2 RSS feeds once per run into an in-memory cache."""
    rss_cfg = sources_cfg.get("radar", {}).get("tier_rss_feeds", {})
    if not rss_cfg.get("enabled", True):
        return []

    cached: list[dict[str, Any]] = []
    for feed in rss_cfg.get("feeds", []):
        feed_url = feed.get("url", "")
        feed_name = feed.get("name", feed_url)
        if not feed_url:
            continue
        try:
            for entry in fetch_rss_entries(
                feed_url,
                max_items=25,
                timeout_sec=HTTP_TIMEOUT_SEC,
                max_retries=2,
                user_agent=USER_AGENT,
            ):
                cached.append(
                    {
                        **entry,
                        "snippet": entry.get("summary") or entry.get("title", ""),
                        "tier_hint": int(feed.get("tier", 2)),
                        "resolver": "cached_rss",
                    }
                )
        except Exception as exc:  # noqa: BLE001
            print(f"[DEBUG] Cached RSS '{feed_name}' miss: {exc}")
    print(f"[INFO] Loaded {len(cached)} cached RSS entries once for Stage 01b verification.")
    return cached


def extract_outbound_tier1_links(
    candidate: dict[str, Any],
    tier1_domains: list[str],
    tier1_suffixes: list[str],
) -> list[dict[str, Any]]:
    """Fetch candidate article HTML and extract outbound links to Tier-1 studies/agencies."""
    hits: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    headers = {"User-Agent": USER_AGENT}

    candidate_urls: list[str] = []
    for ev in candidate.get("evidence_items", []):
        u = ev.get("url", "")
        host = (urlparse(u).hostname or "").lower()
        if u.startswith("http") and "wikipedia.org" not in host and "trends.google.com" not in host:
            if u not in candidate_urls:
                candidate_urls.append(u)

    for page_url in candidate_urls[:2]:
        try:
            resp = request_with_backoff(
                "GET", page_url, headers=headers, timeout_sec=HTTP_TIMEOUT_SEC, max_retries=1
            )
            if resp.status_code >= 400 or "html" not in resp.headers.get("Content-Type", "text/html").lower():
                print(f"[DEBUG] HTML outbound check skipped for {page_url}: HTTP {resp.status_code}")
                continue
            parser = _LinkExtractor()
            parser.feed(resp.text[:250_000])
            for raw_href in parser.hrefs:
                abs_url = urljoin(page_url, raw_href)
                if not abs_url.startswith("http") or abs_url in seen_urls:
                    continue
                if _domain_matches(abs_url, tier1_domains, tier1_suffixes):
                    seen_urls.add(abs_url)
                    hits.append(
                        {
                            "url": abs_url,
                            "title": f"Primary source linked from {urlparse(page_url).hostname}",
                            "snippet": candidate.get("topic_title", ""),
                            "published_date": "",
                            "resolver": "html_outbound",
                        }
                    )
        except Exception as exc:  # noqa: BLE001
            print(f"[DEBUG] HTML outbound fetch miss for {page_url}: {exc}")
    return hits[:5]


def search_google_news_rss(
    keywords: list[str],
    tier1_domains: list[str],
    tier1_suffixes: list[str],
    tier2_domains: list[str],
    *,
    query_cache: dict[str, tuple[list[dict[str, Any]], list[dict[str, Any]]]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Resolve Tier-1 and Tier-2 matches via Google News RSS search using <source url>."""
    if not keywords:
        return [], []
    query_str = " ".join(keywords)
    if query_cache is not None and query_str in query_cache:
        return query_cache[query_str]

    url = (
        f"https://news.google.com/rss/search?q={quote_plus(query_str)}"
        "&hl=en-US&gl=US&ceid=US:en"
    )
    t1_hits: list[dict[str, Any]] = []
    t2_hits: list[dict[str, Any]] = []
    try:
        resp = request_with_backoff(
            "GET", url, headers={"User-Agent": USER_AGENT}, timeout_sec=HTTP_TIMEOUT_SEC, max_retries=2
        )
        if resp.status_code >= 400:
            print(f"[DEBUG] Google News RSS returned HTTP {resp.status_code} for '{query_str}'.")
            return [], []
        root = ET.fromstring(resp.text)
        for item in root.findall(".//item")[:20]:
            title = clean_headline(item.findtext("title") or "")
            link = normalize_whitespace(item.findtext("link") or "")
            pub = normalize_whitespace(item.findtext("pubDate") or "")
            source_el = item.find("source")
            source_url = normalize_whitespace(source_el.attrib.get("url", "")) if source_el is not None else ""
            check_url = source_url or link
            record = {
                "url": link or source_url,
                "source_domain_url": source_url,
                "title": title,
                "snippet": title,
                "published_date": pub,
                "resolver": "google_news_rss",
            }
            if _domain_matches(check_url, tier1_domains, tier1_suffixes) or _domain_matches(link, tier1_domains, tier1_suffixes):
                t1_hits.append(record)
            elif _domain_matches(check_url, tier2_domains) or _domain_matches(link, tier2_domains):
                t2_hits.append(record)
    except Exception as exc:  # noqa: BLE001
        print(f"[DEBUG] Google News RSS search miss for '{query_str}': {exc}")

    if query_cache is not None:
        query_cache[query_str] = (t1_hits, t2_hits)
    return t1_hits, t2_hits


def search_crossref_works(keywords: list[str]) -> list[dict[str, Any]]:
    """Query Crossref API for peer-reviewed DOIs matching >= 2 core keywords."""
    if not keywords:
        return []
    query_str = " ".join(keywords)
    url = "https://api.crossref.org/works"
    params = {"query": query_str, "rows": 3}
    hits: list[dict[str, Any]] = []
    kw_low = [k.lower() for k in keywords]
    try:
        resp = request_with_backoff(
            "GET",
            url,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout_sec=HTTP_TIMEOUT_SEC,
            max_retries=2,
        )
        if resp.status_code >= 400:
            print(f"[DEBUG] Crossref returned HTTP {resp.status_code} for '{query_str}'.")
            return []
        items = resp.json().get("message", {}).get("items", [])
        for work in items:
            titles = work.get("title") or []
            paper_title = clean_headline(titles[0]) if titles else ""
            abstract = normalize_whitespace(re.sub(r"<[^>]+>", " ", work.get("abstract") or ""))
            haystack = f"{paper_title} {abstract}".lower()
            overlap = sum(1 for k in kw_low if k in haystack)
            if overlap < 2:
                continue
            doi = work.get("DOI", "")
            work_url = work.get("URL") or (f"https://doi.org/{doi}" if doi else "")
            if not work_url:
                continue
            pub_parts = (work.get("published", {}).get("date-parts") or [[]])[0]
            pub_str = "-".join(str(p) for p in pub_parts) if pub_parts else ""
            hits.append(
                {
                    "url": work_url,
                    "title": paper_title or f"Crossref DOI {doi}",
                    "snippet": (abstract[:300] or paper_title),
                    "published_date": pub_str,
                    "resolver": "crossref",
                }
            )
    except Exception as exc:  # noqa: BLE001
        print(f"[DEBUG] Crossref search miss for '{query_str}': {exc}")
    return hits


def match_cached_rss(
    keywords: list[str],
    rss_cache: list[dict[str, Any]],
    tier1_domains: list[str],
    tier1_suffixes: list[str],
    tier2_domains: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Match candidate keywords against preloaded in-memory RSS feed cache."""
    if not keywords or not rss_cache:
        return [], []
    kw_low = [k.lower() for k in keywords]
    t1_hits: list[dict[str, Any]] = []
    t2_hits: list[dict[str, Any]] = []
    for entry in rss_cache:
        title = entry.get("title", "")
        summary_or_snippet = entry.get("snippet") or entry.get("summary", "")
        url = entry.get("url", "")
        if not url:
            continue
        haystack = f"{title} {summary_or_snippet}".lower()
        overlap = sum(1 for k in kw_low if k in haystack)
        if overlap < 2:
            continue
        normalized_entry = {
            "url": url,
            "title": title,
            "snippet": summary_or_snippet or title,
            "published_date": entry.get("published_date", ""),
            "resolver": entry.get("resolver", "cached_rss"),
        }
        if _domain_matches(url, tier1_domains, tier1_suffixes):
            t1_hits.append(normalized_entry)
        elif _domain_matches(url, tier2_domains):
            t2_hits.append(normalized_entry)
    return t1_hits, t2_hits


def _query_gdelt_for_domains(
    keywords: list[str],
    domains: list[str],
    maxrecords: int = 10,
    *,
    gdelt_state: dict[str, bool] | None = None,
) -> list[dict[str, Any]]:
    if not keywords or (gdelt_state and gdelt_state.get("disabled")):
        return []
    kw_expr = " ".join(keywords[:5])
    domain_expr = " OR ".join(f"domain:{d}" for d in domains[:10])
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
            timeout_sec=HTTP_TIMEOUT_SEC,
            max_retries=1,
        )
        if resp.status_code == 429 or resp.status_code >= 500:
            print(
                f"[WARN] GDELT lookup returned HTTP {resp.status_code} for '{kw_expr}'; "
                "disabling further GDELT fallbacks for this run.",
                flush=True,
            )
            if gdelt_state is not None:
                gdelt_state["disabled"] = True
            return []
        if resp.status_code != 200:
            print(f"[DEBUG] GDELT lookup HTTP {resp.status_code} for '{kw_expr}'.", flush=True)
            return []
        return resp.json().get("articles", [])
    except Exception as exc:  # noqa: BLE001
        print(
            f"[WARN] GDELT lookup timed out/failed for '{kw_expr}' ({exc}); "
            "disabling further GDELT fallbacks for this run.",
            flush=True,
        )
        if gdelt_state is not None:
            gdelt_state["disabled"] = True
        return []


def collect_tier_evidence(
    candidate: dict[str, Any],
    sources_cfg: dict[str, Any],
    *,
    rss_cache: list[dict[str, Any]] | None = None,
    gnews_cache: dict[str, tuple[list[dict[str, Any]], list[dict[str, Any]]]] | None = None,
    gdelt_state: dict[str, bool] | None = None,
    enable_network_lookups: bool = True,
) -> dict[str, Any]:
    """Gather Tier 1 primary and Tier 2 independent outlet evidence for a candidate."""
    tier1_domains = [
        d for entry in sources_cfg["tier1_primary"] for d in entry["domains"]
    ]
    tier1_suffixes = list(sources_cfg.get("tier1_suffixes", [".edu"]))
    tier2_domains = [
        d for entry in sources_cfg["tier2_independent"] for d in entry["domains"]
    ]

    cleaned_title = clean_headline(candidate["topic_title"])
    keywords = extract_core_keywords(cleaned_title, max_keywords=6)
    print(f"[INFO] Verifying '{cleaned_title}' | keywords={keywords}")

    tier1_hits: list[dict[str, Any]] = []
    tier2_hits: list[dict[str, Any]] = []
    seen_t1: set[str] = set()
    seen_t2: set[str] = set()

    def _add_t1(items: list[dict[str, Any]]) -> None:
        for it in items:
            u = it.get("url", "")
            if u and u not in seen_t1:
                seen_t1.add(u)
                tier1_hits.append(it)

    def _add_t2(items: list[dict[str, Any]]) -> None:
        for it in items:
            u = it.get("url", "")
            if u and u not in seen_t2:
                seen_t2.add(u)
                tier2_hits.append(it)

    # 1. Inspect existing radar evidence_items
    for ev in candidate.get("evidence_items", []):
        url = ev.get("url", "")
        record = {
            "url": url,
            "title": clean_headline(ev.get("title", "")),
            "snippet": normalize_whitespace(ev.get("summary", ev.get("title", ""))),
            "published_date": ev.get("published_date", ""),
            "resolver": "radar_evidence",
        }
        if _domain_matches(url, tier1_domains, tier1_suffixes):
            _add_t1([record])
        elif _domain_matches(url, tier2_domains):
            _add_t2([record])

    # 2. Match against in-memory cached Tier-1 / Tier-2 RSS feeds
    if rss_cache:
        rss_t1, rss_t2 = match_cached_rss(
            keywords, rss_cache, tier1_domains, tier1_suffixes, tier2_domains
        )
        _add_t1(rss_t1)
        _add_t2(rss_t2)

    if enable_network_lookups:
        # 3. Extract outbound Tier-1 study/agency links from candidate article HTML
        if not tier1_hits:
            _add_t1(extract_outbound_tier1_links(candidate, tier1_domains, tier1_suffixes))

        # 4. Query Google News RSS for matching Tier-1 & Tier-2 outlets
        if not tier1_hits or not tier2_hits:
            gn_t1, gn_t2 = search_google_news_rss(
                keywords,
                tier1_domains,
                tier1_suffixes,
                tier2_domains,
                query_cache=gnews_cache,
            )
            _add_t1(gn_t1)
            _add_t2(gn_t2)

        # 5. Query Crossref API for primary peer-reviewed paper DOIs
        if not tier1_hits:
            _add_t1(search_crossref_works(keywords))

        # 6. Fast GDELT fallback only if still missing Tier 1 or Tier 2 (circuit-broken on timeout/429)
        if gdelt_state is None:
            gdelt_state = {"disabled": False}
        if not tier1_hits and not gdelt_state.get("disabled"):
            _add_t1(
                [
                    {
                        "url": art.get("url", ""),
                        "title": clean_headline(art.get("title", "")),
                        "snippet": clean_headline(art.get("title", "")),
                        "published_date": art.get("seendate", ""),
                        "resolver": "gdelt",
                    }
                    for art in _query_gdelt_for_domains(
                        keywords, tier1_domains, gdelt_state=gdelt_state
                    )
                ]
            )
        if not tier2_hits and not gdelt_state.get("disabled"):
            _add_t2(
                [
                    {
                        "url": art.get("url", ""),
                        "title": clean_headline(art.get("title", "")),
                        "snippet": clean_headline(art.get("title", "")),
                        "published_date": art.get("seendate", ""),
                        "resolver": "gdelt",
                    }
                    for art in _query_gdelt_for_domains(
                        keywords, tier2_domains, gdelt_state=gdelt_state
                    )
                ]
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
        if is_syndicated:
            print(f"[DEBUG] Rejected syndicated Tier-2 hit: {t2.get('url')}")
        else:
            non_syndicated_t2.append(t2)

    final_t1 = tier1_hits[:5]
    final_t2 = non_syndicated_t2[:5]
    t1_summary = [f"{h.get('resolver')}:{h.get('url')}" for h in final_t1]
    t2_summary = [
        f"{h.get('resolver')}:{h.get('source_domain_url') or h.get('url')}"
        for h in final_t2
    ]
    print(f"[INFO] Tier lookup result -> Tier1={t1_summary} | Tier2={t2_summary}")
    return {
        "tier1": final_t1,
        "tier2": final_t2,
    }


def _compact_evidence_items(items: list[dict[str, Any]], limit: int, max_snippet_chars: int = 1000) -> list[dict[str, str]]:
    compact: list[dict[str, str]] = []
    for item in items[:limit]:
        raw_snippet = item.get("snippet") or item.get("summary") or item.get("title") or ""
        compact.append(
            {
                "url": str(item.get("url", "")),
                "title": str(item.get("title", ""))[:240],
                "snippet": normalize_whitespace(str(raw_snippet))[:max_snippet_chars],
                "published_date": str(item.get("published_date", "UNKNOWN")),
            }
        )
    return compact


def extract_claim_ledger(
    candidate: dict[str, Any], evidence: dict[str, Any]
) -> list[dict[str, Any]]:
    """Tier 3: Ask Gemini to extract atomic claims strictly grounded in capped Tier 1 & Tier 2 evidence."""
    t1_compact = _compact_evidence_items(evidence.get("tier1", []), limit=3, max_snippet_chars=1000)
    t2_compact = _compact_evidence_items(evidence.get("tier2", []), limit=2, max_snippet_chars=1000)

    system_instruction = (
        "You are a strict science and journalism fact-checking clerk. "
        "Extract atomic factual claims ONLY from the provided Tier 1 and Tier 2 evidence. "
        "Never invent facts or URLs. Return valid JSON."
    )
    prompt = (
        f"Topic: {clean_headline(candidate['topic_title'])}\n\n"
        f"Tier 1 Primary Evidence (max 3):\n{json.dumps(t1_compact, ensure_ascii=False)}\n\n"
        f"Tier 2 Independent Evidence (max 2):\n{json.dumps(t2_compact, ensure_ascii=False)}\n\n"
        "Return JSON with key 'claims', an array of objects with fields:\n"
        "- claim_id (string, e.g. 'c1')\n"
        "- claim (concise atomic factual statement)\n"
        "- source_url (must match one of the provided URLs)\n"
        "- published_date (string from evidence or 'UNKNOWN')\n"
        "- tier (integer 1 or 2)\n"
        "- status ('VERIFIED' | 'HYPOTHESIS' | 'REJECTED')\n"
    )
    result = call_gemini_json(
        prompt,
        system_instruction=system_instruction,
        default_model="gemini-3.5-flash-lite",
        default_fallbacks=["gemini-3.8-flash", "gemini-3.6-flash"],
        thinking_level="LOW",
    )
    if isinstance(result, list):
        if len(result) == 1 and isinstance(result[0], dict) and "claims" in result[0]:
            claims = result[0].get("claims", [])
        else:
            claims = result
    elif isinstance(result, dict):
        claims = result.get("claims", [])
    else:
        raise ValueError(
            f"Tier 3 claim ledger expected JSON list or dict, got {type(result).__name__}."
        )
    if not isinstance(claims, list):
        raise ValueError(f"Tier 3 'claims' field must be a list, got {type(claims).__name__}.")

    valid_urls = {item["url"] for item in t1_compact + t2_compact}
    sanitized: list[dict[str, Any]] = []
    for idx, cl in enumerate(claims, start=1):
        if not isinstance(cl, dict):
            continue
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
                "tier": int(cl.get("tier") or 2),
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

    rss_cache = load_rss_cache(sources_cfg)
    gnews_cache: dict[str, tuple[list[dict[str, Any]], list[dict[str, Any]]]] = {}
    gdelt_state = {"disabled": False}

    for candidate in radar.get("candidates", []):
        evidence = collect_tier_evidence(
            candidate,
            sources_cfg,
            rss_cache=rss_cache,
            gnews_cache=gnews_cache,
            gdelt_state=gdelt_state,
            enable_network_lookups=True,
        )
        if not evidence["tier1"] or not evidence["tier2"]:
            print(
                f"[INFO] Candidate '{clean_headline(candidate['topic_title'])}' rejected: "
                f"tier1={len(evidence['tier1'])}, tier2={len(evidence['tier2'])}."
            )
            continue

        claims = extract_claim_ledger(candidate, evidence)
        verified_count = sum(1 for c in claims if c["status"] == "VERIFIED")
        if verified_count < min_verified:
            print(
                f"[INFO] Candidate '{clean_headline(candidate['topic_title'])}' failed Tier 3: "
                f"verified_claims={verified_count} < {min_verified}."
            )
            continue

        cleaned_topic = clean_headline(candidate["topic_title"])
        slug = re.sub(r"[^a-z0-9]+", "-", cleaned_topic.lower()).strip("-")[:32]
        pid = project_id or f"{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d')}-{slug}"
        fact_check = {
            "project_id": pid,
            "verified_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "topic_title": cleaned_topic,
            "candidate_id": candidate["candidate_id"],
            "platforms": candidate.get("platforms", []),
            "tier1_sources": evidence["tier1"],
            "tier2_sources": evidence["tier2"],
            "claims": claims,
            "verified_claim_count": verified_count,
            "verification_passed": True,
        }
        save_json(work_dir / "fact_check.json", fact_check)
        print(f"[INFO] Selected '{cleaned_topic}' ({pid}) with {verified_count} verified claims.")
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
