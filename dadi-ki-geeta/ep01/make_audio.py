"""Generate character voices (natural Hindi neural TTS), timeline and mixed soundtrack.

Usage: python3 make_audio.py <build_dir> [<voice_model_dir>]
voice_model_dir holds vits-piper-hi_IN-priyamvada-medium (Piper voice), see README.
Writes <build_dir>/timeline.json and <build_dir>/voice_mix.wav
"""
import json, subprocess, sys, wave, os
import numpy as np
from piper import PiperVoice, SynthesisConfig

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = sys.argv[1]
MODELS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "voices")
os.makedirs(BUILD, exist_ok=True)
FPS = 30
SR = 44100

# Every character uses the same natural female Hindi voice, re-shaped per character:
#   speed  = speaking rate given to the TTS (lower = slower)
#   filter = ffmpeg chain; asetrate raises/lowers pitch AND voice size, atempo restores the tempo.
VOICES = {
    # elderly lady: slower, slightly deeper and softer, with a gentle old-age tremble
    "dadi":  (0.86, "asetrate=22050*0.93,aresample=44100,atempo=1.0753,vibrato=f=5.5:d=0.05,lowpass=f=6500,bass=g=2"),
    # small child: higher pitch and smaller voice, a little quicker and bouncier
    "golu":  (1.04, "asetrate=22050*1.30,aresample=44100,atempo=0.80,treble=g=2"),
    # parrot: very high, squeaky and quick
    "mithu": (1.10, "asetrate=22050*1.55,aresample=44100,atempo=0.74,tremolo=f=10:d=0.2"),
}
VOICE = PiperVoice.load(os.path.join(MODELS, "vits-piper-hi_IN-priyamvada-medium", "hi_IN-priyamvada-medium.onnx"))

def synth(text, speed, path):
    with wave.open(path, "wb") as w:
        VOICE.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=1 / speed))

script = json.load(open(os.path.join(HERE, "script.json")))

def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return data

timeline = []
t = 4.6  # show intro + first segment card before the first line
prev_scene = 1
clips = []
for i, ln in enumerate(script["lines"]):
    if ln["scene"] != prev_scene:
        t += 2.1  # room for the segment card between scenes
        prev_scene = ln["scene"]
    speed, filt = VOICES[ln["who"]]
    raw = f"{BUILD}/line{i:02d}_raw.wav"
    out = f"{BUILD}/line{i:02d}.wav"
    synth(ln["text"], speed, raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    f"{filt},silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,highpass=f=90,lowpass=f=7500,loudnorm=I=-16:TP=-2",
                    "-ar", str(SR), "-ac", "1", out], check=True)
    pcm = read_wav(out)
    dur = len(pcm) / SR
    # mouth envelope per video frame
    hop = SR // FPS
    env = [float(np.sqrt(np.mean(pcm[k:k + hop] ** 2))) for k in range(0, len(pcm), hop)]
    m = max(env) or 1
    env = [round(min(1.0, e / m * 1.4), 3) for e in env]
    timeline.append({**ln, "start": round(t, 3), "dur": round(dur, 3), "env": env})
    clips.append((out, t))
    t += dur + 0.45

total = t + 4.0  # recap / follow card hold

# mix voices at their start times + soft tanpura-like drone
inputs, filters = [], []
for k, (path, st) in enumerate(clips):
    inputs += ["-i", path]
    ms = int(st * 1000)
    filters.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
n = len(clips)
cards = []
for sc in sorted({l["scene"] for l in timeline}):
    first = next(l for l in timeline if l["scene"] == sc)
    cards.append(round(first["start"] - 1.85, 3))
k = n
for ct in [0.15] + cards:  # whoosh at intro + each card
    ms = int(ct * 1000)
    filters.append(f"anoisesrc=d=0.7:c=pink:a=0.35,bandpass=f=1400:w=1800,afade=t=in:d=0.25,afade=t=out:st=0.3:d=0.4,adelay={ms}|{ms}[a{k}]")
    k += 1
for ct in [0.9] + [c + 0.3 for c in cards]:  # bell ting
    ms = int(ct * 1000)
    filters.append(f"aevalsrc='0.22*sin(2*PI*1318*t)*exp(-4*t)+0.12*sin(2*PI*1976*t)*exp(-6*t)':s={SR}:d=1.2,adelay={ms}|{ms}[a{k}]")
    k += 1
n = k
drone = (f"aevalsrc='0.05*sin(2*PI*130.81*t)*(0.6+0.4*sin(2*PI*0.21*t))"
         f"+0.035*sin(2*PI*196*t)*(0.6+0.4*sin(2*PI*0.17*t+1))"
         f"+0.03*sin(2*PI*261.63*t)*(0.6+0.4*sin(2*PI*0.13*t+2))"
         f"+0.015*sin(2*PI*392*t)*(0.5+0.5*sin(2*PI*0.29*t))':s={SR}:d={total}")
filters.append(f"{drone},afade=t=in:d=2,afade=t=out:st={total-2.5}:d=2.5,volume=0.55[bg]")
filters.append("".join(f"[a{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0[v]")
filters.append(f"[v][bg]amix=inputs=2:normalize=0,apad,atrim=0:{total},alimiter=limit=0.95[out]")
json.dump({"total": round(total, 3), "fps": FPS, "title": script["title"], "series": script["series"], "cards": cards,
           "lines": timeline}, open(f"{BUILD}/timeline.json", "w"), ensure_ascii=False)
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters),
                "-map", "[out]", "-ar", str(SR), "-ac", "2", f"{BUILD}/voice_mix.wav"], check=True)
print("total", total, "lines", n)
for ln in timeline:
    print(f'{ln["start"]:6.2f} {ln["dur"]:5.2f} s{ln["scene"]} {ln["who"]:5s} {ln["text"]}')
