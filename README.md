# DreamToVideo

**dream-to-cartoon** is a Claude skill that turns a dream you tell by voice into a short, acted-out 2D cartoon: Instagram Reels, YouTube Shorts, or long-form YouTube. Claude directs, your own Gemini or ChatGPT draws the scenes, ElevenLabs or Fish TTS voices the characters, and code animates the mouths (in Blender if you have it, plain Python + ffmpeg if not). No paid video models: every move is done in code.

**New: voxel stories.** Tell a story and get it acted by 3D voxel people in a world drawn fully in code, with mouths that follow the voice. No images to make: `/dtc dream --style voxel`.

**New: clay stories.** The same, as stop-motion claymation: plasticine puppets with fingerprints on them that can be squeezed, stretched and moulded. Made in Blender by code: `/dtc dream --style clay`.

**Lyric videos.** Give it a song you made (Suno works well) and the lyrics. You get a landscape cartoon where characters act out the song, dance on the beat, sing along, and every word lights up as it's sung. It's drawn entirely in code: no images or voices to generate.

## You need
- **Claude Pro** (or higher), the director
- **Gemini or ChatGPT** subscription, for images
- **ElevenLabs** for voices (free works; paid is faster and lets you clone your voice), or Fish Audio TTS
- **Blender** (free), optional. Without it, Claude renders the same video with Python + ffmpeg
- **Python 3** and **ffmpeg**: `pip install -r dream-to-cartoon/scripts/requirements.txt`

## Install
- **Claude app:** download [dream-to-cartoon.zip](https://github.com/SKSudharsanan/DreamToVideo/releases/latest/download/dream-to-cartoon.zip), then open Settings, find Skills, and upload it.
- **Claude Code:** copy the `dream-to-cartoon` and `dtc` folders into `~/.claude/skills/`.

## Use
1. Open Claude voice mode (or Wispr Flow, or any dictation) and tell your whole dream, every detail you remember.
2. Say: "Make this into a cartoon with the dream-to-cartoon skill."
3. Approve the script, make the images it asks for, and Claude does the rest.

### Commands
```
/dtc lyric --song song.mp3 --style stickman --character new
/dtc lyric --song song.mp3 --style comic --character-sheet my-characters.png
/dtc dream --style papercut
/dtc dream --style voxel
/dtc dream --style clay
/dtc styles
/dtc new-style
/dtc outro
```
| command | what it makes |
|---|---|
| `dream` | a dream or story as an acted-out cartoon |
| `lyric` | a song as a cartoon lyric video |
| `outro` | a follow card for the end |
| `styles` | shows the styles |
| `new-style` | builds your own style |

**Styles:** `comic`, `papercut`, `stickman`, `whiteboard`, `blackboard`, `voxel` (dream only; needs Node.js, Playwright and three.js), `clay` (dream only; needs Blender or `pip install bpy`). More options: `--lyrics`, `--sub english`, `--handle @you`, `--look "pastel, rainy"`. Leave out what you don't know and Claude will ask.

`/dtc` is a small helper skill: install [dtc.zip](https://github.com/SKSudharsanan/DreamToVideo/releases/latest/download/dtc.zip) the same way as the main skill, next to it. Without it, use `/dream-to-cartoon` with the same words.

### Make a lyric video
1. Give Claude your song file and the lyrics, and say: "Make a lyric video with the dream-to-cartoon skill."
2. Approve the story. Use your own character sheet, or let Claude draw the characters in code.
3. Tap along once in a small web page so the words land on time, and Claude renders the video.

Lyric videos also need **Node.js** and **Playwright**: `npm install -g playwright && npx playwright install chromium`. You don't need Gemini, ChatGPT, ElevenLabs or Blender for them.

## What's inside
- `dream-to-cartoon/SKILL.md`: the list of commands and options
- `dream-to-cartoon/commands/`: the method for each command
- `dream-to-cartoon/styles/`: one folder per style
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
