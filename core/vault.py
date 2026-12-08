"""Never-repeat topic vault enforcing unique slugs and core mechanical principles across Shorts."""
import argparse
import json
import os
import re
import tempfile
from datetime import datetime, timezone

WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_VAULT = os.path.join(WORKSPACE_ROOT, "projects", "topics_vault.json")
DEFAULT_COMPETITOR_VAULT = os.path.join(WORKSPACE_ROOT, "projects", "competitor_vault.json")

FORBIDDEN_REPEAT_KEYWORDS = {
    "ratchet",
    "pawl",
    "shark-fin",
    "conical",
    "taper",
    "bayonet",
    "detonation",
    "explosive cord",
    "plug-type",
    "plug wedge",
    "inertia",
    "clutch drum",
    "microswitch",
    "comb plate",
    "glycerin",
    "glass bulb",
}


def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def load_vault(vault_path=DEFAULT_VAULT):
    if not os.path.exists(vault_path):
        return {"topics": []}
    with open(vault_path, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("topics", [])
    return data


def atomic_write_text(path, text):
    """Write text atomically via a same-directory temp file + fsync + os.replace."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".tmp", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, abs_path)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise


def atomic_write_json(path, data, indent=2, ensure_ascii=False):
    """Serialize JSON atomically via temp file + fsync + os.replace to prevent 0-byte corruption."""
    payload = json.dumps(data, indent=indent, ensure_ascii=ensure_ascii)
    atomic_write_text(path, payload)


def save_vault(data, vault_path=DEFAULT_VAULT):
    atomic_write_json(vault_path, data)


def check_unique_topic(slug, core_principle, allow_existing_slug=False, vault_path=DEFAULT_VAULT):
    """Raise ValueError if slug or core_principle repeats an existing topic in the vault."""
    data = load_vault(vault_path)
    new_toks = _tokens(core_principle)
    if not new_toks:
        raise ValueError("core_principle must be non-empty")

    for item in data["topics"]:
        existing_slug = item.get("slug", "")
        if existing_slug == slug:
            if allow_existing_slug:
                continue
            raise ValueError(f"Duplicate slug in topics_vault.json: '{slug}'")

        existing_principle = item.get("core_principle", "")
        if existing_principle.strip().lower() == core_principle.strip().lower():
            raise ValueError(
                f"Duplicate core_principle '{core_principle}' already used by '{existing_slug}'"
            )

        ex_toks = _tokens(existing_principle)
        if ex_toks and new_toks:
            overlap = len(new_toks & ex_toks) / min(len(new_toks), len(ex_toks))
            if overlap >= 0.75:
                raise ValueError(
                    f"core_principle '{core_principle}' overlaps ({overlap:.0%}) with '{existing_slug}' ({existing_principle})"
                )

    lower_cp = core_principle.lower()
    for kw in FORBIDDEN_REPEAT_KEYWORDS:
        if kw in lower_cp:
            raise ValueError(
                f"Forbidden repeated principle keyword '{kw}' in core_principle '{core_principle}'"
            )
    return True


def upsert_topic(entry, vault_path=DEFAULT_VAULT):
    """Insert or update a topic entry in projects/topics_vault.json."""
    data = load_vault(vault_path)
    topics = data["topics"]
    slug = entry["slug"]
    now_iso = datetime.now(timezone.utc).isoformat()

    for existing in topics:
        if existing.get("slug") == slug:
            for k, v in entry.items():
                if v is not None:
                    existing[k] = v
            existing.setdefault("created_at", now_iso)
            save_vault(data, vault_path)
            return existing

    check_unique_topic(slug, entry["core_principle"], vault_path=vault_path)
    record = {
        "slug": slug,
        "title": entry["title"],
        "core_principle": entry["core_principle"],
        "domain": entry["domain"],
        "hook_angle": entry["hook_angle"],
        "created_at": entry.get("created_at") or now_iso,
        "upload_status": entry.get("upload_status", "awaiting_approval"),
    }
    for opt_k in ("tts_voice", "visual_aesthetic", "narrative_archetype"):
        if entry.get(opt_k):
            record[opt_k] = entry[opt_k]
    topics.append(record)
    save_vault(data, vault_path)
    return record


def set_upload_status(slug, status, vault_path=DEFAULT_VAULT):
    data = load_vault(vault_path)
    for item in data["topics"]:
        if item.get("slug") == slug:
            item["upload_status"] = status
            save_vault(data, vault_path)
            return item
    raise KeyError(f"Topic '{slug}' not found in {vault_path}")


def load_competitor_vault(competitor_path=DEFAULT_COMPETITOR_VAULT):
    if not os.path.exists(competitor_path):
        return {"benchmarks": {}, "videos": []}
    with open(competitor_path, encoding="utf-8") as f:
        return json.load(f)


def score_topic_demand(text, tags=None, domain="", competitor_path=DEFAULT_COMPETITOR_VAULT, vault_path=DEFAULT_VAULT):
    """Cross-reference candidate topic against competitor_vault.json & domain_weights to rank viral demand."""
    comp = load_competitor_vault(competitor_path)
    vault = load_vault(vault_path)

    cand_tokens = _tokens(" ".join([text or "", domain or ""] + list(tags or [])))
    matched_videos = []
    kw_demand = comp.get("benchmarks", {}).get("keyword_demand", {})
    keyword_score = sum(kw_demand.get(tok, 0) for tok in cand_tokens)

    for v in comp.get("videos", []):
        vtoks = _tokens(v.get("title", "")) | set(v.get("keywords", []))
        overlap = cand_tokens & vtoks
        if overlap:
            matched_videos.append({
                "video_id": v.get("video_id"),
                "view_count": int(v.get("view_count", 0)),
                "overlap": sorted(overlap),
            })

    matched_videos.sort(key=lambda m: m["view_count"], reverse=True)
    top_views = matched_videos[0]["view_count"] if matched_videos else 0
    domain_weight = float(vault.get("domain_weights", {}).get(domain, {}).get("weight", 1.0))
    # Composite normalized score balancing competitor viral proof and own domain performance
    demand_score = round((keyword_score / 1_000_000.0 + top_views / 2_000_000.0) * domain_weight, 4)

    return {
        "demand_score": demand_score,
        "domain_weight": domain_weight,
        "top_benchmark_views": top_views,
        "matched_keywords": sorted({kw for m in matched_videos for kw in m["overlap"]}),
        "matched_count": len(matched_videos),
    }


def prioritize_topic_candidates(candidates, vault_path=DEFAULT_VAULT, competitor_path=DEFAULT_COMPETITOR_VAULT):
    """Filter out repeats via check_unique_topic and sort remaining candidates by competitor demand score."""
    ranked = []
    for cand in candidates:
        slug = cand["slug"]
        cp = cand["core_principle"]
        try:
            check_unique_topic(slug, cp, vault_path=vault_path)
        except ValueError:
            continue
        score = score_topic_demand(
            " ".join([cand.get("title", ""), cand.get("hook_angle", ""), slug.replace("-", " ")]),
            tags=cand.get("tags", []),
            domain=cand.get("domain", ""),
            competitor_path=competitor_path,
            vault_path=vault_path,
        )
        ranked.append({**cand, **score})

    ranked.sort(key=lambda x: (x["demand_score"], x["domain_weight"]), reverse=True)
    return ranked


def main():
    ap = argparse.ArgumentParser(description="Inspect and validate the never-repeat Shorts topic vault.")
    ap.add_argument("--list", action="store_true", help="List all topics in projects/topics_vault.json")
    ap.add_argument("--check", nargs=2, metavar=("SLUG", "CORE_PRINCIPLE"), help="Check uniqueness of slug + core_principle")
    ap.add_argument("--vault", default=DEFAULT_VAULT, help="Path to topics_vault.json")
    args = ap.parse_args()

    if args.list:
        data = load_vault(args.vault)
        print(f"Vault entries: {len(data['topics'])}")
        for t in data["topics"]:
            print(f"  - {t['slug']} | {t['core_principle']} | {t['domain']} | {t['upload_status']}")
        return

    if args.check:
        slug, cp = args.check
        check_unique_topic(slug, cp, vault_path=args.vault)
        print(f"OK: '{slug}' ({cp}) is unique.")
        return

    ap.print_help()


if __name__ == "__main__":
    main()
