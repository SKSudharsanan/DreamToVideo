# Command: outro

An animated profile card (name, handle, picture, follower count, follow tap) for the end of any video. It needs `channel.json`; if there is none, ask the questions in step 0 of `commands/dream.md`. Never invent names, handles or numbers.

Make the animated profile card and append it:
```
python3 scripts/make_outro.py channel.json outro.mp4 [outro_voice.mp3]
ffmpeg -i final.mp4 -i outro.mp4 -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 20 -c:a aac final_with_outro.mp4
```
An optional outro voice line in the creator's voice ("follow for more dreams") works well; the card stretches to fit it.

The outro and the video must have the same size and frame rate before joining. For a landscape lyric video, set `"format": "long"` in channel.json and scale both to 1920x1080 at 24 fps in the ffmpeg filter.
