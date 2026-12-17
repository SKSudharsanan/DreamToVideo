#!/usr/bin/env python3
"""Voice every line of an episode with Fish Audio S2 Pro, free and offline on an
Apple Silicon Mac (via mlx-speech). Clones each character from a short sample.

  python3 fish_tts.py lines.json OUT_DIR

lines.json:
{
  "voices": {
    "me":  {"audio": "ref/me.wav",  "text": "exact words spoken in me.wav"},
    "narrator": {}                          # no sample = the model's default voice
  },
  "lines": [
    {"id": "l01", "voice": "me", "text": "[excited] ..."},
    ...
  ]
}
Writes OUT_DIR/<id>.wav (44.1 kHz). Paths are relative to lines.json.
Install once:  python3.13 -m venv venv && venv/bin/pip install mlx-speech
"""
import json, os, sys, time

import mlx_speech
from mlx_speech.audio import write_wav

spec_path, out_dir = sys.argv[1], sys.argv[2]
base = os.path.dirname(os.path.abspath(spec_path))
spec = json.load(open(spec_path))
os.makedirs(out_dir, exist_ok=True)
only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None

t0 = time.time()
model = mlx_speech.tts.load("fish-s2-pro")
print(f"model loaded in {time.time()-t0:.0f}s", flush=True)

refs = {}
for name, v in spec.get("voices", {}).items():
    if v.get("audio"):
        refs[name] = model.prepare_reference(os.path.join(base, v["audio"]), reference_text=v["text"])

for line in spec["lines"]:
    if only and line["id"] not in only:
        continue
    t = time.time()
    kw = {"max_new_tokens": 2048}
    if line.get("voice") in refs:
        kw["reference_audio"] = refs[line["voice"]]
    r = model.generate(line["text"], **kw)
    out = os.path.join(out_dir, line["id"] + ".wav")
    write_wav(out, r.waveform, sample_rate=r.sample_rate)
    dur = len(r.waveform) / r.sample_rate
    print(f"{line['id']}: {dur:.1f}s audio in {time.time()-t:.0f}s", flush=True)
print("ALL_DONE", flush=True)
