#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-/c/Users/dhina/lemo-opuscar}
export LIB

[ -f "$LIB/core/render/video.mjs" ] || { echo "LIB not found: $LIB"; exit 1; }
cd "$LIB"

# 1. Offline int8 Kokoro voice + Whisper ASR gate + audio-driven karaoke/timeline
"$LIB/.venv/bin/python" "$HERE/gen_voice_kokoro.py" "$HERE/lines.json" "$HERE/voices"
"$LIB/.venv/bin/python" core/tts/asr_check.py "$HERE/lines.json" "$HERE/voices" --lang en
"$LIB/.venv/bin/python" "$HERE/gen_karaoke.py"

# 2. Export cue events + reading check + SRT subtitles
node core/render/events.mjs "$HERE" --size 1080x1920
node core/render/readcheck.mjs "$HERE" --size 1080x1920
"$LIB/.venv/bin/python" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_en.srt"

# 3. Render 1080x1920 @ 24fps (workers=2 safe for 16GB RAM) + mix + master -14 LUFS + blackdetect
node core/render/video.mjs "$HERE" --size 1080x1920 --fps 24 --workers 2 --out "$HERE/out/video.mp4"
"$LIB/.venv/bin/python" "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/fighter-jet-canopy-detonation-cord.mp4" 24 1
ffmpeg -v info -i "$HERE/fighter-jet-canopy-detonation-cord.mp4" -vf blackdetect=d=0.1:pix_th=0.10 -an -f null -
node core/render/still.mjs "$HERE" 13.6 --size 1080x1920 --out "$HERE" --prefix poster_
mv -f "$HERE/poster_13.6.jpg" "$HERE/poster.jpg"
