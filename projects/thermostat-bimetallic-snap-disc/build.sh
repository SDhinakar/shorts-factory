#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-/c/Users/dhina/lemo-opuscar}
export LIB
cd "$LIB"

"$LIB/.venv/bin/python" "$HERE/gen_voice_kokoro.py" "$HERE/lines.json" "$HERE/voices"
"$LIB/.venv/bin/python" core/tts/asr_check.py "$HERE/lines.json" "$HERE/voices" --lang en
"$LIB/.venv/bin/python" "$HERE/gen_karaoke.py"
node core/render/events.mjs "$HERE" --size 1080x1920
node core/render/readcheck.mjs "$HERE" --size 1080x1920
"$LIB/.venv/bin/python" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_en.srt"
node core/render/video.mjs "$HERE" --size 1080x1920 --fps 24 --workers 2 --out "$HERE/out/video.mp4"
"$LIB/.venv/bin/python" "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/thermostat-bimetallic-snap-disc.mp4" 24 1
ffmpeg -v info -i "$HERE/thermostat-bimetallic-snap-disc.mp4" -vf blackdetect=d=0.1:pix_th=0.10 -an -f null -
node core/render/still.mjs "$HERE" 12.2 --size 1080x1920 --out "$HERE" --prefix poster_
mv -f "$HERE/poster_12.2.jpg" "$HERE/poster.jpg"
