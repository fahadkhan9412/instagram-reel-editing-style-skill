# instagram-reel-editing-style-skill

A Claude Code skill that edits a talking-head video into a kinetic 9:16 reel: subject cut-out, big words behind the head in sync with speech (English and Urdu), photo and video cards, phone mockup, camera transitions on every cut, sound effects, music and an end card.

## What is here
| Path | Contents |
|---|---|
| `.claude/skills/red-kinetic-reel/` | The skill. Start with `SKILL.md`; `references/` has the style measurements and the EDL format |
| `projects/travel-reel/` | The Urdu travel reel made with it: edit list, b-roll, original music, photo credits |
| `tools/commons-media/` | Small helpers that list and download free photos and videos from Wikimedia Commons |

## Set up
Needs ffmpeg, Node with Playwright Chromium, and Python 3.

```bash
bash .claude/skills/red-kinetic-reel/scripts/setup.sh   # about 750 MB of models, kept in ~/.cache
```

Open this folder in Claude Code, send a video and ask for "is style me edit karo".

## Rebuild the travel reel
The source video, voice and finished reels show a real person, so they are **not** in this public repo. With the source video at hand:

```bash
S=$PWD/.claude/skills/red-kinetic-reel/scripts
cd projects/travel-reel
python3 make_edl.py                       # writes edl.json
mkdir -p work && cp -r media/. edl.json work/
python3 $S/prep.py cut SOURCE.mp4 work    # already edited, so no --tight
python3 $S/prep.py matte work --mode rvm
python3 $S/audio.py work --music music-original.mp3 --music-lufs -18.5 --duck .62
node $S/render.mjs work                   # work/final.mp4
```

The music was composed for this reel by `scripts/compose_example.py` in the skill.

## Credits
Photos and clips are from Wikimedia Commons (CC BY, CC0, public domain). Authors and licences: `projects/travel-reel/photo-credits.txt`. CC BY items need that credit wherever the reel is posted. Font licences: `assets/fonts/LICENSES.txt` in the skill.
