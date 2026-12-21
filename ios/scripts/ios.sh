#!/usr/bin/env bash
# The only build entry point for the iOS app (ADR-041). The root Makefile's
# ios-* targets call this; agents and CI never call xcodebuild directly.
#
#   ios.sh generate   generate MonElu.xcworkspace from Project.swift
#   ios.sh build      build the app for the Simulator
#   ios.sh test [TARGET...]
#                     run the tests of `app` and of each named package on the
#                     Simulator; every target when none is named
#   ios.sh run        build, install and launch the app in the Simulator
#   ios.sh flow NAME  build, install, and run maestro/NAME.yaml in each
#                     appearance, saving its screenshots to build/screenshots/NAME/
#   ios.sh smoke      every flow in SMOKE_FLOWS, as ios.yml runs them
#   ios.sh store      run maestro/store.yaml on a Simulator of an accepted App
#                     Store display size, with a clean status bar, and write
#                     the upload set to build/screenshots/store/app-store/
#   ios.sh device     sign, build, install and launch on the plugged-in iPhone
#
# IOS_SIMULATOR_ID picks a Simulator by UDID. Otherwise each checkout gets its
# own, named after it and cloned on first use from a per-machine template, so
# parallel worktrees never install over each other's app (#469).
# IOS_APPEARANCES lists the appearances flows run in: "light dark" by default.
set -euo pipefail

IOS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$IOS_DIR"

# Build products live outside the repository: the checkout may sit in an
# iCloud-synced folder, whose extended attributes make codesign refuse the
# bundle ("resource fork, Finder information, or similar detritus not
# allowed"). Keyed by checkout path so parallel worktrees never share one.
CHECKOUT_KEY="$(printf '%s' "$IOS_DIR" | shasum | cut -c1-12)"
BUILD_ROOT="${IOS_BUILD_ROOT:-$HOME/Library/Caches/MonElu-ios/$CHECKOUT_KEY}"
DERIVED_DATA="$BUILD_ROOT/DerivedData"

# The device and runtime the snapshot references are rendered on (ios.yml
# pins the same pair); another one renders text differently.
SIMULATOR_DEVICE="${IOS_SIMULATOR_DEVICE:-iPhone 18 Pro}"
SIMULATOR_RUNTIME="${IOS_SIMULATOR_RUNTIME:-com.apple.CoreSimulator.SimRuntime.iOS-27-0}"
LOOPING_SERVICES=(
    com.apple.siriactionsd
    com.apple.siriinferenced
    com.apple.siriknowledged
    com.apple.sirittsd
    com.apple.tipsd
    com.apple.speechmaintenanced
)

tuist() {
    if ! command -v mise >/dev/null 2>&1; then
        echo "mise is required to run the pinned Tuist (brew install mise)." >&2
        exit 1
    fi
    mise install --quiet
    mise exec -- tuist "$@"
}

# Prints the UDID of the available Simulator named $1, if any.
simulator_named() {
    xcrun simctl list devices available | awk -v name="$1" '
        index($0, "    " name " (") == 1 {
            if (match($0, /[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}/)) {
                print substr($0, RSTART, RLENGTH)
                exit
            }
        }'
}

# True when the Simulator $1 has reached its home screen at least once. A
# device that has only been created, or booted briefly, still has minutes of
# first-boot work ahead, and so do its clones.
has_finished_first_boot() {
    [[ -e "$HOME/Library/Developer/CoreSimulator/Devices/$1/data/Library/Preferences/com.apple.springboard.plist" ]]
}

# One Simulator per machine that has finished its first boot; each checkout's
# own Simulator is a clone of it, which boots in seconds. A brand-new device
# spends many minutes on that first boot, and on this runtime a clone of one
# that has not finished it does the same work again.
template_id() {
    local device="${1:-$SIMULATOR_DEVICE}" name="${2:-MonElu template}" id candidate
    id="$(simulator_named "$name")"
    [[ -n "$id" ]] && { echo "$id"; return; }
    if ! xcrun simctl list runtimes | grep -q "$SIMULATOR_RUNTIME"; then
        echo "The iOS runtime the snapshots need is missing ($SIMULATOR_RUNTIME)." >&2
        echo "Install it with: xcodebuild -downloadPlatform iOS" >&2
        exit 1
    fi
    # Prefer a device of that model that has already been used and is shut
    # down: a clone needs its source shut down, and one that is booted may
    # be in use. simctl's text listing cannot be filtered by runtime; its JSON
    # is keyed by it.
    for candidate in $(xcrun simctl list devices available -j | /usr/bin/python3 -c '
import json, sys
runtime, device = sys.argv[1], sys.argv[2]
for d in json.load(sys.stdin)["devices"].get(runtime, []):
    if d["name"] == device and d["state"] == "Shutdown":
        print(d["udid"])
' "$SIMULATOR_RUNTIME" "$device"); do
        if has_finished_first_boot "$candidate"; then
            id="$(xcrun simctl clone "$candidate" "$name")"
            echo "Created \"$name\" from $device ($candidate)." >&2
            echo "$id"
            return
        fi
    done
    # None: boot a new one until it reaches its home screen, once per machine.
    id="$(xcrun simctl create "$name" "$device" "$SIMULATOR_RUNTIME")"
    echo "Creating \"$name\" ($device); its first boot is slow, once per machine." >&2
    echo "(Shutting down a used $device first lets it be cloned instead.)" >&2
    xcrun simctl boot "$id"
    local waited=0
    until has_finished_first_boot "$id"; do
        sleep 10
        waited=$((waited + 10))
        if [[ "$waited" -ge 1800 ]]; then
            echo "\"$name\" did not reach its home screen in 30 minutes." >&2
            exit 1
        fi
    done
    xcrun simctl shutdown "$id"
    echo "$id"
}

simulator_id() {
    if [[ -n "${IOS_SIMULATOR_ID:-}" ]]; then
        echo "$IOS_SIMULATOR_ID"
        return
    fi
    checkout_simulator "MonElu $CHECKOUT_KEY"
}

# Prints the UDID of the Simulator named $1, cloning it on first use from the
# template of device $2 (the snapshot device by default) named $3.
checkout_simulator() {
    local name="$1" id template
    id="$(simulator_named "$name")"
    if [[ -z "$id" ]]; then
        template="$(template_id "${2:-$SIMULATOR_DEVICE}" "${3:-MonElu template}")"
        # A clone needs its source shut down.
        xcrun simctl shutdown "$template" 2>/dev/null || true
        id="$(xcrun simctl clone "$template" "$name")"
        echo "Created Simulator \"$name\" for this checkout: $id" >&2
    fi
    echo "$id"
}

xcb() {
    # -quiet keeps the log to warnings and errors; failures still print in full.
    xcodebuild -quiet "$@"
}

generate() {
    tuist generate --no-open
}

build() {
    generate
    xcb build \
        -workspace MonElu.xcworkspace \
        -scheme MonElu \
        -configuration Debug \
        -destination "platform=iOS Simulator,id=$(simulator_id)" \
        -derivedDataPath "$DERIVED_DATA"
}

test_target() {
    local target="$1" action="$2" dest="$3"
    shift 3
    if [[ "$target" == app ]]; then
        [[ "$action" == build-for-testing ]] && generate
        xcb "$action" \
            -workspace MonElu.xcworkspace \
            -scheme MonElu \
            -destination "$dest" \
            -derivedDataPath "$DERIVED_DATA" "$@"
        return
    fi
    # Each package keeps its own build folder: a shared one compiles shared
    # dependencies once, but hung the MonEluFeatures tests indefinitely when
    # tried (#469).
    (cd "Packages/$target" && xcb "$action" \
        -scheme "$target" \
        -destination "$dest" \
        -derivedDataPath "$BUILD_ROOT/Packages/$target" "$@")
}

# Tests the given targets, `app` or a package under Packages/, or all of them
# when none is given. ios.yml splits them across parallel jobs, and
# tests/unit/test_ios_ci_paths.py checks that those jobs cover every target.
test_all() {
    local all=(app) manifest target
    for manifest in Packages/*/Package.swift; do
        all+=("$(basename "$(dirname "$manifest")")")
    done
    local targets=("$@")
    [[ ${#targets[@]} -eq 0 ]] && targets=("${all[@]}")
    for target in "${targets[@]}"; do
        if [[ " ${all[*]} " != *" $target "* ]]; then
            echo "Unknown test target: $target (one of: ${all[*]})" >&2
            exit 1
        fi
    done
    local id dest
    id="$(simulator_id)"
    dest="platform=iOS Simulator,id=$id"
    for target in "${targets[@]}"; do
        echo "==> build $target"
        test_target "$target" build-for-testing "$dest"
    done
    ensure_booted "$id"
    for target in "${targets[@]}"; do
        echo "==> test $target"
        test_target "$target" test-without-building "$dest" -collect-test-diagnostics never
    done
    echo "iOS tests passed: ${targets[*]}"
}

# Boots Simulator $1 and waits for it, so it stays up between runs: when
# xcodebuild boots a Simulator itself it shuts it down after the tests, and
# the next run pays the boot again. Warns about other checkouts' Simulators
# still running: on iOS 27 each one's background processes crash-loop, and
# two at once made a 13-second package test take up to 3 minutes (#469). It
# never shuts them down, since another session may be using one.
ensure_booted() {
    local id="$1" others
    others="$(xcrun simctl list devices booted -j | /usr/bin/python3 -c '
import json, sys
mine = sys.argv[1]
for devices in json.load(sys.stdin)["devices"].values():
    for d in devices:
        if d["name"].startswith("MonElu ") and d["udid"] != mine:
            print("  " + d["name"] + ": xcrun simctl shutdown " + d["udid"])
' "$id")"
    if [[ -n "$others" ]]; then
        echo "Other MonÉlu Simulators are running and slow this one down; shut them down if no session is using them:" >&2
        echo "$others" >&2
    fi
    if [[ "${CI:-}" == true ]]; then
        quiet_runner
    fi
    xcrun simctl bootstatus "$id" -b >/dev/null &
    local boot=$!
    while kill -0 "$boot" 2>/dev/null; do
        sleep 30
        if [[ "${CI:-}" == true ]] && kill -0 "$boot" 2>/dev/null; then
            runner_load
        fi
    done
    wait "$boot"
    local service
    for service in "${LOOPING_SERVICES[@]}"; do
        xcrun simctl spawn "$id" launchctl disable "system/$service" 2>/dev/null || true
        xcrun simctl spawn "$id" launchctl bootout "system/$service" 2>/dev/null || true
    done
    if [[ "${CI:-}" == true ]]; then
        echo "Services exiting non-zero in the Simulator:" >&2
        xcrun simctl spawn "$id" launchctl list 2>/dev/null | awk '$2 != "0" && $2 != "-" && NR > 1' >&2 || true
        runner_load
    fi
}

quiet_runner() {
    sudo mdutil -a -i off >/dev/null 2>&1 || true
    sudo launchctl bootout system/com.apple.ReportCrash.Root 2>/dev/null || true
    sudo launchctl bootout system/com.apple.spindump 2>/dev/null || true
    launchctl bootout "gui/$(id -u)/com.apple.ReportCrash" 2>/dev/null || true
}

runner_load() {
    uptime >&2
    echo "$(ps -A | wc -l) processes; most numerous:" >&2
    ps -Ao comm= | awk -F/ '{ print $NF }' | sort | uniq -c | sort -rn | head -8 >&2 || true
}

APP="$DERIVED_DATA/Build/Products/Debug-iphonesimulator/MonElu.app"

# Builds the app and installs it on the booted Simulator; prints its bundle id.
install_app() {
    build >&2
    local id
    id="$(simulator_id)"
    ensure_booted "$id"
    # The window is for a human watching; a headless run carries on without it.
    open -b com.apple.iphonesimulator --args -CurrentDeviceUDID "$id" 2>/dev/null || true
    xcrun simctl install "$id" "$APP"
    /usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$APP/Info.plist"
}

run() {
    local bundle_id
    bundle_id="$(install_app)"
    xcrun simctl launch "$(simulator_id)" "$bundle_id"
}

maestro() {
    # macOS ships a /usr/bin/java stub with no runtime behind it, so ask java
    # to run rather than whether it exists.
    if [[ -z "${JAVA_HOME:-}" ]] && ! java -version >/dev/null 2>&1; then
        # Homebrew's keg-only JDK is not on PATH by default.
        local brew_java=/opt/homebrew/opt/openjdk@17
        if [[ -x "$brew_java/bin/java" ]]; then
            export JAVA_HOME="$brew_java" PATH="$brew_java/bin:$PATH"
        else
            echo "Maestro needs Java 17 or newer (brew install openjdk@17)." >&2
            exit 1
        fi
    fi
    "$("$IOS_DIR/scripts/install-maestro.sh")" "$@"
}

LOCAL_XCCONFIG="$IOS_DIR/Configs/Local.xcconfig"

# The first iPhone plugged in and ready, as devicectl reports it; empty if none.
# devicectl also lists every device this Mac was ever paired with; one that is
# not connected now reads tunnelState "unavailable" and is skipped.
connected_iphone() {
    local json
    json="$(mktemp)"
    xcrun devicectl list devices --json-output "$json" >/dev/null 2>&1 || true
    /usr/bin/python3 - "$json" <<'PY'
import json, sys
try:
    devices = json.load(open(sys.argv[1]))["result"]["devices"]
except Exception:
    devices = []
for d in devices:
    hardware = d.get("hardwareProperties", {})
    if d.get("connectionProperties", {}).get("tunnelState") == "unavailable":
        continue
    if hardware.get("reality") == "physical" and hardware.get("platform") == "iOS":
        print(hardware.get("udid") or d.get("identifier"))
        break
PY
    rm -f "$json"
}

# Writes Configs/Local.xcconfig with the team of the Apple ID signed into
# Xcode, when there is exactly one, and a bundle id of its own: a free
# (Personal Team) account cannot sign an id another account registered.
ensure_signing() {
    [[ -f "$LOCAL_XCCONFIG" ]] && return
    local teams
    teams="$(defaults read com.apple.dt.Xcode IDEProvisioningTeamByIdentifier 2>/dev/null \
        | grep -oE 'teamID = [A-Z0-9]{10}' | awk '{print $3}' | sort -u)"
    if [[ -z "$teams" ]]; then
        echo "No signing team found in Xcode's settings. Open Xcode > Settings > Accounts, add your Apple ID, then run this again." >&2
        echo "If it is already there, create $LOCAL_XCCONFIG with DEVELOPMENT_TEAM = <your team id>." >&2
        exit 1
    fi
    if [[ "$(echo "$teams" | wc -l | tr -d ' ')" != 1 ]]; then
        echo "Several signing teams are available:" >&2
        echo "$teams" >&2
        echo "Create $LOCAL_XCCONFIG with DEVELOPMENT_TEAM = <one of them>, then run this again." >&2
        exit 1
    fi
    local team id_suffix
    team="$teams"
    id_suffix="$(echo "$team" | tr '[:upper:]' '[:lower:]')"
    cat > "$LOCAL_XCCONFIG" <<EOF
// Written by \`ios.sh device\` for this Mac; git-ignored. Delete it to start over.
DEVELOPMENT_TEAM = $team
CODE_SIGN_STYLE = Automatic
MONELU_BUNDLE_ID = fr.monelu.app.dev.$id_suffix
EOF
    echo "Signing with team $team (saved in Configs/Local.xcconfig)." >&2
}

# Signs, builds, installs and launches the app on the plugged-in iPhone. A free
# Apple ID works; its installs expire after 7 days, so run this again then.
device() {
    local udid
    udid="$(connected_iphone)"
    if [[ -z "$udid" ]]; then
        echo "No iPhone found. Plug it in with a cable, unlock it, tap Trust, and turn on Settings > Privacy & Security > Developer Mode." >&2
        exit 1
    fi
    ensure_signing
    generate
    xcb build \
        -workspace MonElu.xcworkspace \
        -scheme MonElu \
        -configuration Debug \
        -destination "id=$udid" \
        -derivedDataPath "$BUILD_ROOT/Device" \
        -allowProvisioningUpdates \
        -allowProvisioningDeviceRegistration
    local app="$BUILD_ROOT/Device/Build/Products/Debug-iphoneos/MonElu.app" bundle_id
    bundle_id="$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")"
    xcrun devicectl device install app --device "$udid" "$app"
    if ! xcrun devicectl device process launch --device "$udid" "$bundle_id"; then
        echo "Installed. If iOS refused to open it: on the iPhone, Settings > General > VPN & Device Management, trust your developer certificate, then open MonÉlu." >&2
    fi
}

# Runs the given flows in each of IOS_APPEARANCES ("light dark" by default),
# in one Maestro launch per appearance (each launch costs about a minute of
# driver start-up).
# Screenshots land in build/screenshots/<flow>/, prefixed `light-` and
# `dark-`, replacing any from a previous run, so an agent always knows where
# to find them.
run_flows() {
    local bundle_id="$1"
    shift
    local id files=() name appearance debug png flow_name
    id="$(simulator_id)"
    for name in "$@"; do
        [[ -f "$IOS_DIR/maestro/$name.yaml" ]] || { echo "No such flow: maestro/$name.yaml" >&2; exit 2; }
        files+=("$IOS_DIR/maestro/$name.yaml")
        rm -rf "$IOS_DIR/build/screenshots/$name"
        mkdir -p "$IOS_DIR/build/screenshots/$name"
    done
    # Maestro's own output (logs, view hierarchy, screenshots) per run; ios.yml
    # uploads it when a flow fails. Maestro ignores the working directory, so
    # each flow's screenshots are moved out of it afterwards.
    debug="$BUILD_ROOT/maestro"
    rm -rf "$debug"
    # A failing flow must not skip what follows: the screenshots taken up to
    # the failure are the evidence, and the Simulator goes back to light mode.
    local status=0 appearances
    read -r -a appearances <<< "${IOS_APPEARANCES:-light dark}"
    for appearance in "${appearances[@]}"; do
        xcrun simctl ui "$id" appearance "$appearance"
        maestro --device "$id" test --test-output-dir "$debug/$appearance" \
            -e APP_ID="$bundle_id" -e SCREENSHOT_PREFIX="$appearance-" "${files[@]}" || status=$?
        while IFS= read -r png; do
            # .../<flow>/takeScreenshot/<name>.png
            flow_name="$(basename "$(dirname "$(dirname "$png")")")"
            if [[ -d "$IOS_DIR/build/screenshots/$flow_name" ]]; then
                mv "$png" "$IOS_DIR/build/screenshots/$flow_name/"
            fi
        done < <(find "$debug/$appearance" -name '*.png' -path '*takeScreenshot*' 2>/dev/null)
        [[ "$status" -eq 0 ]] || break
    done
    xcrun simctl ui "$id" appearance light
    for name in "$@"; do
        echo "Screenshots: $IOS_DIR/build/screenshots/$name"
        ls "$IOS_DIR/build/screenshots/$name"
    done
    return "$status"
}

flow() {
    local name="${1:?usage: ios.sh flow NAME}"
    run_flows "$(install_app)" "$name"
}

# Every flow ios.yml runs on each PR, against one build and one install.
SMOKE_FLOWS=(tabs routes votes deputies)

smoke() {
    run_flows "$(install_app)" "${SMOKE_FLOWS[@]}"
}

# App Store screenshots (#710). App Store Connect accepts only certain pixel
# sizes per iPhone display class, and scales the largest class down for the
# others: the iPhone 18 Pro Max is in "iPhone with Dynamic Island (large
# display)", whose screenshots are 1320 x 2868 (the snapshot device, 1206 x
# 2622, is in the medium class). So the flow runs on a Simulator of its own,
# per checkout like the others and cloned from a template of that device; both
# names carry the model, so another IOS_STORE_DEVICE gets Simulators of its own.
STORE_DEVICE="${IOS_STORE_DEVICE:-iPhone 18 Pro Max}"
# Portrait sizes Apple's screenshot specifications accept for the large
# classes, iPhone with Dynamic Island then with Face ID, which App Store
# Connect scales down for every smaller iPhone.
STORE_SIZES=(1320x2868 1290x2796 1260x2736 1284x2778 1242x2688)
# Frames store.yaml takes per appearance.
STORE_FRAMES=8

store() {
    local id
    if [[ -n "${IOS_SIMULATOR_ID:-}" ]]; then
        id="$IOS_SIMULATOR_ID"
    else
        id="$(checkout_simulator "MonElu store $STORE_DEVICE $CHECKOUT_KEY" "$STORE_DEVICE" "MonElu store template ($STORE_DEVICE)")"
        # build, install_app and run_flows all read the Simulator from here.
        export IOS_SIMULATOR_ID="$id"
    fi
    ensure_booted "$id"
    # The status bar a store page shows: 9:41 (09:41 on the French
    # Simulator's 24-hour clock), full battery and signal, no carrier name.
    # Cleared when the script exits, even on a failure: expanded now, since
    # `id` is gone by then.
    # shellcheck disable=SC2064
    trap "xcrun simctl status_bar '$id' clear" EXIT
    xcrun simctl status_bar "$id" override --time 9:41 \
        --dataNetwork wifi --wifiMode active --wifiBars 3 \
        --cellularMode active --cellularBars 4 --operatorName "" \
        --batteryState discharging --batteryLevel 100
    run_flows "$(install_app)" store
    # The upload set: App Store Connect refuses an image with an alpha
    # channel, which every Simulator screenshot has, so each frame is written
    # again as a JPEG (no alpha) at full quality, and its size checked.
    # One set has one size, and every screen in every appearance.
    local dir="$IOS_DIR/build/screenshots/store" out png size set_size="" bad=0 appearances
    out="$dir/app-store"
    read -r -a appearances <<< "${IOS_APPEARANCES:-light dark}"
    local pngs=("$dir"/*.png)
    if [[ ! -e "${pngs[0]}" || ${#pngs[@]} -ne $((STORE_FRAMES * ${#appearances[@]})) ]]; then
        echo "Expected $STORE_FRAMES frames per appearance in $dir." >&2
        return 1
    fi
    mkdir -p "$out"
    for png in "${pngs[@]}"; do
        size="$(sips -g pixelWidth -g pixelHeight "$png" | awk '/pixelWidth/ {w=$2} /pixelHeight/ {h=$2} END {print w "x" h}')"
        set_size="${set_size:-$size}"
        if [[ " ${STORE_SIZES[*]} " != *" $size "* || "$size" != "$set_size" ]]; then
            echo "$(basename "$png") is $size: App Store Connect wants one of ${STORE_SIZES[*]}, the same for the whole set." >&2
            bad=1
            continue
        fi
        sips -s format jpeg -s formatOptions 100 "$png" --out "$out/$(basename "${png%.png}").jpg" >/dev/null
    done
    [[ "$bad" -eq 0 ]] || return 1
    echo "App Store upload set ($set_size): $out"
    ls "$out"
}

case "${1:-}" in
    generate) generate ;;
    build) build ;;
    test) shift; test_all "$@" ;;
    run) run ;;
    device) device ;;
    flow) flow "${2:-}" ;;
    smoke) smoke ;;
    store) store ;;
    *)
        echo "usage: $0 {generate|build|test|run|device|flow NAME|smoke|store}" >&2
        exit 2
        ;;
esac
