#!/usr/bin/env bash
# Turn Blender's rendered PNG frames + mix.wav + subs.ass into the final vertical MP4.
# Usage: bash mux.sh EP_DIR out.mp4
# EP_DIR must contain render/frame_####.png (from bg_run.py), mix.wav and subs.ass (from timeline.py).
set -euo pipefail
EP="$1"; OUT="$2"
ffmpeg -v error -y -framerate 24 -i "$EP/render/frame_%04d.png" -i "$EP/mix.wav" \
  -vf "ass=$EP/subs.ass" -c:v libx264 -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 160k -af "loudnorm=I=-14:TP=-1.5" -shortest -movflags +faststart "$OUT"
echo "wrote $OUT"
