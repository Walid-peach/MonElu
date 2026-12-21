#!/usr/bin/env bash
set -euo pipefail

IOS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCES="$IOS_DIR/Packages/MonEluAPI/Sources/MonEluAPI"
OUTPUT="$SOURCES/Generated"
TOOL_PACKAGE="$IOS_DIR/Tools/OpenAPIGenerator"

swift build -c release --package-path "$TOOL_PACKAGE" --product swift-openapi-generator >&2
generator="$(swift build -c release --package-path "$TOOL_PACKAGE" --show-bin-path)/swift-openapi-generator"

raw="$(mktemp -d)"
fresh="$(mktemp -d)"
trap 'rm -rf "$raw" "$fresh"' EXIT
if ! log="$("$generator" generate \
    --config "$SOURCES/openapi-generator-config.yaml" \
    --output-directory "$raw" \
    "$SOURCES/openapi.json" 2>&1)"; then
    echo "$log" >&2
    exit 1
fi
for file in "$raw"/*.swift; do
    sed -E '/^[[:space:]]*\/\//d' "$file" > "$fresh/$(basename "$file")"
done

if [[ "${1:-}" == "--check" ]]; then
    if ! diff -r "$fresh" "$OUTPUT" >/dev/null; then
        echo "$OUTPUT is stale: run \`make ios-api\` and commit the result." >&2
        diff -r "$fresh" "$OUTPUT" | head -40 >&2 || true
        exit 1
    fi
    echo "The generated API client matches openapi.json."
    exit 0
fi

rm -rf "$OUTPUT"
mkdir -p "$OUTPUT"
cp "$fresh"/*.swift "$OUTPUT/"
echo "Wrote $(ls "$OUTPUT" | wc -l | tr -d ' ') files to $OUTPUT"
