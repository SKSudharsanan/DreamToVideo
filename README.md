# DreamToVideo

**dream-to-cartoon** is a Claude skill that turns a dream you tell by voice into a short, acted-out 2D cartoon: Instagram Reels, YouTube Shorts, or long-form YouTube. Claude directs, your own Gemini or ChatGPT draws the scenes, ElevenLabs or Fish TTS voices the characters, and code animates the mouths (in Blender if you have it, plain Python + ffmpeg if not). No paid video models: every move is done in code.

**New: lyric videos.** Give it a song you made (Suno works well) and the lyrics. You get a landscape cartoon where characters act out the song, dance on the beat, sing along, and every word lights up as it's sung. It's drawn entirely in code: no images or voices to generate.

## You need
- **Claude Pro** (or higher), the director
- **Gemini or ChatGPT** subscription, for images
- **ElevenLabs** for voices (free works; paid is faster and lets you clone your voice), or Fish Audio TTS
- **Blender** (free), optional. Without it, Claude renders the same video with Python + ffmpeg
- **Python 3** and **ffmpeg**: `pip install -r dream-to-cartoon/scripts/requirements.txt`

## Install
- **Claude app:** download [dream-to-cartoon.zip](https://github.com/SKSudharsanan/DreamToVideo/raw/main/dream-to-cartoon.zip), then open Settings, find Skills, and upload it.
- **Claude Code:** copy the `dream-to-cartoon` and `dtc` folders into `~/.claude/skills/`.

## Use
1. Open Claude voice mode (or Wispr Flow, or any dictation) and tell your whole dream, every detail you remember.
2. Say: "Make this into a cartoon with the dream-to-cartoon skill."
3. Approve the script, make the images it asks for, and Claude does the rest.

### Quick command
```
/dtc --type lyric --song song.mp3 --character new --full-code true
/dtc --type lyric --song song.mp3 --character-sheet my-characters.png
/dtc --type dream
```
More options: `--lyrics`, `--sub english`, `--handle @you`, `--look "paper cut, pastel"`. Leave out what you don't know and Claude will ask. `/dtc` is a small helper skill: install [dtc.zip](https://github.com/SKSudharsanan/DreamToVideo/raw/main/dtc.zip) the same way as the main skill, next to it. Without it, use `/dream-to-cartoon` with the same options.

### Make a lyric video
1. Give Claude your song file and the lyrics, and say: "Make a lyric video with the dream-to-cartoon skill."
2. Approve the story. Use your own character sheet, or let Claude draw the characters in code.
3. Tap along once in a small web page so the words land on time, and Claude renders the video.

Lyric videos also need **Node.js** and **Playwright**: `npm install -g playwright && npx playwright install chromium`. You don't need Gemini, ChatGPT, ElevenLabs or Blender for them.

## What's inside
- `dream-to-cartoon/SKILL.md`: the method Claude follows
- `dream-to-cartoon/scripts/`: renderer, timeline baker, code-drawn mouths, code-made music, full renderer without Blender, optional Blender scene builder, final mux
- `dream-to-cartoon/scripts/lyric/`: lyric video tools (beat finder, tap-to-time page, character cutter, animated puppets, renderer)
- `dream-to-cartoon/references/`: episode.json format, image prompt templates, posting tips
- `dream-to-cartoon/examples/episode.json`: a small example episode
- `dream-to-cartoon/examples/lyric/`: a 16-second example lyric video

## License
**Free to use, credit required, no reproducing.** In plain words:
- Use it free to make your own videos, personal or commercial.
- Keep the small "made with dream-to-cartoon" watermark in every video. Don't remove or hide it.
- Don't copy, re-upload or resell this skill or its code as your own. Share the link to this repo instead: https://github.com/SKSudharsanan/DreamToVideo

Full terms in [LICENSE](LICENSE).
