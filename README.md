# Shorts Factory — Cloud-First 3D Explainer Shorts Pipeline (v2)

Lightweight, CPU-only, semi-automated YouTube Shorts factory designed for **$0/month** free-tier cloud execution on GitHub Actions (`ubuntu-latest`), keeping your local PC free of heavy installs, Blender, Docker, or local models.

---

## Architecture Overview

1. **Workflow 01 (`01_daily_research_and_voice.yml`)** — Runs daily at `01:30 UTC` (`07:00 IST`) or manually:
   - **Job 1 (`news_discovery`, timeout `15m`)**:
     - `01a_global_radar.py`: Queries GDELT DOC 2.0, NewsData.io, Currents API, Wikimedia Top Pageviews, Hacker News, and optional Google Trends RSS / YouTube boost signals. Reddit is disabled by default (never scraped).
     - `01b_verify_candidates.py`: Enforces Tier 1 Primary + Tier 2 Independent (with verbatim syndication filtering) + Tier 3 Gemini claim ledger (`fact_check.json`). Fails closed if verified claims are insufficient.
   - **Job 2 (`script_voice_alignment`, timeout `20m`)**:
     - `02_generate_script.py`: Gemini Call #1 writes an original **85–115 word** mechanism-focused script and a complete `visual_timeline` (`veo_clip`, `closeup_crop`, `animated_diagram`, `kinetic_text`).
     - `03_verify_script.py`: Stateless Gemini Call #2 Auditor + deterministic Python validator.
     - `04_voice_and_align.py`: EasyVoice **synchronous** Kokoro-82M TTS + CPU ONNX Runtime forced alignment using **`WAV2VEC2_ASR_BASE_960H`** (`onnx-community/wav2vec2-base-960h-ONNX`, MIT license) -> generates `voiceover.mp3`, `alignment.json`, `captions.ass`, `prompts_for_flow.md`, and `manifest.json`.
     - Uploads complete pack as GitHub Actions artifact `project-pack-<project_id>` (90-day retention).

2. **Human Browser Step (Google Flow / Veo 3.1 Lite)**:
   - Open `prompts_for_flow.md` from `project-pack-<project_id>`.
   - Generate **4 portrait (`9:16`) 720p clips** (40/50 daily free credits, reserving 10 credits for 1 retry; avoid `14:00–17:00 UTC` / `7:30–10:30 PM IST` peak lockouts).
   - Ensure **SFX/ambience only (zero speech)** and **no AI text inside video**.
   - Upload `clip_01.mp4` .. `clip_04.mp4` to Google Drive `/Shorts/<project_id>/clips/`.

3. **Workflow 02 (`02_assemble_short.yml`, timeout `40m`)** — Manual `workflow_dispatch` with `project_id` and `source_run_id`:
   - Downloads `project-pack-<project_id>` from `source_run_id` using `actions/download-artifact@v4` (`github-token` + `run-id`).
   - `05_drive_sync.py`: Validates manifest/checksums and downloads `clip_01.mp4`..`clip_04.mp4` via **read-only** Google Drive Service Account, verifying portrait geometry (`height > width`).
   - `06_assemble_video.py`: Normalizes clips (`1080x1920`, `30 FPS`, `yuv420p`), renders the exact `visual_timeline` (clips, distinct crops, Pillow animated diagrams, kinetic text), ducks Veo SFX under narration via FFmpeg `sidechaincompress`, burns in `captions.ass`, and uploads `final_short.mp4` as a 90-day artifact (never writes back to personal Drive).

4. **Workflow 03 (`03_weekly_analytics_report.yml`, timeout `15m`)** — Runs Sunday `03:00 UTC`:
   - `07_weekly_analytics.py`: Queries read-only YouTube Analytics (`engagedViews`, `averageViewDuration`, `averageViewPercentage`, plus single-video retention curves) and opens a Pull Request with `reports/weekly_YYYY-WW.md` and proposed `config/playbook.json` edits.

---

## Required GitHub Secrets

**Day-1 Minimum (4 Secrets Only):** To run your first complete Short end-to-end (Workflows 01 & 02 via manual `workflow_dispatch`), you only need **`GEMINI_API_KEY`**, **`EASYVOICE_API_KEY`**, **`GDRIVE_SERVICE_ACCOUNT_JSON`**, and **`GDRIVE_ROOT_FOLDER_ID`**. GDELT, Wikimedia, Hacker News, and RSS work with zero keys, and YouTube Analytics OAuth secrets (Workflow 03) can wait until 3–5 Shorts are published.

Configure secrets in **Repository Settings -> Secrets and variables -> Actions**:

| Secret Name | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Gemini API Free Tier (Tier 3 claim ledger, Writer, stateless Auditor; defaults to `gemini-3.8-flash`, optional `GEMINI_MODEL` repo variable override) |
| `EASYVOICE_API_KEY` | EasyVoice synchronous Kokoro-82M TTS (`POST /api/v1/audio/speech`) |
| `NEWSDATA_API_KEY` | Optional NewsData.io radar source |
| `CURRENTS_API_KEY` | Optional Currents API radar source |
| `YOUTUBE_DATA_API_KEY` | Optional YouTube trending boost signal |
| `GDRIVE_SERVICE_ACCOUNT_JSON` | Read-only Google Cloud Service Account JSON key |
| `GDRIVE_ROOT_FOLDER_ID` | Drive folder ID of `/Shorts` (or its parent shared with the Service Account) |
| `YOUTUBE_OAUTH_CLIENT_ID` | YouTube Analytics read-only OAuth client ID |
| `YOUTUBE_OAUTH_CLIENT_SECRET` | YouTube Analytics read-only OAuth client secret |
| `YOUTUBE_REFRESH_TOKEN` | YouTube Analytics read-only OAuth refresh token |

---

## Google Drive Inbox Setup

1. Create a folder named `Shorts` in your Google Drive.
2. Share the `Shorts` folder (Viewer / **Read-Only** permission) with your Service Account's `client_email`.
3. Copy the folder's Drive ID from its URL into `GDRIVE_ROOT_FOLDER_ID`.
4. For each project, upload your 4 Flow clips into `/Shorts/<project_id>/clips/` as `clip_01.mp4`, `clip_02.mp4`, `clip_03.mp4`, and `clip_04.mp4`.

---

## Manual Verification Items

- **`[NEEDS MANUAL VERIFICATION]` NewsData.io Free Tier Commercial Terms:** Free tier (200 credits/day, 12h delay) is intended for testing/evaluation; confirm whether monetized YouTube channel discovery requires Currents/GDELT/Wikimedia only or a paid NewsData plan.
- **`[NEEDS MANUAL VERIFICATION]` EasyVoice Terms & Endpoint Stability:** Verify `https://easyvoice.ae/api/v1/audio/speech` free-tier daily 5,000-char quota and commercial terms for your account before scaling.
- **`[NEEDS MANUAL VERIFICATION]` Google Flow Veo 3.1 Lite Daily Credits:** Verify your Google account's daily 50-credit allowance, 10-credit 720p clip pricing, and commercial output terms in Google Flow.
- **`[NEEDS MANUAL VERIFICATION]` `onnx-community/wav2vec2-base-960h-ONNX` Model Card:** Confirm the Hugging Face repo continues to mirror `facebook/wav2vec2-base-960h` under the MIT license before production runs.
