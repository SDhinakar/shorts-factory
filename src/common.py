"""Shared lightweight utilities for Shorts Factory cloud pipelines."""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import requests

DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_GEMINI_FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.6-flash"]
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
FAILOVER_STATUS_CODES = {429, 503}
ALLOWED_THINKING_LEVELS = {"LOW", "MEDIUM", "HIGH"}


def load_json(path: str | Path) -> Any:
    """Load and parse a UTF-8 JSON file."""
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: str | Path, data: Any) -> Path:
    """Write JSON to disk with stable formatting, creating parent directories."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return target


def sha256_file(path: str | Path) -> str:
    """Compute the SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_whitespace(text: str) -> str:
    """Collapse consecutive whitespace into single spaces and strip ends."""
    return re.sub(r"\s+", " ", text or "").strip()


def clean_headline(title: str) -> str:
    """Fix GDELT/tokenizer spacing artifacts around hyphens, decimals, and acronyms."""
    s = normalize_whitespace(title)
    if not s:
        return ""
    s = re.sub(r"(\d)\s+\.\s+(\d)", r"\1.\2", s)
    s = re.sub(r"\b([A-Za-z])\s+\.\s+(?=[A-Za-z]\b)", r"\1.", s)
    s = re.sub(r"\b([A-Za-z]\.[A-Za-z])\s+\.", r"\1.", s)
    s = re.sub(r"(?<=\d)\s+-\s+(?=[A-Za-z])", "-", s)
    s = re.sub(
        r"(?<=\w)\s+-\s+(?=(?:year|years|old|month|months|day|days|week|weeks|hour|hours|"
        r"km|mile|miles|foot|feet|inch|inches|dimensional|body|scale|time|term|deep|sea|"
        r"wide|high|long|speed|based|driven|powered|sized)\b)",
        "-",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\s+([,;:!?])", r"\1", s)
    s = re.sub(r"\s+(['’]s)\b", r"\1", s)
    return normalize_whitespace(s)


def fetch_rss_entries(
    feed_url: str,
    *,
    max_items: int = 25,
    timeout_sec: float = 10.0,
    max_retries: int = 2,
    user_agent: str = "ShortsFactory/1.0 (+https://github.com/shorts-factory)",
) -> list[dict[str, str]]:
    """Fetch and parse RSS 2.0 or Atom entries with strict timeouts and bounded retries."""
    resp = request_with_backoff(
        "GET",
        feed_url,
        headers={"User-Agent": user_agent},
        timeout_sec=timeout_sec,
        max_retries=max_retries,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"HTTP {resp.status_code} from {feed_url}")

    root = ET.fromstring(resp.text)
    raw_entries = root.findall(".//item") or root.findall(
        ".//{http://www.w3.org/2005/Atom}entry"
    )
    entries: list[dict[str, str]] = []
    for entry in raw_entries[:max_items]:
        title = clean_headline(
            entry.findtext("title")
            or entry.findtext("{http://www.w3.org/2005/Atom}title")
            or ""
        )
        link = normalize_whitespace(entry.findtext("link") or "")
        if not link:
            atom_link = entry.find("{http://www.w3.org/2005/Atom}link")
            if atom_link is not None:
                link = normalize_whitespace(atom_link.attrib.get("href", ""))
        desc = normalize_whitespace(
            re.sub(
                r"<[^>]+>",
                " ",
                entry.findtext("description")
                or entry.findtext("{http://www.w3.org/2005/Atom}summary")
                or title,
            )
        )[:400]
        pub = normalize_whitespace(
            entry.findtext("pubDate")
            or entry.findtext("{http://www.w3.org/2005/Atom}updated")
            or ""
        )
        if title and link:
            entries.append(
                {
                    "title": title,
                    "url": link,
                    "summary": desc or title,
                    "published_date": pub,
                }
            )
    return entries


def count_words(text: str) -> int:
    """Count spoken words cleanly, ignoring standalone punctuation."""
    tokens = re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text or "")
    return len(tokens)


def request_with_backoff(
    method: str,
    url: str,
    *,
    max_retries: int = 2,
    base_delay_sec: float = 1.5,
    backoff_multiplier: float = 2.0,
    max_delay_sec: float = 15.0,
    timeout_sec: float = 30.0,
    session: requests.Session | None = None,
    **kwargs: Any,
) -> requests.Response:
    """Perform an HTTP request with capped exponential backoff on 429 and 5xx responses."""
    client = session or requests
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            response = client.request(method, url, timeout=timeout_sec, **kwargs)
        except requests.RequestException as exc:
            last_exc = exc
            if attempt >= max_retries:
                raise
            delay = min(
                max_delay_sec,
                base_delay_sec * (backoff_multiplier**attempt) + random.uniform(0.0, 0.5),
            )
            print(
                f"[WARN] Request error for {url}: {exc}; retrying in {delay:.1f}s "
                f"({attempt + 1}/{max_retries}).",
                flush=True,
            )
            time.sleep(delay)
            continue

        if response.status_code not in RETRYABLE_STATUS_CODES:
            return response

        if attempt >= max_retries:
            return response

        retry_after = response.headers.get("Retry-After")
        if retry_after and retry_after.isdigit():
            delay = min(max_delay_sec, float(retry_after))
        else:
            delay = min(
                max_delay_sec,
                base_delay_sec * (backoff_multiplier**attempt) + random.uniform(0.0, 0.6),
            )
        print(
            f"[WARN] HTTP {response.status_code} from {url}; retrying in {delay:.1f}s "
            f"({attempt + 1}/{max_retries}).",
            flush=True,
        )
        time.sleep(delay)

    assert last_exc is not None
    raise last_exc


def _resolve_gemini_model_chain(
    primary_override: str | None = None,
    *,
    default_model: str | None = None,
    default_fallbacks: list[str] | None = None,
) -> list[str]:
    primary = (
        primary_override
        or (os.environ.get("GEMINI_MODEL") or "").strip()
        or default_model
        or DEFAULT_GEMINI_MODEL
    )
    raw_fallbacks = (os.environ.get("GEMINI_FALLBACK_MODELS") or "").strip()
    fallbacks = (
        [m.strip() for m in raw_fallbacks.split(",") if m.strip()]
        if raw_fallbacks
        else list(default_fallbacks if default_fallbacks is not None else DEFAULT_GEMINI_FALLBACK_MODELS)
    )
    chain: list[str] = []
    for m in [primary, *fallbacks]:
        if m and m not in chain:
            chain.append(m)
    return chain


def _supports_thinking_config(model_name: str) -> bool:
    low = model_name.lower()
    if "lite" in low or "3.5" in low:
        return False
    return any(tag in low for tag in ("3.8", "3.9", "3.6", "2.5"))


def unwrap_gemini_dict(result: Any, *, context: str = "Gemini response") -> dict[str, Any]:
    """Ensure a Gemini JSON response is a dict, unwrapping a single-element list wrapper."""
    if isinstance(result, dict):
        return result
    if isinstance(result, list) and len(result) == 1 and isinstance(result[0], dict):
        return result[0]
    raise ValueError(f"{context} expected a JSON object, got {type(result).__name__}.")


def call_gemini_json(
    prompt: str,
    *,
    system_instruction: str,
    api_key: str | None = None,
    model: str | None = None,
    default_model: str | None = None,
    default_fallbacks: list[str] | None = None,
    thinking_level: str = "LOW",
    timeout_sec: float = 120.0,
) -> Any:
    """Run a stateless Gemini REST call with 503/429 backoff and model fallback chain."""
    key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    level = (thinking_level or "").strip().upper()
    if level not in ALLOWED_THINKING_LEVELS:
        raise ValueError(
            f"Invalid thinking_level '{thinking_level}'; must be one of {sorted(ALLOWED_THINKING_LEVELS)} (never MINIMAL)."
        )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": key,
    }
    model_chain = _resolve_gemini_model_chain(
        model, default_model=default_model, default_fallbacks=default_fallbacks
    )
    last_error: Exception | None = None

    for idx, candidate_model in enumerate(model_chain):
        url = f"{GEMINI_API_BASE}/{candidate_model}:generateContent"
        generation_config: dict[str, Any] = {
            "responseMimeType": "application/json",
        }
        use_thinking = _supports_thinking_config(candidate_model)
        if use_thinking:
            generation_config["thinkingConfig"] = {"thinkingLevel": level}

        payload = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }

        print(
            f"[INFO] Calling Gemini ({candidate_model}, thinkingLevel={level if use_thinking else 'none'}, "
            f"timeout={timeout_sec:.0f}s)...",
            flush=True,
        )
        try:
            response = request_with_backoff(
                "POST",
                url,
                headers=headers,
                json=payload,
                max_retries=2,
                base_delay_sec=5.0,
                backoff_multiplier=2.4,
                max_delay_sec=15.0,
                timeout_sec=timeout_sec,
            )
        except requests.RequestException as exc:
            last_error = RuntimeError(f"Gemini request failed on {candidate_model}: {exc}")
            if idx + 1 < len(model_chain):
                print(
                    f"[WARN] {candidate_model} request error ({exc}); falling back to {model_chain[idx + 1]}...",
                    flush=True,
                )
                continue
            raise last_error from exc

        # Compatibility fallback: strip thinkingConfig cleanly if an override model rejects it with HTTP 400.
        if (
            response.status_code == 400
            and use_thinking
            and any(tok in response.text for tok in ("thinkingConfig", "thinkingLevel", "Unknown name"))
        ):
            print(
                f"[WARN] {candidate_model} rejected thinkingConfig (HTTP 400); retrying without thinkingConfig.",
                flush=True,
            )
            compat_payload = {
                **payload,
                "generationConfig": {
                    k: v for k, v in generation_config.items() if k != "thinkingConfig"
                },
            }
            response = request_with_backoff(
                "POST",
                url,
                headers=headers,
                json=compat_payload,
                max_retries=2,
                base_delay_sec=5.0,
                backoff_multiplier=2.4,
                max_delay_sec=15.0,
                timeout_sec=timeout_sec,
            )

        if response.status_code in FAILOVER_STATUS_CODES or response.status_code >= 500:
            last_error = RuntimeError(
                f"Gemini API error HTTP {response.status_code} on {candidate_model}: {response.text[:400]}"
            )
            if idx + 1 < len(model_chain):
                print(
                    f"[WARN] {candidate_model} returned HTTP {response.status_code}; "
                    f"falling back to {model_chain[idx + 1]}...",
                    flush=True,
                )
                continue
            raise last_error

        if response.status_code >= 400:
            raise RuntimeError(
                f"Gemini API error HTTP {response.status_code} on {candidate_model}: {response.text[:400]}"
            )

        body = response.json()
        candidates = body.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"Gemini ({candidate_model}) returned no candidates: {body}")

        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = "".join(part.get("text", "") for part in parts).strip()
        if not raw_text:
            raise RuntimeError(f"Gemini ({candidate_model}) candidate contained empty text.")

        # Strip accidental markdown fences if model emitted them despite responseMimeType.
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.DOTALL).strip()
        return json.loads(cleaned)

    assert last_error is not None
    raise last_error


def check_actions_minutes_budget(
    *,
    github_token: str | None = None,
    owner: str | None = None,
    soft_limit_minutes: int = 1800,
    hard_cap_minutes: int = 2000,
) -> dict[str, Any]:
    """Check GitHub Actions monthly minutes budget if billing API is reachable."""
    token = github_token or os.environ.get("GITHUB_TOKEN", "").strip()
    repo_owner = owner or os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip()
    if not token or not repo_owner:
        return {"checked": False, "within_budget": True, "reason": "No token/owner"}

    url = f"https://api.github.com/users/{repo_owner}/settings/billing/actions"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    try:
        resp = request_with_backoff("GET", url, headers=headers, max_retries=1, timeout_sec=15)
    except requests.RequestException as exc:
        return {"checked": False, "within_budget": True, "reason": str(exc)}

    if resp.status_code != 200:
        return {
            "checked": False,
            "within_budget": True,
            "reason": f"Billing API HTTP {resp.status_code} (scope may be absent)",
        }

    data = resp.json()
    used = int(data.get("total_minutes_used", 0))
    return {
        "checked": True,
        "minutes_used": used,
        "soft_limit_minutes": soft_limit_minutes,
        "hard_cap_minutes": hard_cap_minutes,
        "within_budget": used < soft_limit_minutes,
    }
