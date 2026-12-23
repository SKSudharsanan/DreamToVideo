# Command: dream --style voxel

A dream or short story, acted by voxel people in a 3D world drawn in code. 30 to 90 seconds, tall (1080x1920) or wide (1920x1080), 24 fps. No pictures, no video model.

Needs: Python 3 with `numpy scipy`, ffmpeg, Node 18+, Playwright with Chromium, and three.js: `npm install -g playwright three@0.188 && npx playwright install chromium`. Voices: ElevenLabs, Fish TTS (`scripts/fish_tts.py`), or the person's own recordings.

## 1. Listen and ask
Ask only for what is missing, in one message: language and subtitles, tall or wide, channel handle, who speaks with which voice, music or not.

## 2. Write the script
- **Acted, not narrated.** People talk to each other. 8 to 16 lines of 2 to 6 seconds, one thought each.
- The first line and the text on screen show the problem at once. No greeting.
- Every scene changes something: "but" or "so", never "and then". Plant the clue for the twist early.
- The last line answers the first one, or turns it around.

Show a table (time, who, line, what we see) and **get a yes before making any voice**. Say what the voices will cost in credits.

## 3. Design new people and places
Design them for this story. Never reuse the people, place or plot of `examples/voxel/` or of an earlier video, and never copy another creator's characters or sets. If it is the person's own series, their own characters may return in new places. Real people other than the person making the video: no likeness and no voice.

Two or three people and two or three places are enough.

## 4. Voices
One file per line in `PROJECT/assets/`, one voice per person, with emotion tags if the tool has them. Ask for **word times** if the tool gives them (ElevenLabs does). Only clone the person's own voice, or one they have the right to use. English words inside another language are often misread: write their sound in the script of the main language, and keep the normal spelling in the caption.

## 5. Set up the project
Copy `examples/voxel/` to a new folder (`PROJECT`), make an `assets` folder in it, and download a font that covers the language, for example Tamil and English:
```
curl -fLo PROJECT/assets/font.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/anektamil/AnekTamil%5Bwdth,wght%5D.ttf"
```
Others, same pattern: `anekdevanagari/AnekDevanagari`, `anektelugu/AnekTelugu`, `anekkannada/AnekKannada`, `anekmalayalam/AnekMalayalam`, `anekbangla/AnekBangla`.

`script.json`:
| key | meaning |
|---|---|
| `format` | `tall` or `wide` |
| `font`, `handle`, `style`, `look` | font file, name shown bottom right, `voxel`, changes to its look |
| `hook` | the text on the first shot (the shot draws it with `title`) |
| `cast` | `{name: {color}}`, the caption colour of each person |
| `speed` | plays the voices faster without changing their pitch |
| `ambience` | `sea`, `wind`, `city` or `none` |
| `music`, `musicGain` | a music file they have the rights to; it repeats and goes quiet under the voices |
| `tail` | seconds after the last word |
| `images` | name to picture path, for text or logos of their own (`IMG.name`) |
| `lines` | see below |
| `sounds` | `{at: "line:word", type, gain, dur, shift, pan}`; types `whoosh rumble tick typing thud bell` |

A line: `id`, `who` (the name of the person who speaks), `audio` (or `dur` in seconds while there is no voice yet), `gap` before it, `text`, `sub` (second language), `words` as `[["Hot", 0.12], ...]` in seconds of the recording. Without `words` the times are estimated. For a long line, `captions` splits it: `[["first word", "text", "second language"], ...]`.

## 6. Build it in shots.js
Copy the shape of the example: a function that builds everything once, then returns the shots as `[start, (t, u, seconds) => { ...; return () => { text on top } }]`. `u` runs from 0 to 1 inside the shot. Units are metres, a grown-up is about 1.4 tall, the floor is y 0, and people face +z, towards the camera.

**People.** `const a = person('name', looks)`, where the name is the `who` of their lines, so the mouth moves by itself. Looks, all optional except `skin`:
- body: `fem`, `tall` (1 is a grown-up, .75 a child), `bulk`, `belly`, `jaw` (.8 narrow to 1.2 wide)
- clothes: `shirt`, `sleeve` (7 short, 20 long), `buttons`, `jacket`, `pants`, `skirt`, `wrap` (a long cloth instead of trousers), `shoe`, `watch`
- face: `hair` (`short messy curly long bun braids bald`), `hairColor`, `hairLength` (for `long`, -13; lower is longer), `beard` (`moustache full`), `beardColor`, `glasses`, `hat` (`cap beanie`), `hatColor`, `iris`, `brow`, `lip`

**Acting, in every shot:** `a.play(scene, {at: [x, y, z], turn, look: [side, up], eyes: [side, up], feel, sit, roll, tear})` first, then `a.arm(0 or 1, forward, out, elbow, twist, wrist, fist)`. `feel` is `calm happy sad angry shocked worried proud tired`. `tear` runs from 0 to 1. Arm 0 is on the left of the picture. Give listeners a reaction too, and keep hands away from the mouth of the person speaking.

**Places.** `const s = world('#sky', haze)`, then `light(s, 'sky' | 'spot' | 'bulb', colour, power, position, target, {shadow, reach, ground})`. Build things with `new Vox().box(x, y, z, w, h, d, colour)` and `.round(...)`, where the colour may be a function of x, y, z, then `.mesh(cubeSize, originX, originY, originZ)`. `cube` and `glow(colour, power)` make lamps. Give each surface small colour changes, planks, edges and a few objects that tell who lives there.

**Camera.** `cam(from, to, fov, {focus: point, blur, shake, light})`. Close-up about 2.1 metres away with fov 28, two people about 4.3 with fov 33. Cut to the person who speaks, just before their first word. In a tall frame, keep people within .45 of the middle in a two-shot.

**Time.** `at('line')`, `at('line:word')`, `at('line:word#2')`, `at('line:end')`, with an optional shift. Never type seconds. Work every position out from `t`: frames are not drawn in order, so a counter kept between frames breaks. Every shot calls `use(scene)`, `play` and `cam` again.

**Text.** `title('line one\nline two')` for the hook, `text(words, x, y, size)`, and `ctx` for anything else. In a tall video, keep text between y 200 and 650; captions use y 1450 to 1640, and the app covers the bottom 250 px.

## 7. Check, then render
```
python3 scripts/voxel/timing.py PROJECT
python3 scripts/voxel/lips.py PROJECT
python3 scripts/voxel/mix.py PROJECT
node scripts/voxel/render.js PROJECT stills 0.5,3,6.2,9 check.jpg
node scripts/voxel/render.js PROJECT video story.mp4            # add FROM TO in seconds for a part
```
Look at two stills from **every** shot: faces cut off, hands over mouths, people standing in each other, text over eyes, flat light. Fix those before the full render. An 80 second video takes about 10 minutes on 4 cores without a graphics card. Run the three Python steps again after any change to `script.json`.

For a follow card at the end, use the `outro` command and scale it to the same size and 24 fps. You cannot hear the result, so ask the person to watch once with sound.

The "made with dream-to-cartoon" credit is drawn in the top left corner and has to stay (LICENSE).
