# Command: dream --style clay

A dream or short story, acted by clay puppets and filmed like stop motion, all in code. 10 to 90 seconds, tall (1080x1920) or wide (1920x1080). No pictures, no video model.

Needs: Python 3 with `numpy scipy`, ffmpeg with libass, and Blender. Blender comes in one of two ways:
- `pip install bpy numpy scipy` (Blender as a Python module; it asks for one exact Python version, and pip says which), then use `python3 scripts/clay/render.py ...`
- an installed Blender 5 or later: `blender -b --factory-startup --python-exit-code 1 --python scripts/clay/render.py -- ...` (on a Mac: `/Applications/Blender.app/Contents/MacOS/Blender`)

Voices: ElevenLabs, Fish TTS (`scripts/fish_tts.py`), or the person's own recordings.

## 1 to 4. Script, people, voices
Follow steps 1 to 4 of `commands/voxel.md`: they are the same here, and the script needs a yes before any voice is made. Never reuse the people, place or plot of `examples/clay/`. Also:
- Give the clay itself a job in the story: someone is pressed flat, pulled long, melts, grows, or keeps a thumbprint.
- Tell them how long the render will take before you start it (step 7).

## 5. Set up the project
Copy `examples/clay/` to a new folder (`PROJECT`), make an `assets` folder in it and download a font, as in step 5 of `commands/voxel.md`. `script.json` has the same keys, with `"style": "clay"`. Differences:
- No `hook` and no `images`: write the hook with `v.title(...)` in shots.py.
- Two more sounds: `squish` (clay being pressed) and `pop`.
- For a silent test, give a line only `id` and `dur`. It becomes a beat without a voice or caption that shots and sounds can follow.

## 6. Build it in shots.py
`def build(v)` makes everything once and returns the shots as `[(start, draw), ...]`, where `draw(t, u)` poses one photo and `u` runs from 0 to 1 inside the shot. Metres, a grown-up is about 1.4 tall. **x is right, y is away from the camera, z is up.** The floor is z 0 and people face the camera, which stands at a negative y.

**Place.** `s = v.Set('#sky colour', glow)`, then
- `s.card(v.paper('#low', '#high', from_z, to_z), at, size)`: painted card as the sky or a wall
- `s.piece('#colour', solid, cell)`: a lump of clay. `cell` is how fine it is sculpted: .012 for something small, .03 or more for a table
- `s.light('#colour', power, position, target, size=1)`: a lamp. Start with a warm key at 200, a cool one from behind at 90 and a weak large one near the camera at 45
- `v.gloss(colour)` for wet or glass things and `v.glow(colour, power)` for windows and bulbs; pass them to `s.piece` in place of a colour

**Solids.** `v.egg(c, r)`, `v.roll(a, b, ra, rb)`, `v.brick(c, size, soft)`, `v.disc(c, r, h)`, `v.ring(c, R, r)`, `v.hand(palm, aim, side, r, curl)`. Put them together with `v.blend(a, b, ..., k=.05)` (k is how far the join melts), cut with `v.carve(a, b)`, turn one into another with `v.morph(a, b, 0 to 1)`, and finish with `v.lumpy(solid, size)` so nothing looks machine-made. `egg`, `brick`, `ring` and `disc` take a `rot`.

**Moving things.** `piece.at(place, rot, scale)` moves a lump, `piece.sculpt(solid, cell)` gives it a new shape in this photo, `piece.show(False)` hides it. Set `show` in every shot of that place.

**People.** `a = s.person('name', looks)`, where the name is the `who` of their lines. Looks: `skin shirt pants shoe skirt tie buttons` (colours), `sleeve` (.3 short, 1 long), `hair` (`short messy curly waves long bun braids pigtails bald beanie`; `waves` is a head of separate rolled curls, `pigtails` two bunches of curls tied with a `ribbon` colour, or flower clips with a `flower` colour), `hairColor`, `brow`, `beard` (`full moustache trim`; `trim` is short and brushed and leaves room for a smile), `beardColor`, `glasses` (colour), `iris`, `nose` (size), `noseColor`, `tall` (.75 is a child), `wide`, `head` (size), `eye`, `mouth` and `brows` (sizes), `lips` and `cheeks` (colours), `chubby` 0 to 1, `ears` and `limb` (sizes), `lashes` True, `bindi` (colour). Clothes: `collar` True with rolled sleeves, `dress` (colour: a pinafore over the shirt), `socks` (colour), `sandals` True.

A cute child: `tall=.6, wide=.88, head=.9, eye=1.38, nose=.45, brows=.55, mouth=.68, chubby=1`, a `cheeks` colour a little redder than the skin and short sleeves. An `eye` above 1.15 becomes big and shiny with lashes. The normal face made small looks like a grumpy adult. Grown-ups next to such a child look best in the same family: `eye` about 1.18, `ears=1.3, limb=1.2` and `collar`.

**Acting.** `a.play(at, turn, look=(side, up), eyes=(side, up), feel=..., ...)` in every shot, with
- `feel`: `calm happy joy sad angry shocked worried proud tired strain cry` and `fake` (a smile that isn't meant); `mouth` forces a mouth shape. Either can be a pair, one for each half of the face; `blink` True or False
- `hands=(left, right)`: where each hand goes, `(x, y, z)` from the puppet's feet; None hangs down. `aim` is where the fingers point, `curl` 0 to 1 closes them. Hand 0 is on the left of the picture
- `lean=(side, forward)`, `roll_` (head to one side), `sit` 0 to 1, `kneel` 0 to 1 (down on both knees, for a hug at a child's height), `hop`, `walk` (goes up by 1 for every two steps; move `at` with it)
- **the clay:** `squash` (.5 is pressed flat, 1.3 pulled long), `mould={'block': 1}` for the head and `bodyMould` for the body (`block ball cone coin pole`, 0 to 1), `change=` new looks part of the way (mix colours with `v.tint(a, b, k)`), `tears` 0 to 1, `mark` 0 to 1 for a thumbprint on the chest (its colour is the look `mark`), `dents=[solid, ...]` presses solids into the head

**A hug.** Let the grown-up kneel, stand the two so that their bodies just touch, close both pairs of eyes (`feel="happy", blink=True`) and send each hand to a point on the other one's back. Look at it from the front and from the side: arms that go through a body are the most common mistake.

**The whole picture.** `script.json` may have a `look`: `light` (1 is normal, 1.4 brighter), `contrast` (a Blender AgX look, such as `"AgX - Punchy"`), `prints` (fingerprints, 1 is normal, .2 almost smooth) and `creases` (fine wrinkles, 0 to 1; .3 is plenty).

**If they send a picture they like,** put it beside a still and compare part by part: hair, eyes, mouth, beard, hands, clothes, light. Match how it is made, not somebody else's character.

**Camera.** `v.cam(from, to, fov, focus=point, blur=1)`. In a tall video: whole body about 4.4 metres away with fov 28, face about 2.4 with fov 27. Cut to the person who speaks, just before their first word.

**Time.** `v.at('line')`, `v.at('line:word')`, `v.at('line:word#2')`, `v.at('line:end')`, with an optional shift. Never type seconds. Work every position out from `t`: photos are not always taken in order. `v.ease(a, b, t)` goes from 0 to 1, `v.pop(a, b, t)` swings past and settles, `v.mix(a, b, k)`, `v.rnd(1, 2)`.

**Stop-motion feel.** Hold a pose, then move fast; squash before a jump and stretch in it. The engine already takes 12 photos a second and adds small shakes of hands, lamps and fingerprints: do not add more everywhere.

**Text.** `v.title('line one\nline two', start, end)` inside `build`. In a tall video, keep faces out of the top 450 pixels while a title is up.

## 7. Check, then render
```
python3 scripts/voxel/timing.py PROJECT
python3 scripts/voxel/lips.py PROJECT
python3 scripts/voxel/mix.py PROJECT
python3 scripts/clay/render.py PROJECT stills 0.5,3,6.2,9 check.jpg
python3 scripts/clay/render.py PROJECT video story.mp4          # add FROM TO in seconds for a part
```
Look at two stills from **every** shot: a hand inside a body, faces cut off, titles over eyes, dark corners, an empty table. Fix those before the full render. Run the three Python steps again after any change to `script.json`.

Real light takes time. Without a graphics card, 4 cores need roughly 10 seconds a photo, so 2 minutes for each second of video (12 photos); with one (Apple M chips count, use the installed Blender or the module on the Mac itself) it is several times faster. Run it in the background. If it stops, start the same command again and it carries on, as long as nothing in the project changed. `PART=0/2` and `PART=1/2` in front of the command split the photos over two graphics cards that share the folder; run it once more without PART to join them.

For a follow card at the end, use the `outro` command and scale it to the same size and 24 fps. You cannot hear the result, so ask the person to watch once with sound.

The "made with dream-to-cartoon" credit is drawn in the top left corner and has to stay (LICENSE).
