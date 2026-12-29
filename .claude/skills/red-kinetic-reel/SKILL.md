---
name: red-kinetic-reel
description: Edits a talking-head video into a premium agency-style vertical reel (9:16) - subject cut out on a cream studio background, huge bold-italic gradient words appearing letter by letter behind the head in sync with speech, halftone ring transitions, pixel glitches, photo cards, phone mockup, energy ribbon, and a price/checklist end card, with matching sound effects and music. Use when the user sends a video and asks to edit it in "this style", "same style", the Spiral Dubai reel style, kinetic typography, motion graphics reel, or says "is style me edit karo" / "reel bana do".
---
# Red Kinetic Reel

Turns raw talking footage into the style measured in `references/style.md`. Read that file and `references/edl.md` before writing an EDL. Reply in the user's language (often Roman Urdu).

`S` = this skill's folder, `W` = a work folder for this video.

## Workflow
1. **Setup** (once per machine, ~750 MB download from github.com/pypi.org): `bash $S/scripts/setup.sh`. Needs ffmpeg, node and Playwright Chromium.
2. **Look at the footage**: ffprobe it and view a contact sheet. Note: person count, sitting or standing, green screen or not, cropped at the waist or full body, language.
3. **Cut**: `python3 $S/scripts/prep.py cut RAW $W --tight` removes silences; or `--keep "0.4-3.2,4-9.1"` to choose takes. Use neither if already edited. All later times refer to `W/tight.mp4`.
4. **Transcribe**: `prep.py asr $W --lang ur` (en, ur, hi, ar...; omit to detect). Fix misheard words yourself, especially brand names, numbers and prices. Keep the times. Whisper may write Hindi/Urdu speech in either script: ask which script the captions should use only if the user has not shown a preference.
5. **Matte**: `prep.py matte $W --mode ...`
   - `rvm`: standing or waist-up person, best hair, ~9 fps
   - `isnet`: person **plus chair/desk/product**, ~1.3 fps, so run it in the background; test first with `--from 0 --to 1`
   - `chroma`: green screen, fastest and cleanest
   View 4-5 mattes over a strong colour before going on. Different shots may use different modes through `--from/--to`.
6. **Write `W/edl.json`** (start from `assets/template.edl.json`). Copy any photos, screenshots and the logo into `W/`.
7. **Stills first**: `node $S/scripts/render.mjs $W --stills 0.3,1.2,...` with one time per text group, plus mid-transition and end card. View them. Fix overlaps, text off-frame, covered faces, spelling. Repeat until clean.
8. **Audio**: `python3 $S/scripts/audio.py $W [--music track.mp3]`. SFX are placed automatically from the EDL.
9. **Render**: `node $S/scripts/render.mjs $W` gives `W/final.mp4` (about 13 frames/s on 4 cores). Run 8 and 9 in that order: the render muxes `mix.wav`.
10. **Check**: contact sheet of the final file, duration, loudness near -14 LUFS. Then send it and offer specific tweaks.

## B-roll from the web
Wikimedia Commons works without a key (`commons.wikimedia.org` API with `generator=categorymembers`, one request at a time, 1.5 s apart, honour 429). Download photos from the returned 1280 px `thumburl` and videos from `/commons/transcoded/.../NAME.720p.vp9.webm`. Accept only CC0, public domain or CC BY; look at every file before using it; record title, author, licence and give the user a credits text for the CC BY items. Turn videos into cards with `prep.py clip SRC W NAME --start s --dur s`.

## Transitions and music
Put a `trans[]` entry on every source cut (`cuts.json`), then check a strip of frames around each. For music, copy `scripts/compose_example.py` (needs `apt-get install fluidsynth fluid-soundfont-gm`, `pip install mido`): search the bpm that lands most cuts on beats, set the (beat, second) anchors in `A`, arrange sections by mood, then `audio.py W --music track.wav --music-lufs -18.5 --duck .62`. Aim for music about 11 dB under speech and fuller in the gaps and end card. The result is original, so it carries no licence.

## Rules that make the style work
- One idea on screen at a time: small light-italic lead-in, then ONE huge hero word (the noun, number or benefit). Never caption every word in the hero style.
- Hero word starts on the exact moment it is spoken, and sits **behind** the head, overlapped by 15-35%, still readable. Move `y` until that holds.
- Something changes every 0.7-1.5 s: word, card, camera move or transition. Hold 0.3-0.6 s after the last word, then clear the group before the next one.
- Vary layouts: centred, small subject under cards, subject right with stack at left, full-screen phone. Do not repeat one twice in a row.
- One palette: cream, near-black red, bright red. For another brand, change `theme` only. If the clothes are close to the background colour, change the background (cream shirt: sky blue `bg #dff1fb edge #a9d3ea dark #062a5c bright #0b86d8 accent #ff6b1a panel #0a4f8f`).
- Never invent prices, services, phone numbers or claims. Take them from the speech or the user; leave the end card out if there is no offer.
- Do not use the reference brand's name, logo or footage. If the user gave no photos, use the phone, badges and pills rather than leaving placeholder cards in the final.
- The built-in music is a simple synth bed. Tell the user a licensed track or Instagram's own audio will sound better.
