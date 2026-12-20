"""Check a built promo video: format, duration, loudness, and stills at every cue to look at.

    python check.py DIR VIDEO.mp4

Writes DIR/build/stills/still_<seconds>.png (each phrase cue plus one second, and the settled
end of each scene) and DIR/build/stills/contact.png, a sheet of all of them. Exits 1 when the
video is not 1080x1350, its length is off the timeline, or its loudness is off target.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
TARGET_I, TARGET_TP = -16.0, -1.5


def probe(video):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height"]
        + ["-show_entries", "format=duration", "-of", "json", str(video)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


def loudness(video):
    log = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr
    summary = log[log.rfind("Summary:") :]
    integrated = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1))
    return integrated, peak


def still_times(build):
    events = json.loads((build / "events.json").read_text())
    timing = json.loads((build / "timing.json").read_text())
    times = []
    for start, dur, cues in zip(events["start"], timing["dur"], timing["cues"], strict=True):
        times += [round(start + min(c + 1.0, dur - 0.5), 2) for c in cues]
        times.append(round(start + dur - 0.5, 2))
    return sorted(set(times)), events["total"]


def main(root, video):
    root, video = Path(root).resolve(), Path(video).resolve()
    build = root / "build"
    problems = []
    info = probe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    duration = float(info["format"]["duration"])
    times, total = still_times(build)
    if (v["width"], v["height"]) != (1080, 1350):
        problems.append(f"frame is {v['width']}x{v['height']}, want 1080x1350")
    if not has_audio:
        problems.append("no audio stream")
    if abs(duration - total) > 0.2:
        problems.append(f"duration {duration:.2f}s, timeline {total:.2f}s")
    integrated, peak = loudness(video)
    if abs(integrated - TARGET_I) > 1.0:
        problems.append(f"loudness {integrated} LUFS, want {TARGET_I} +/- 1")
    if peak > TARGET_TP + 0.5:
        problems.append(f"true peak {peak} dBFS, want at most {TARGET_TP}")
    subprocess.run(
        ["node", str(ENGINE / "render.js"), str(root), "stills", *map(str, times)], check=True
    )
    stills = build / "stills"
    cols = 6
    rows = -(-len(times) // cols)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-pattern_type", "glob"]
        + ["-i", str(stills / "still_*.png")]
        + ["-vf", f"scale=270:-1,tile={cols}x{rows}:padding=6:color=white", "-frames:v", "1"]
        + [str(stills / "contact.png")],
        check=True,
    )
    timing = json.loads((build / "timing.json").read_text())
    print(f"video     {video.name}: {v['width']}x{v['height']}, {duration:.2f}s")
    print(f"voice     {'synced' if timing['voiced'] else 'missing, music only'}")
    print(f"loudness  {integrated} LUFS integrated, {peak} dBFS true peak")
    print(f"stills    {len(times)} in {stills}, sheet {stills / 'contact.png'}")
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("checks passed; look at the contact sheet before posting")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
