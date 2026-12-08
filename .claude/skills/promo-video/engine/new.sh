#!/bin/bash
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
DIR="${1:?usage: new.sh VIDEO_DIR [template]}"
TEMPLATE="${2:-sample}"
SRC="$SKILL/templates/$TEMPLATE"
[ -d "$SRC" ] || SRC="$SKILL/examples/$TEMPLATE"
[ -d "$SRC" ] || { echo "No template or example named $TEMPLATE"; exit 1; }
mkdir -p "$DIR"
for f in slides.json script.json; do
  if [ -e "$DIR/$f" ]; then echo "keep existing $DIR/$f"; else cp "$SRC/$f" "$DIR/$f"; fi
done
[ -e "$DIR/.gitignore" ] || printf 'build/\nvo/\n*.mp4\n.env\n' > "$DIR/.gitignore"
echo "scaffolded $DIR from $TEMPLATE: edit slides.json and script.json, then run"
echo "  $SKILL/engine/build.sh $DIR"
