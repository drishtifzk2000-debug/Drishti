# Dadi Ki Geeta - Episode 1: बिना नहाए खाना क्यों नहीं?

Vertical 1080x1920 reel (~94 sec) with glossy chibi "3D-look" characters: Dadi, Golu and Mithu (the parrot).

**Format:** show intro → भाग 1 सवाल → भाग 2 शास्त्र (storybook with Gita 3.13) → भाग 3 विज्ञान (lab explainer) → भाग 4 नतीजा → भाग 5 आज की सीख (recap checklist + Follow card).

## Files
- `script.json` - the dialogue (who speaks, text, which words to highlight). Edit this to change lines.
- `make_audio.py` - creates the voices (espeak-ng guide voices), the timeline and the sound mix.
- `scene.html` + `render.js` - draw the characters, scenes, speech bubbles and cards.
- `render_video.js` - renders every frame with Playwright and encodes the MP4.

## Rebuild
```bash
apt-get install -y espeak-ng fonts-noto-core     # Hindi voice + Devanagari fonts
B=/tmp/build
python3 make_audio.py $B
node render_video.js $B --stills 6,30,60          # optional preview frames
node render_video.js $B
ffmpeg -i $B/video_noaudio.mp4 -i $B/voice_mix.wav -c:v copy -c:a aac -shortest out.mp4
```

## Note on voices
The voices are robotic computer voices (espeak-ng), meant only as a guide track. For Instagram, record
real voices for Dadi and Golu (and a funny high voice for Mithu) and replace the audio in CapCut/VN.
The scene timings follow the line order in `script.json`.
