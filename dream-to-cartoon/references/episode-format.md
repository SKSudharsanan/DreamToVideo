# episode.json format

All positions are **fractions of the image** (0..1) unless marked pixels. Times are seconds from the start of the shot.

```jsonc
{
  "output": "my-dream.mp4",        // used by render.py (quick preview)
  "format": "shorts",              // "shorts" = 720x1280 vertical, "long" = 1280x720 landscape
  "font": "Noto Sans",             // subtitle font for the main language, e.g. "Noto Sans Tamil"
  "font2": "Noto Sans",            // font for the translation line
  "fade": 0,                       // default fade per shot; 0 = hard cuts (best for flow)
  "music": [[0, 8.5, "lazy"], [8.5, 20, "desert"]],   // code-made score, ducked under voices
  "music_file": "assets/music.mp3",  // instead of "music": one track (ElevenLabs Music or their own), looped/trimmed to length
  "music_gain": 0.5,
  "shots": [ ...shot objects... ]
}
```

Music moods: `lazy`, `night`, `desert`, `comic` (three falling hits, 2 to 3 s), `work`, `triumph`.

## Shot
| key | meaning |
|---|---|
| `image` | path relative to episode.json, e.g. `assets/A.png` |
| `dur` | shot length in seconds |
| `camera` | list of `[t, cx, cy, zoom]`. Eased between keys. zoom 1 = full image height fits the frame. Two keys close together (0.1 s apart) = a quick whip to another face. |
| `lines` | `[{ "audio": "assets/l01.mp3", "at": 0.3, "text": "main-language subtitle", "en": "optional translation", "patch": "mouth patch name", "gain": 1.0 }]` |
| `patches` | `[{ "name": "s1_hero", "file": "assets/m_A_hero.png", "x": 402, "y": 596, "w": 78, "h": 55, "invert": false }]` box in **pixels**, printed by mouth_draw.py. The patch shows while the linked line is loud. `invert: true` shows it when silent (e.g. a closed-eyes patch). |
| `titles` | `[{ "text": "Dream #1", "at": 0.1, "dur": 1.6, "style": "Title" }]` styles: `Title` (centre), `Top` (top counter like "Day 21"), `Card` (big yellow card), `CardEn` (italic line under a card). `\N` = line break. |
| `subs` | `[{ "text": "தூரம் போனதோ...", "en": "Have my dreams drifted?", "at": 0.2, "dur": 5.5 }]` subtitle-only lines with no voice and no mouth movement, for song lyrics over a sung clip or a line in a recording you dropped in as a plain `sfx`. `en` is optional. |
| `sfx` | `[{ "kind": "whoosh", "at": 2.6, "gain": 0.6, "dur": 4 }]` kinds: `bang`, `whoosh`, `heartbeat`, `tick`, `gasp`, `birds` (`dur` for the looping ones). |
| `shake` | `[[start, end, amount]]`, amount around 0.008 to 0.015 |
| `flash` | `[[start, length]]` white flash, good for entering a dream |
| `fade_in`, `fade_out` | seconds of fade from/to black for this shot only. Use where time passes. |
| `glow` | `[{ "x": 0.5, "y": 0.6, "r": 120, "color": [80,255,120], "strength": 0.6, "speed": 6 }]` pulsing glow on a magic object |
| `flicker` | number like 0.15, flickering light |
| `ambience` | `{ "base": 55, "mood": "dark" }` low drone under the shot (`dark` or `light`) |

`render.py` (preview) also supports `swing` (a swinging lamp); Blender ignores it. Blender supports per-shot `fade_in`/`fade_out`; the preview uses a simple fade instead.

Old files that use `"ta"` instead of `"text"` for the subtitle still work.
