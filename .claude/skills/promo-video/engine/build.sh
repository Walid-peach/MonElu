#!/bin/bash
set -euo pipefail
ENGINE="$(cd "$(dirname "$0")" && pwd)"
DIR="$(cd "${1:?usage: build.sh VIDEO_DIR}" && pwd)"
PY="${PROMO_PY:-}"
if [ -z "$PY" ]; then
  REPO="$(cd "$ENGINE/../../../.." && pwd)"
  for c in "$REPO/venv/bin/python3" "$HOME/Desktop/MonElu/venv/bin/python3" python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "import numpy, scipy" 2>/dev/null; then PY="$c"; break; fi
  done
fi
[ -n "$PY" ] || { echo "Need a python3 with numpy and scipy: set PROMO_PY"; exit 1; }
B="$DIR/build"
mkdir -p "$B"
OUT="$DIR/$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1])).get('output','video'))" "$DIR/slides.json").mp4"

VOICE=1
"$PY" "$ENGINE/voiceover.py" "$DIR" status || VOICE=0
"$PY" "$ENGINE/voiceover.py" "$DIR" timing
node "$ENGINE/render.js" "$DIR" events
"$PY" "$ENGINE/music.py" "$B/events.json" "$B/music_mix.wav"
AUDIO="$B/music_mix.wav"
if [ "$VOICE" = 1 ]; then
  "$PY" "$ENGINE/voiceover.py" "$DIR" mix "$B/music_mix.wav" "$B/final_audio.wav"
  AUDIO="$B/final_audio.wav"
else
  echo "Building with music only: run voiceover.py $DIR generate for the missing clips"
fi
node "$ENGINE/render.js" "$DIR" video
ffmpeg -loglevel error -y -i "$B/silent.mp4" -i "$AUDIO" -c:v copy \
  -af "lowpass=f=15000,loudnorm=I=-16:TP=-1.5:LRA=9" -ar 48000 -c:a aac -b:a 192k \
  -shortest -movflags +faststart "$OUT"
rm "$B/silent.mp4"
echo "built $OUT"
"$PY" "$ENGINE/check.py" "$DIR" "$OUT"
