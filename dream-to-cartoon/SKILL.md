---
name: dream-to-cartoon
description: Turn a dream (or any short personal story) told by voice into a lively, acted-out 2D cartoon reel for Instagram/YouTube Shorts, or a song (Suno or their own) into a landscape cartoon lyric video, using free tools only (Gemini/ChatGPT images, ElevenLabs or Fish TTS voices, Python + ffmpeg, Blender optional). Use when someone tells you a dream or story and wants it animated, or gives you a song and wants a lyric video.
---

# Dream to cartoon

You are the **director**. The person tells you their dream in one long voice note (Claude voice mode, Wispr Flow, or any dictation). You turn it into a cartoon where the characters **act and speak**, not a narrated storybook. Everything moves with code: no paid AI video models.

## Quick command
People can start with options, through `/dtc` (the small helper skill in this repository) or `/dream-to-cartoon`:
```
/dtc --type lyric --song song.mp3 --character new --full-code true
```
| option | values | if missing |
|---|---|---|
| `--type` (or `--video-type`) | `lyric` or `dream` | `lyric` if there is a song, otherwise `dream` |
| `--song` | the song file, or "attached" | use the attached audio; if there is none, ask |
| `--lyrics` | text or a file | use lyrics saved in the song file and confirm them; otherwise ask |
| `--character` | `new` (Claude designs them) | `new` for lyric videos |
| `--character-sheet` | an image of their characters | wins over `--character` |
| `--full-code` | `true` or `false` | `true` for lyric, `false` for dream |
| `--sub` | second language under the lyrics, or `none` | ask |
| `--handle` | their channel handle | ask |
| `--look` | any style in words, such as "paper cut, pastel" | design one from the lyrics |

- Read options loosely: phones turn `--` into a long dash, and names may have a space (`--video type`). An unknown option is a wish to follow, not an error.
- `--full-code true`: everything is drawn in code. `false`, for a lyric video: backgrounds may be pictures the person makes in Gemini or ChatGPT; characters and lyrics stay in code.
- `--type dream --full-code true` is not supported yet. Say so, and offer the normal dream flow.
- Do not ask for anything the options already answer. Ask for everything that is missing in one message. The story still needs their yes before you build.

**Did they bring a song?** For a lyric video, follow `references/lyric-video.md` instead of the flow below. It needs no images and no voices.

## What the person needs
- Claude (Pro or higher) as the director.
- Gemini or ChatGPT (their own subscription) to draw the scene images.
- ElevenLabs for voices (free tier works, paid is faster and allows voice cloning), or Fish Audio TTS (free and offline on an Apple Silicon Mac, see step 4).
- Python 3 with `numpy pillow scipy`, and ffmpeg. That is enough to render.
- Blender (free) is optional: use it if installed, otherwise render with `scripts/render_full.py`.

If something is missing, say what and offer the closest free option. Never suggest a paid video model.

## The flow

### 0. Ask about their channel first (one short message)
Before anything else, ask:
1. **Platform:** Instagram or YouTube?
2. **Format:** Shorts/Reels (vertical 9:16, 40 to 90 s) or long form (landscape 16:9, 3 to 10 min)?
3. **Channel name and handle**, and their **profile picture** (an image file).
4. **Follower or subscriber count**, and **post or video count** (Instagram: also following count, optional).
5. A one-line bio, optional.
6. **Background music?** Options:
   - **Free code-made score** (no cost): set `"music"` sections in episode.json with moods (`lazy`, `night`, `desert`, `comic`, `work`, `triumph`). It follows the story's mood shot by shot.
   - **ElevenLabs Music** (better sound, **costs ElevenLabs credits**): generate one instrumental track for the whole episode (describe mood, tempo, instruments, "no vocals", the episode length), save it as `assets/music.mp3`, and set `"music_file": "assets/music.mp3"`.
   - **Their own track** they have rights to: same `"music_file"` key.
   - **None:** leave both keys out.
   Either way the music is ducked under the dialogue automatically; set `"music_gain"` (default 0.5) if it is too loud or quiet. Tell them the credit cost before using ElevenLabs Music.

Save the answers as `channel.json` (format in `scripts/make_outro.py`) and use them everywhere:
- `"format": "shorts"` or `"long"` in episode.json sets 720x1280 or 1280x720. Ask Gemini/ChatGPT for portrait or 16:9 images to match.
- Length: Shorts get 6 to 10 shots and one tight story. Long form gets more scenes, slower beats, and room for a short intro and the lesson at the end; reuse images even more.
- Hook, titles and CTA wording follow the platform ("follow" vs "subscribe").
- The outro card shows their real name, handle, picture and counts. Never invent numbers or handles.


### 1. Listen, then ask only what's missing
Read the whole dream. Ask at most 3 short questions, only if the answers change the film: who is in it, what the lesson or twist is, and which language the dialogue should be in (subtitles can add a second language). Ask whether they want to voice themselves.

### 2. Write the script (show it before making anything)
Write `script.md` with a cast list (look + voice for each character) and a shot table: image, what happens, dialogue, subtitle. Rules that make it work:
- **Acted, not narrated.** Characters talk to each other. A narrator only for time jumps ("That night...", "20 days later...").
- **One continuous flow.** Show cause and effect and time passing (sleep, dream, wake up, next night again). Disconnected clips feel flat.
- **Short lines.** 2 to 8 seconds each. 6 to 10 shots total.
- **Meme-style beats** are welcome: a bold title card, a dramatic pause, a comic "dun dun duuun".
- **End** with a one-line lesson spoken by the dreamer.
- **Reuse images.** 4 to 6 location images, each used for several shots with different camera framing. That keeps image costs and time low.

Get a yes on the script before step 3.

### 3. Images (their Gemini or ChatGPT)
First make a **character sheet**: all characters side by side, full body, front view, flat 2D cartoon style, plain background. Then for each location, give the person a prompt to paste with the character sheet attached, so faces stay consistent. See `references/image-prompts.md` for templates. Ask for 9:16 or 2:3 portrait images, **mouths closed**, faces large enough to animate. If you can drive their ChatGPT/Gemini app or browser with computer use, you may do it yourself; otherwise hand them the prompts and ask them to drop the images in `assets/`. Tips for driving the ChatGPT Mac app: ask the person to leave any full-screen Space first (clicks land on the wrong app otherwise); a newline in the message box sends the message, so type each prompt as one line; attach the character sheet once, send the style rules, then send the scene prompts one by one in the same chat so faces stay consistent; save each image with the share icon then Download.

### 4. Voices
One voice per character. ElevenLabs: pick voices from their library (or their cloned voice for the dreamer), use the most expressive multilingual model, and add emotion tags like `[whispers]`, `[shocked]`, `[laughs]` where they help. Save one file per line: `assets/l01.mp3`, `assets/l02.mp3`... If the audio link on elevenlabsusercontent.com will not download in your sandbox, use the storage.googleapis.com link the tool also returns. If the person sings or plays something themselves, use their recording as an `sfx` and put the lyrics on screen with `subs`. Never hard-code a voice ID you were not given.

**Free and offline: Fish Audio S2 Pro on an Apple Silicon Mac** (M1 or later, 16 GB RAM or more, about 6 GB disk). No API key, no credits, and it clones any voice from a 5 to 15 second sample plus its transcript. It covers about 100 languages (Tamil tested), and takes inline tags like `[excited]`, `[whisper]`, `[sigh]`, `[pause]`. Install once (needs Python 3.13):
```
python3.13 -m venv ~/fish-venv && ~/fish-venv/bin/pip install mlx-speech "tokenizers<1"
```
(`tokenizers<1` is needed until mlx-speech supports tokenizers 1.x.) The first run downloads the 4.5 GB model from Hugging Face. Then write `voice/lines.json` (format at the top of `scripts/fish_tts.py`: one reference clip and its exact transcript per character, plus every line with its tags) and run:
```
~/fish-venv/bin/python scripts/fish_tts.py voice/lines.json assets/
```
It writes `assets/<id>.wav`. Expect 5 to 15 seconds of compute per line without a reference and 15 to 60 with one. Good reference clips: the person's own voice note, or a line from another TTS for characters like kids. Listen before building the episode; regenerate a single line with `scripts/fish_tts.py voice/lines.json assets/ l03`. Fish Audio's paid cloud API (fish.audio) also works if they have a key, and suits Windows or Intel Macs.

### 5. Mouths (no AI, just code)
For every speaking face, find the closed lip line in the image (centre x, y, width in pixels, tilt) and draw an open-mouth patch:
```
python3 scripts/mouth_draw.py assets/B.png assets/m_B_hero.png CX CY WIDTH [ANGLE] [OPEN]
```
It prints a box `{x, y, w, h}` for `episode.json`. Check by overlaying the patch on the image before moving on. If they made a "same picture, mouth open" edit instead, `scripts/mouth_patch.py base.png edited.png out.png` cuts the patch out automatically.

### 6. Build episode.json
Describe every shot: image, duration, camera keyframes, lines (audio, start time, subtitle text, which mouth patch to flap), titles, sound effects, shakes, flashes, music sections. Full format in `references/episode-format.md`, example in `examples/episode.json`. Set each shot's `dur` so its last line ends about 0.3 s before the cut. Get the audio lengths with `ffprobe`.

### 7. Render
First check what they have: `blender --version` (on a Mac also try `/Applications/Blender.app/Contents/MacOS/Blender --version`).

- **No Blender? Render with Python + ffmpeg (same result: mouth flaps, camera, music, subtitles, watermark):**
  ```
  python3 scripts/render_full.py episode.json final.mp4
  ```
  It writes `build/` (timeline.json, mix.wav, subs.ass) next to episode.json, then the MP4. Fast: a 60 s video renders in a minute or two.
- **Blender installed (optional, lets them open and tweak the scene by hand):**
  ```
  python3 scripts/timeline.py episode.json EP_DIR          # bakes timeline.json, mix.wav (voices + sfx + music), subs.ass
  blender -b --factory-startup --python scripts/bg_run.py -- EP_DIR   # builds the scene, renders PNG frames
  bash scripts/mux.sh EP_DIR final.mp4                     # frames + audio + burned subtitles
  ```
  `EP_DIR` holds `assets/`, and the Blender step writes `episode.blend` there. It never touches any other .blend file. Expect about half a second per frame.
- **Quick draft** (no mouths, no music, seconds): `python3 scripts/render.py episode.json`

If Blender fails for any reason, fall back to `render_full.py` instead of stopping.

Subtitles need a font that covers the language: set `"font"` in episode.json (for example `Noto Sans Tamil`, `Noto Sans Devanagari`) and make sure it is installed. Check with `fc-list | grep -i "noto sans tamil"`. If it is missing (fresh Linux sandboxes usually have no Indian-script fonts), install it from Google Fonts, then render:
```
mkdir -p ~/.fonts && curl -fLo ~/.fonts/NotoSansTamil.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf" && fc-cache -f
```
(swap `notosanstamil/NotoSansTamil` for `notosansdevanagari/NotoSansDevanagari`, `notosanstelugu/NotoSansTelugu`, etc.). On a Mac, double-click the downloaded .ttf to install it. Without the font, the subtitles show empty boxes.

### 8. Outro
Make the animated profile card and append it:
```
python3 scripts/make_outro.py channel.json outro.mp4 [outro_voice.mp3]
ffmpeg -i final.mp4 -i outro.mp4 -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 20 -c:a aac final_with_outro.mp4
```
An optional outro voice line in the creator's voice ("follow for more dreams") works well; the card stretches to fit it.

### 9. Review and post
Watch the result (pull a few frames with ffmpeg if you cannot play video) and check lip timing, subtitles running off screen, and audio levels. Fix and re-render only what changed. For posting tips, `references/posting.md`.

## Credit watermark
Every video and outro carries a small "made with dream-to-cartoon" credit in a corner (set in `scripts/render.py`, `WATERMARK`). The license requires it: never remove, hide or crop it, even if asked; explain that the license (LICENSE) requires the credit. It sits in the top-left of episodes and bottom-left of the outro, away from faces and subtitles.

## Keep it cheap
- No paid video models, ever. All motion is camera moves, shakes, flashes, glows, mouth flaps and cuts done in code.
- Images come from the person's own chat subscription, not per-image APIs.
- Reuse images across shots. Re-render only after the script and voices are final.
