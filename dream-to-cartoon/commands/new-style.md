# Command: new-style

For a new look of a 3D style, copy `styles/voxel/` or `styles/clay/`: their `look.json` keys are listed in the `style.md` next to it. The steps below are for the other styles.

Add a style without changing the rest of the skill. A style is one folder:
```
styles/<name>/style.md     what it feels like, rules, prompt words
styles/<name>/look.json    settings the lyric engine reads
```
1. Ask what it should feel like, or look at a picture they send. Copying a living artist's or a studio's signature style is not the goal; describe the qualities instead (line, colour, texture, movement).
2. Copy the folder of the closest style. Put it in the person's project at `PROJECT/styles/<name>/` (the renderer looks there first), or in this skill's `styles/` folder if they maintain the skill themselves.
3. Set `look.json`. Keys: `ink`, `line` (0 to 1.5), `vignette`, `flash`, `body` (`full` or `stick`), `board` (`white` or `black`, enables `put(board())`), `paper` (fill inside stick figures), `grain` (0 to 1, chalky texture), `lyrics` (see `commands/lyric.md`). Anything these cannot do goes into the project's `shots.js` as drawing code.
4. Write `style.md` with the same headings as the others: feel, works with, lyric videos, dream videos, avoid.
5. Test it: copy `examples/lyric`, set `"style": "<name>"` in song.json, render six stills and look at them. Fix unreadable lyrics first.
6. Show the stills and get a yes before a full video.
