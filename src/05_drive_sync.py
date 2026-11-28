"""Stage 05: Verify artifact pack handoff & download portrait clips from Drive (read-only)."""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import load_json, sha256_file

DRIVE_READONLY_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
REQUIRED_CLIPS = ["clip_01.mp4", "clip_02.mp4", "clip_03.mp4", "clip_04.mp4"]


def verify_pack_manifest(
    pack_dir: Path, *, expected_project_id: str, expected_source_run_id: str | None = None
) -> dict[str, Any]:
    """Validate artifact pack integrity, project_id, source_run_id, and SHA-256 checksums."""
    manifest_path = pack_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Missing manifest.json in '{pack_dir}'. Artifact project-pack-{expected_project_id} may be missing or expired."
        )

    manifest = load_json(manifest_path)
    if manifest.get("project_id") != expected_project_id:
        raise ValueError(
            f"Manifest project_id '{manifest.get('project_id')}' does not match '{expected_project_id}'."
        )

    if expected_source_run_id and str(manifest.get("workflow_run_id")) != str(expected_source_run_id):
        raise ValueError(
            f"Manifest workflow_run_id '{manifest.get('workflow_run_id')}' != source_run_id '{expected_source_run_id}'."
        )

    for fname, expected_hash in manifest.get("checksums", {}).items():
        fpath = pack_dir / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Pack file missing: {fpath}")
        actual = sha256_file(fpath)
        if actual != expected_hash:
            raise ValueError(f"Checksum mismatch for {fname}: expected {expected_hash}, got {actual}")

    return manifest


def _build_drive_service():
    raw_sa = os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw_sa:
        raise RuntimeError("GDRIVE_SERVICE_ACCOUNT_JSON secret is not set.")
    info = json.loads(raw_sa)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=DRIVE_READONLY_SCOPES
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _find_child_folder(service, parent_id: str, name: str) -> str | None:
    query = (
        f"'{parent_id}' in parents and name = '{name}' "
        "and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    )
    res = service.files().list(q=query, fields="files(id, name)", pageSize=5).execute()
    files = res.get("files", [])
    return files[0]["id"] if files else None


def resolve_clips_folder_id(service, root_folder_id: str, project_id: str) -> str:
    """Resolve /Shorts/<project_id>/clips/ whether root_folder_id is root or Shorts/."""
    shorts_id = _find_child_folder(service, root_folder_id, "Shorts")
    base_id = shorts_id or root_folder_id
    proj_id = _find_child_folder(service, base_id, project_id)
    if not proj_id:
        raise FileNotFoundError(
            f"Could not find project folder '{project_id}' under Drive folder {base_id}."
        )
    clips_id = _find_child_folder(service, proj_id, "clips")
    if not clips_id:
        raise FileNotFoundError(
            f"Could not find 'clips' folder under '/Shorts/{project_id}/'."
        )
    return clips_id


def probe_portrait_clip(clip_path: Path) -> dict[str, Any]:
    """Use ffprobe to confirm clip exists, is non-empty, and has portrait dimensions."""
    if not clip_path.exists() or clip_path.stat().st_size == 0:
        raise ValueError(f"Clip missing or empty: {clip_path}")

    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height:format=duration",
        "-of",
        "json",
        str(clip_path),
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    info = json.loads(proc.stdout)
    streams = info.get("streams", [])
    if not streams:
        raise ValueError(f"No video stream found in {clip_path}")

    width = int(streams[0].get("width", 0))
    height = int(streams[0].get("height", 0))
    duration = float(info.get("format", {}).get("duration", 0.0))
    if height <= width:
        raise ValueError(
            f"Clip {clip_path.name} is not portrait ({width}x{height}); height must exceed width."
        )
    if duration <= 0.0:
        raise ValueError(f"Clip {clip_path.name} has non-positive duration {duration}s.")

    return {"width": width, "height": height, "duration": duration}


def sync_clips_from_drive(
    pack_dir: Path,
    clips_dir: Path,
    *,
    project_id: str,
    source_run_id: str | None = None,
) -> dict[str, Any]:
    """Validate pack handoff and download clip_01..clip_04 read-only from Google Drive."""
    verify_pack_manifest(
        pack_dir, expected_project_id=project_id, expected_source_run_id=source_run_id
    )
    root_folder_id = os.environ.get("GDRIVE_ROOT_FOLDER_ID", "").strip()
    if not root_folder_id:
        raise RuntimeError("GDRIVE_ROOT_FOLDER_ID secret is not set.")

    service = _build_drive_service()
    clips_folder_id = resolve_clips_folder_id(service, root_folder_id, project_id)

    clips_dir.mkdir(parents=True, exist_ok=True)
    metadata: dict[str, Any] = {}

    for filename in REQUIRED_CLIPS:
        query = f"'{clips_folder_id}' in parents and name = '{filename}' and trashed = false"
        res = service.files().list(q=query, fields="files(id, name)", pageSize=2).execute()
        files = res.get("files", [])
        if not files:
            raise FileNotFoundError(
                f"Missing required clip '{filename}' in Drive '/Shorts/{project_id}/clips/'."
            )

        out_path = clips_dir / filename
        request = service.files().get_media(fileId=files[0]["id"])
        with out_path.open("wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()

        metadata[filename] = probe_portrait_clip(out_path)
        print(f"[INFO] Verified Drive clip {filename}: {metadata[filename]}")

    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 05: Read-only Drive Clip Sync")
    parser.add_argument("--pack-dir", type=Path, required=True)
    parser.add_argument("--clips-dir", type=Path, required=True)
    parser.add_argument("--project-id", type=str, required=True)
    parser.add_argument("--source-run-id", type=str, default=None)
    args = parser.parse_args()
    sync_clips_from_drive(
        args.pack_dir,
        args.clips_dir,
        project_id=args.project_id,
        source_run_id=args.source_run_id,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
