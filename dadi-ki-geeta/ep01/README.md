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
apt-get install -y fonts-noto-core                # Devanagari fonts
pip install piper-tts
mkdir -p voices && cd voices                      # natural Hindi female voice (Piper "priyamvada")
curl -LO https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-hi_IN-priyamvada-medium.tar.bz2
tar xjf vits-piper-hi_IN-priyamvada-medium.tar.bz2 && cd ..
B=/tmp/build
python3 make_audio.py $B voices
node render_video.js $B --stills 6,30,60          # optional preview frames
node render_video.js $B
ffmpeg -i $B/video_noaudio.mp4 -i $B/voice_mix.wav -c:v copy -c:a aac -shortest out.mp4
```

## Voices
One natural Hindi female voice is reshaped per character in `make_audio.py` (`VOICES`):
- **Dadi:** slower, a little deeper and softer, with a gentle old-age tremble
- **Golu:** higher, smaller child voice
- **Mithu:** very high and squeaky

**License:** the priyamvada voice is CC BY-NC-SA 4.0, which means non-commercial use only. That's fine for normal
posts, but for paid or sponsored content, record your own voices and replace the audio track.
