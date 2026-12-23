#!/usr/bin/env python3
"""Work out when every line and every word is spoken. Writes PROJECT/timing.json.

  python3 timing.py PROJECT

Reads PROJECT/script.json (keys are explained in commands/voxel.md). Run it again after any
change to the script or the recordings: shots, captions and sounds all follow the words, so
nothing else has to be re-timed by hand.
"""
import json, os, re, subprocess, sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
proj = sys.argv[1]
script = json.load(open(os.path.join(proj, "script.json"), encoding="utf-8"))
speed = float(script.get("speed", 1))


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"Cannot read {path}: {out.stderr.strip()}")
    return float(out.stdout)


def key(word):
    return re.sub(r"[^\w.%]+", "", word.casefold()).strip(".")


def find(words, name, where):
    """'rises' is the first word starting with that text, 'rises#2' the second."""
    name, _, nth = name.partition("#")
    hits = [t for w, t in words if key(w).startswith(key(name))]
    n = int(nth or 1)
    if not key(name) or len(hits) < n:
        sys.exit(f"{where}: the word '{name}' is not in that line. Words: {' '.join(w for w, _ in words)}")
    return hits[n - 1]


t, lines, captions = 0.0, {}, []
for line in script["lines"]:
    lid, text = line["id"], line.get("text", "")
    if lid in lines:
        sys.exit(f"Two lines have the id '{lid}'")
    raw = duration(os.path.join(proj, line["audio"])) if line.get("audio") else float(line["dur"]) * speed
    t += float(line.get("gap", 0.3))
    if line.get("words"):
        words = [(w, float(s)) for w, s in line["words"] if not w.startswith("[")]
    else:  # no word times from the voice tool: share the line out by word length
        parts, total, words = text.split(), sum(len(w) + 1 for w in text.split()) or 1, []
        done = 0
        for w in parts:
            words.append((w, raw * done / total))
            done += len(w) + 1
    words = [(w, round(t + s / speed, 3)) for w, s in words]
    end = round(t + raw / speed, 3)
    lines[lid] = {"at": round(t, 3), "end": end, "words": words, "audio": line.get("audio")}
    caps = line.get("captions") or [[None, text, line.get("sub", "")]]
    starts = [t if c[0] is None else find(words, c[0], f"line '{lid}', captions") for c in caps] + [end]
    for c, a, b in zip(caps, starts, starts[1:]):
        if b <= a:
            sys.exit(f"line '{lid}': captions are not in spoken order")
        if c[1]:
            captions.append([round(a, 3), round(b, 3), c[1], c[2] if len(c) > 2 else ""])
    t = end

sounds = []
for s in script.get("sounds", []):
    lid, _, word = s["at"].partition(":")
    if lid not in lines:
        sys.exit(f"sounds: there is no line '{lid}'")
    at = find(lines[lid]["words"], word, f"sounds, line '{lid}'") if word else lines[lid]["at"]
    sounds.append({**s, "t": round(max(0, at + float(s.get("shift", 0))), 3)})

end = round(t + float(script.get("tail", 2.5)), 2)
json.dump({"duration": end, "speed": speed, "lines": lines, "captions": captions, "sounds": sounds},
          open(os.path.join(proj, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for lid, l in lines.items():
    print(f"{l['at']:6.2f} to {l['end']:6.2f}  {lid}")
print(f"video length {end} s")
