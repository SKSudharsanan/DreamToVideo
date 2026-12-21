# Command: lyric

A song, acted out by cartoon characters, with every word lighting up as it is sung.

Input: a song file (Suno, or anything the person has the rights to) and its lyrics. Output: a landscape 1920x1080 cartoon where characters act out the song and every word lights up as it is sung. Everything is drawn in code by a headless browser, so there is no video model and no image credits. Landscape only for now.

Needs: Python 3 with `numpy pillow scipy`, ffmpeg, Node 18+, and Playwright with Chromium (`npm install -g playwright && npx playwright install chromium`; an installed Google Chrome also works).

## 1. Set up the project
Copy `examples/lyric/` to a new folder (`PROJECT`). Put the song in `assets/`. Download a bold font that covers the language, for example Tamil:
```
curl -fLo PROJECT/assets/font.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/baloothambi2/BalooThambi2%5Bwght%5D.ttf"
```
Others: `baloo2/Baloo2` (Hindi, Marathi, English), `balootammudu2/BalooTammudu2` (Telugu), `balootamma2/BalooTamma2` (Kannada), `baloochettan2/BalooChettan2` (Malayalam), all with the same `%5Bwght%5D.ttf` ending. The example `assets/demo.mp3` is a small test tone: run steps 3 and 5 on it once to check the setup.

## 2. Ask, then write the story
Ask which characters to use, whether they want a second-language line under the lyrics, and their handle. Then write a scene list and get a yes before building:
- **One story across the whole song**, with a small mystery and a punchline at the end. Not a new unrelated picture per line.
- **Act the words.** "I fell for her" means he falls through the frame. Big moods get big faces.
- **Pick the style first** and read `styles/<name>/style.md`. The style sets the line and the lyric look; you still design the story, places, props and colours.
- **Design a new world for every song.** Before writing code, decide the place, time of day, 4 to 6 colours, the line style, the clothes, two or three props that belong to this story, and one dance move that belongs to this song. Get these from the lyrics and the person's life, and show them with the scene list. If two songs could share the same pictures, start again. Never copy the scenes, colours or props from `examples/lyric/`, or from an earlier video.
- A new shot every 1.5 to 4 seconds, cut on a line start. Chorus: bigger, brighter, more dancing each time it returns. Quiet bridge: darker, one person. Instrumental break: a dance with the whole cast.

## 3. Measure the song
```
python3 scripts/lyric/analyze_song.py PROJECT/assets/song.mp3 PROJECT
```
This finds the beat, records how loud the voice is for the lip-sync, and prints any lyrics saved in the file. **Suno saves the lyrics it was given.** Compare them with the person's version, because lines may be missing or changed. If the dancing looks half or double speed, change the beat count in `dance(t, per)`.

## 4. Time the lines
You cannot hear the song, so do not guess. In order of preference:
1. **Tapping (best):** give the person `scripts/lyric/tap.html`. They open it in a browser, pick the song, paste the lyrics, and tap as each line starts. They paste the result back.
2. A speech model with word timestamps, if one is already installed. Check its words against the lyrics.
3. The pauses printed in step 3. These are rough. Say so, and ask the person to check with sound on.

Put the lines in `song.json`:
| key | meaning |
|---|---|
| `title`, `titleAt` | title and `[from, to]` seconds to show it |
| `audio`, `font` | paths inside PROJECT |
| `lang` | language code, such as `ta`, used to split words |
| `handle` | shown bottom right |
| `lines` | `{t, text}` plus optional `sub` (second language), `big: true` (one-word punch), `dur` (seconds the words take) |
| `cast` | the characters, see below |
| `images` | name to PNG path, for cut-out heads and background dancers |
| `style` | a style name; loads its `look.json` (from `PROJECT/styles/` first, then this skill) |
| `look` | changes on top of the style, see below |
| `bpm`, `beat0` | only to override the measured beat |

**`look`** changes the whole feel. The style fills it in; override what this song needs:
- `ink` (outline colour), `line` (outline thickness: 1 bold comic, 0.5 soft, 0 none, flat paper style), `vignette` (0 to 0.6), `flash` (white flash on cuts, 0 to 1).
- `lyrics`: `style` is `pop` (words bounce), `box` (a coloured block behind the sung word), `rise` (words float in one by one) or `sweep` (colour fills each word). Colours: `now`, `sung`, `next`, `outline`, `box`, `sub`. Also `shade` (dark fade behind the text, 0 to 1), `size`, `y`.

- `body: "stick"` turns every cast member into a stick figure. The same poses and faces work. `board`, `paper` and `grain` belong to the board styles.

## 5. Characters
**No picture needed:** a cast entry without `head` gets a code-drawn head. Keys: `body` (`shirt` or `dress`), `skin`, `skinShade`, `hair`, `hairStyle: "long"`, `beard`, `cloth`, `clothShade`, `pants`, `pantsShade`, `shoe`, `trim`, `iris`, `lashes`, `lips`.

**From their character sheet** (the same one as their episodes, front view): look at the sheet closely, write `hero.json` with the points described at the top of `cut_character.py`, then:
```
python3 scripts/lyric/cut_character.py hero.json PROJECT/assets/hero_head.png [--upscale]
```
Copy the printed values into the cast entry, set `head` to the name you gave the PNG in `images`, and match the skin and clothes colours to the sheet. Always check a close-up: no leftover eyebrow or lip marks, and the new eyes and mouth sit where the old ones were. `--upscale` (needs `pip install ncnn`) keeps small sheets sharp in close-ups.

**Background dancers:** a full-body PNG with a transparent background, listed in `images`, drawn with `buddy('name', x, y, size, t)`.

## 6. Write shots.js
`SHOTS` is a list of `[start, (t, u, d) => { draw }]`: song time, time inside the shot, shot length. Draw back to front: background, camera, people, effects. The lyrics, title and credit go on top by themselves.

- **Frame:** 1920x1080. Lyrics cover y 780 to 1010, so keep faces above that.
- **Camera:** `cam(zoom, x, y)`. Call it after the background to move only the people, or before it to move everything.
- **Backgrounds:** draw your own for this song; none are included. `const beach = () => bg('beach', (w, h) => { ... })` is drawn once and cached, then `put(beach(), xShift)`. Use `C` (the canvas context) and the helpers `grad box glow windows ink poly rr ell P at`. Build in 3 or 4 depth layers, and keep one thing moving (water, leaves, traffic, lights) by drawing it in the shot instead of the cached part. Real, specific places beat generic ones.
- **Picture backgrounds** (only with `--full-code false`): ask for 16:9 pictures of the places **without people**, list them in `images`, and draw with `photo('name', zoom, xShift, yShift)`. A slow zoom such as `1.05 + .02*u` keeps them alive.
- **People:** `person('hero', {x, y, s, ...})`. `s` 0.4 with `y` 1040 is full body, 0.6 with `y` 1440 waist up, 0.8 with `y` 1760 close-up. Options: `armL`/`armR` `[shoulder, elbow, hand]` in radians (0 hangs down, 1.57 straight out, more goes up; hands: `rest open point fist mic flower`), `lean`, `hr` (head tilt), `hy` (head drop), `jump`, `rot`, `flip`, `front: 1` (arms in front of the face), `cloth`.
- **Moves:** `...dance(t, beats, MOVES)`, where MOVES is your own list of poses for this song: `[{a: [armL], b: [armR], l: lean, h: headTilt, x: sideStep}, ...]`. `dance(t, 2)` and `dance(t, 2, SOFT)` are plain starters. `...sway(t)` is for someone listening.
- **Faces:** singing `F.happy plead sad love dizzy think scared`; not singing `G.vibe calm laugh glare what`. `earphones: true` adds earphones. Only the singer uses `F`, because those mouths follow the voice.
- **Effects:** `hearts notes qm confetti rays rainfx heart bubble word DARK`, and `sketch(path, progress 0..1, colour, width)` for lines that draw themselves, and `pulse(t)` or `osc(t, beats)` for anything that should move with the beat. Draw hearts before the person so they do not cover the face.

## 7. Check, then render
```
node scripts/lyric/render.js PROJECT stills 2,5,9,14,21,30 check.jpg
node scripts/lyric/render.js PROJECT video final.mp4            # add FROM TO in seconds for a part
```
Look at stills from **every** shot before the full render: cropped heads, props floating away from hands, effects over faces, words running off the edge. A 2:30 song takes about 4 minutes on 4 cores. Then ask the person to watch once with sound and send the time of any line that is early or late.

The "made with dream-to-cartoon" credit is drawn in the top left corner and has to stay (LICENSE).
