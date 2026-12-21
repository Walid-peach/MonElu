#!/usr/bin/env bash
set -euo pipefail

id="${1:?usage: quiet-simulator.sh SIMULATOR_UDID}"
services=(
    com.apple.siriactionsd
    com.apple.siriinferenced
    com.apple.siriknowledged
    com.apple.sirittsd
    com.apple.tipsd
    com.apple.speechmaintenanced
)

xcrun simctl bootstatus "$id" -b >/dev/null
for service in "${services[@]}"; do
    xcrun simctl spawn "$id" launchctl disable "system/$service" 2>/dev/null || true
    xcrun simctl spawn "$id" launchctl bootout "system/$service" 2>/dev/null || true
done
sudo mdutil -a -i off >/dev/null 2>&1 || true
echo "Booted $id without: ${services[*]}"
uptime
