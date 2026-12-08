"""Automated YouTube Data API v3 Shorts uploader with OAuth token caching and history logging."""
import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TOKEN = os.path.join(WORKSPACE_ROOT, "client_secrets", "token.json")
DEFAULT_HISTORY = os.path.join(WORKSPACE_ROOT, "projects", "history.json")
CORE_DIR = os.path.dirname(os.path.abspath(__file__))
if CORE_DIR not in sys.path:
    sys.path.insert(0, CORE_DIR)
from vault import atomic_write_json  # noqa: E402


class HeadlessAuthError(RuntimeError):
    """Raised when headless OAuth credentials are missing or require interactive re-auth."""


def find_client_secret(explicit_path=None):
    if explicit_path:
        if os.path.exists(explicit_path):
            return explicit_path
        raise FileNotFoundError(f"Client secrets file not found: {explicit_path}")
    secrets_dir = os.path.join(WORKSPACE_ROOT, "client_secrets")
    candidates = sorted(
        glob.glob(os.path.join(secrets_dir, "client_secret*.json"))
        + glob.glob(os.path.join(secrets_dir, "oauth*.json"))
    )
    if not candidates:
        raise FileNotFoundError(
            f"No OAuth client_secret*.json found in {secrets_dir}. "
            "Download Desktop App OAuth credentials from Google Cloud Console and place them there."
        )
    return candidates[0]


def load_metadata(project_dir):
    for fname in ("METADATA.json", "production.json"):
        p = os.path.join(project_dir, fname)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            return p, data
    raise FileNotFoundError(f"Neither METADATA.json nor production.json found in {project_dir}")


def resolve_video_path(project_dir, meta):
    slug = meta.get("slug") or os.path.basename(os.path.abspath(project_dir))
    explicit = meta.get("video_file") or meta.get("video_path")
    if explicit:
        vp = explicit if os.path.isabs(explicit) else os.path.join(project_dir, explicit)
        if os.path.exists(vp):
            return vp
    fallback = os.path.join(project_dir, f"{slug}.mp4")
    if os.path.exists(fallback):
        return fallback
    mp4s = [p for p in glob.glob(os.path.join(project_dir, "*.mp4")) if os.path.basename(p) != "video.mp4"]
    if mp4s:
        return mp4s[0]
    raise FileNotFoundError(f"Master MP4 not found in {project_dir}")


def get_credentials(token_path, client_secret_path, headless=False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if os.path.exists(token_path):
        # Preserve originally granted scopes so refresh succeeds even if SCOPES expanded later.
        creds = Credentials.from_authorized_user_file(token_path)

    if creds and not creds.valid and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            os.makedirs(os.path.dirname(token_path), exist_ok=True)
            with open(token_path, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
        except Exception as exc:
            if headless:
                raise HeadlessAuthError(f"OAuth token refresh failed: {exc}") from exc
            creds = None

    if headless:
        if not creds or not creds.valid:
            raise HeadlessAuthError("OAuth token missing or invalid for headless upload.")
        if creds.scopes and "https://www.googleapis.com/auth/youtube.upload" not in creds.scopes:
            raise HeadlessAuthError("OAuth token missing youtube.upload scope.")
        return creds

    if not creds or not creds.valid or (creds.scopes and not set(SCOPES).issubset(set(creds.scopes))):
        secret_file = find_client_secret(client_secret_path)
        flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
        creds = flow.run_local_server(port=0)
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return creds


def update_history(history_path, project_dir, slug, video_id, privacy, title):
    os.makedirs(os.path.dirname(history_path), exist_ok=True)
    if os.path.exists(history_path):
        with open(history_path, encoding="utf-8") as f:
            hist = json.load(f)
    else:
        hist = {"completed_topics": []}

    topics = hist.setdefault("completed_topics", [])
    url = f"https://youtu.be/{video_id}"
    now_iso = datetime.now(timezone.utc).isoformat()
    rel_path = os.path.relpath(os.path.abspath(project_dir), WORKSPACE_ROOT).replace("\\", "/")

    matched = False
    for entry in topics:
        if entry.get("slug") == slug or entry.get("path") == rel_path:
            entry["path"] = rel_path
            entry.pop("last_error", None)
            entry["status"] = "uploaded"
            entry["youtube_id"] = video_id
            entry["youtube_url"] = url
            entry["privacy_status"] = privacy
            entry["uploaded_at"] = now_iso
            matched = True
            break
    if not matched:
        topics.append({
            "slug": slug,
            "path": rel_path,
            "title": title,
            "status": "uploaded",
            "youtube_id": video_id,
            "youtube_url": url,
            "privacy_status": privacy,
            "uploaded_at": now_iso,
        })

    atomic_write_json(history_path, hist)

    vault_path = os.path.join(WORKSPACE_ROOT, "projects", "topics_vault.json")
    if os.path.exists(vault_path):
        try:
            with open(vault_path, encoding="utf-8") as f:
                vdata = json.load(f)
            for item in vdata.get("topics", []):
                if item.get("slug") == slug:
                    item["upload_status"] = "uploaded"
            atomic_write_json(vault_path, vdata)
        except Exception:
            pass


def upload_project(project_dir, privacy=None, token_path=DEFAULT_TOKEN, client_secret=None, history_path=DEFAULT_HISTORY, dry_run=False, headless=False):
    project_dir = os.path.abspath(project_dir)
    meta_path, meta = load_metadata(project_dir)
    video_path = resolve_video_path(project_dir, meta)
    slug = meta.get("slug") or os.path.basename(project_dir)

    title = meta["title"]
    description = meta.get("description", "")
    tags = meta.get("tags", [])
    category_id = str(meta.get("category_id", "28"))
    final_privacy = privacy or meta.get("privacy_status", "public")
    if final_privacy not in ("public", "unlisted", "private"):
        raise ValueError(f"Invalid privacy status: {final_privacy}")

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": final_privacy,
            "selfDeclaredMadeForKids": bool(meta.get("made_for_kids", False)),
        },
    }

    if dry_run:
        size_mb = os.path.getsize(video_path) / (1024 * 1024)
        srt_path = os.path.join(project_dir, meta.get("subtitles_file", "subtitles_en.srt"))
        print(f"[DRY-RUN] Metadata: {meta_path}")
        print(f"[DRY-RUN] Video:    {video_path} ({size_mb:.2f} MB)")
        print(f"[DRY-RUN] SRT:      {srt_path} (exists={os.path.exists(srt_path)})")
        print(f"[DRY-RUN] Payload:  {json.dumps(body, indent=2)}")
        return None

    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    try:
        creds = get_credentials(token_path, client_secret, headless=headless)
    except HeadlessAuthError as exc:
        print(f"OAuth re-auth required: run manual login on return ({exc})", file=sys.stderr)
        return None

    youtube = build("youtube", "v3", credentials=creds)

    media = MediaFileUpload(video_path, chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = req.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    url = f"https://youtu.be/{video_id}"
    print(f"VIDEO_ID={video_id}")
    print(f"YOUTUBE_URL={url}")

    # Attempt poster.jpg thumbnail upload cleanly without failing main upload on unverified accounts
    poster_path = os.path.join(project_dir, meta.get("poster_file", "poster.jpg"))
    if os.path.exists(poster_path):
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(poster_path),
            ).execute()
            print(f"Uploaded thumbnail: {poster_path}")
        except Exception as exc:
            print(f"Thumbnail skipped (account verification may be required): {exc}", file=sys.stderr)

    # Attempt .srt closed captions upload cleanly without failing main upload on scope/quota issues
    srt_path = os.path.join(project_dir, meta.get("subtitles_file", "subtitles_en.srt"))
    if os.path.exists(srt_path):
        try:
            youtube.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "language": "en",
                        "name": "English",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(srt_path, mimetype="application/octet-stream"),
            ).execute()
            print(f"Uploaded captions: {srt_path}")
        except Exception as exc:
            print(f"Captions skipped (scope/quota or re-auth may be required): {exc}", file=sys.stderr)

    update_history(history_path, project_dir, slug, video_id, final_privacy, title)
    print(f"Logged upload to {history_path}")
    return video_id


def upload_pending(privacy="unlisted", token_path=DEFAULT_TOKEN, client_secret=None, history_path=DEFAULT_HISTORY, dry_run=False):
    if not os.path.exists(history_path):
        print(f"No history file found at {history_path}; nothing pending.")
        return []

    with open(history_path, encoding="utf-8") as f:
        hist = json.load(f)

    pending = [e for e in hist.get("completed_topics", []) if not e.get("youtube_id")]
    if not pending:
        print("No pending projects without youtube_id.")
        return []

    if not dry_run:
        try:
            get_credentials(token_path, client_secret, headless=True)
        except HeadlessAuthError as exc:
            print(f"OAuth re-auth required: run manual login on return ({exc})", file=sys.stderr)
            return []

    uploaded_ids = []
    for entry in pending:
        rel_or_abs = entry.get("path") or os.path.join("projects", entry["slug"])
        proj_dir = rel_or_abs if os.path.isabs(rel_or_abs) else os.path.join(WORKSPACE_ROOT, rel_or_abs)
        if not os.path.isdir(proj_dir):
            print(f"[SKIP] Missing project directory: {proj_dir}", file=sys.stderr)
            continue
        print(f"=== Uploading pending project: {entry.get('slug')} ({proj_dir}) ===")
        try:
            vid = upload_project(
                proj_dir,
                privacy=privacy,
                token_path=token_path,
                client_secret=client_secret,
                history_path=history_path,
                dry_run=dry_run,
                headless=True,
            )
            if vid:
                uploaded_ids.append(vid)
        except Exception as exc:
            print(f"[ERROR] Upload failed for {entry.get('slug')}: {exc}", file=sys.stderr)
    return uploaded_ids


def main():
    ap = argparse.ArgumentParser(description="Upload rendered 9:16 Shorts to YouTube using METADATA.json.")
    ap.add_argument("project_dir", nargs="?", help="Project directory containing <slug>.mp4 and METADATA.json")
    ap.add_argument("--all-pending", action="store_true", help="Upload all projects in history.json missing youtube_id sequentially (headless)")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default=None, help="Override privacyStatus")
    ap.add_argument("--token", default=DEFAULT_TOKEN, help="Cached OAuth token path")
    ap.add_argument("--client-secrets", default=None, help="Explicit client_secret JSON path")
    ap.add_argument("--history", default=DEFAULT_HISTORY, help="Path to projects/history.json")
    ap.add_argument("--headless", action="store_true", help="Fail cleanly without launching interactive OAuth browser")
    ap.add_argument("--dry-run", action="store_true", help="Validate files and print payload without uploading")
    args = ap.parse_args()

    if args.all_pending:
        upload_pending(
            privacy=args.privacy or "unlisted",
            token_path=args.token,
            client_secret=args.client_secrets,
            history_path=args.history,
            dry_run=args.dry_run,
        )
        return

    if not args.project_dir:
        ap.error("project_dir is required unless --all-pending is passed")

    upload_project(
        args.project_dir,
        privacy=args.privacy,
        token_path=args.token,
        client_secret=args.client_secrets,
        history_path=args.history,
        dry_run=args.dry_run,
        headless=args.headless,
    )


if __name__ == "__main__":
    main()
