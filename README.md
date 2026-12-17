# DreamToVideo

**dream-to-cartoon** is a Claude skill that turns a dream you tell by voice into a short, acted-out 2D cartoon: Instagram Reels, YouTube Shorts, or long-form YouTube. Claude directs, your own Gemini or ChatGPT draws the scenes, ElevenLabs or Fish TTS voices the characters, and Blender animates the mouths. No paid video models: every move is done in code.

## You need
- **Claude Pro** (or higher), the director
- **Gemini or ChatGPT** subscription, for images
- **ElevenLabs** for voices (free works; paid is faster and lets you clone your voice), or Fish Audio TTS
- **Blender** (free), for mouth animation and the render
- **Python 3** and **ffmpeg**: `pip install -r dream-to-cartoon/scripts/requirements.txt`

## Install
- **Claude app:** download `dream-to-cartoon.zip` from [Releases](https://github.com/SKSudharsanan/DreamToVideo/releases/latest), then open Settings, find Skills, and upload it.
- **Claude Code:** copy the `dream-to-cartoon` folder into `~/.claude/skills/`.

## Use
1. Open Claude voice mode (or Wispr Flow, or any dictation) and tell your whole dream, every detail you remember.
2. Say: "Make this into a cartoon with the dream-to-cartoon skill."
3. Approve the script, make the images it asks for, and Claude does the rest.

## What's inside
- `dream-to-cartoon/SKILL.md`: the method Claude follows
- `dream-to-cartoon/scripts/`: renderer, timeline baker, code-drawn mouths, code-made music, Blender scene builder, final mux
- `dream-to-cartoon/references/`: episode.json format, image prompt templates, posting tips
- `dream-to-cartoon/examples/episode.json`: a small example episode

## License
**Free to use, credit required, no reproducing.** In plain words:
- Use it free to make your own videos, personal or commercial.
- Keep the small "made with dream-to-cartoon" watermark in every video. Don't remove or hide it.
- Don't copy, re-upload or resell this skill or its code as your own. Share the link to this repo instead: https://github.com/SKSudharsanan/DreamToVideo

Full terms in [LICENSE](LICENSE).
