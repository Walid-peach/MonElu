---
name: promo-video
description: Builds a 1080x1350 LinkedIn or Medium promo video from slides and a voiceover script - warm ivory background, coral palette, Inter titles, synthesized music with motion sounds, and an ElevenLabs voice synced phrase by phrase to each scene's animation. Use when the user asks for a promo video, a video for a post, or to turn slides and a script into a video.
---

# Promo video

One folder per video holds two files you write: `slides.json` (what each scene shows) and `script.json` (what the voice says).
The engine in `engine/` turns them into `<output>.mp4` with one command.

## Make a video

1. Scaffold the folder (it is never committed: put it under `notes/` or a scratch directory).

   ```bash
   .claude/skills/promo-video/engine/new.sh notes/posts/<slug>/video
   ```

   It copies the 3-scene sample from `templates/sample/` and a `.gitignore`.
   Pass `agent-text-pruning` as a second argument to start from the full 8-scene video in `examples/agent-text-pruning/` instead.

2. Write `script.json`: one list of phrases per scene, in order.

   ```json
   {
     "provider": "elevenlabs",
     "elevenlabs": {"model": "eleven_v4", "voice_id": "cjVigY5qzO86Huf0OWal", "output_format": "mp3_44100_128"},
     "gemini": {"model": "gemini-3.8-flash-tts", "voice": "Charon", "base_style": "clear, confident tech storyteller"},
     "gap": 0.22,
     "scenes": [
       [{"text": "Every session, our agent read sixty-two thousand tokens.", "tag": "curious", "style": "calm, intriguing"},
        {"text": "<short pause> Before doing anything.", "tag": "dryly", "style": "dry, lower voice"}]
     ]
   }
   ```

   - Each phrase is one clip, and each clip's start is a cue the scene can animate on, so split a sentence wherever a visual should land.
   - `tag` is the ElevenLabs v3/v4 expression tag, sent as `[tag]` before the text: curious, surprised, dryly, confidently, decisively, warmly, playfully, firmly, impressed.
   - `<short pause>` becomes `...` for ElevenLabs.
   - `style` is only read by the Gemini fallback.
   - Spell numbers as words ("sixty-two thousand") so the voice reads them right.
   - `gap` is the silence between phrases in seconds.

3. Write `slides.json`: one scene per entry of `script.json`, same order.

   ```json
   {
     "output": "my-post",
     "brand": {"name": "MonÉlu", "bottom": "MONÉLU · VOTES DE L'ASSEMBLÉE NATIONALE"},
     "scenes": [
       {"layout": "dots", "label": "Hidden tests", "min_dur": 3.8,
        "title": ["<span class=\"o\">108</span> of 108", "passed."],
        "rows": 6, "cols": 18, "caption": "18 runs × 6 tests", "at": {"fill": 0, "chime": 1}}
     ]
   }
   ```

   - Eight layouts cover the original video: `stat`, `bar`, `qa`, `grouped-bars`, `dots`, `arrow-pill`, `before-after`, `cta`.
     Their fields and defaults are in `layouts.md`; read it before writing slides.
   - Timing fields take a phrase index within the scene (`1`) or a phrase plus an offset (`[0, 1.2]`), so visuals follow the voice whatever its pace.
   - `brand` is optional: it defaults to `brand.json` next to this file.

4. Generate the voice (skips phrases that already have a clip), then build.

   ```bash
   venv/bin/python3 .claude/skills/promo-video/engine/voiceover.py <dir> generate
   ```

   ```bash
   .claude/skills/promo-video/engine/build.sh <dir>
   ```

   The build renders frames at 30 fps, composes the music (A minor, 110 BPM) with a sound on every animation beat, ducks it under the voice, and masters to -16 LUFS, -1.5 dBTP.
   Without every clip it still builds, with music only and evenly spaced placeholder cues, which is enough to check the slides.

5. Check before handing it over.
   `build.sh` ends with `check.py`, which fails on a wrong frame size, a duration off the timeline, or loudness off target, and writes a still one second after every cue plus `contact.png`, a sheet of all of them, under `<dir>/build/stills/`.
   Look at the contact sheet: every title fits, nothing overlaps the bottom rule, and each visual appears after its phrase starts.
   Then send the mp4 to the user.

## Voice provider

ElevenLabs through its REST API, voice Eric (`cjVigY5qzO86Huf0OWal`), model `eleven_v4`.
The key is `ELEVENLABS_API_KEY`, read from the environment, then `<dir>/.env`, then the macOS Keychain entry of that name.
Never print the key or the `.env` file, and never put a key in a committed file.

- No key yet: run `npx -y @elevenlabs/cli@latest` and follow its onboarding to sign in and create a key, then have the user save it in `<dir>/.env` as `ELEVENLABS_API_KEY=...` (the scaffolded `.gitignore` covers it) or in the Keychain with `security add-generic-password -s ELEVENLABS_API_KEY -a "$USER" -w`.
- The free plan cannot use library voices through the API and caps output at `mp3_44100_128`; a paid plan can raise `output_format`.
- Out of credits: set `"provider": "gemini"` with `GEMINI_API_KEY` the same way. Clips are cached by a hash of provider, voice, model, tag and text, so switching provider or editing a phrase regenerates only what changed.

## Requirements

`ffmpeg`, Node with Playwright (found as `playwright`, under `PLAYWRIGHT_DIR`, or in this repository's `frontend/node_modules`), the Playwright headless shell in `~/Library/Caches/ms-playwright` (or `CHROME_PATH`), and a Python with numpy and scipy (`PROMO_PY`, else this repository's `venv`, else `python3`).
Fonts load from Google Fonts, so the render needs the network.

## Files

- `engine/scenes.html` draws every layout as a pure function of time, so any frame can be rendered alone.
- `engine/render.js` renders the timeline: `events` (motion sounds), `stills`, or `video`.
- `engine/voiceover.py` generates clips, computes scene durations and cues, and mixes the voice over the music.
- `engine/music.py` and `engine/synth.py` compose the music and the motion sounds.
- `engine/build.sh`, `engine/new.sh` and `engine/check.py` are the one-command build, the scaffold and the checks.

This skill also lives at `~/.claude/skills/promo-video/` for use outside this repository, with a personal `brand.json`.
When you change the engine here, copy `engine/`, `templates/`, `examples/` and `layouts.md` there too.
