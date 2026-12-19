"""Generate character voices (natural Hindi neural TTS), timeline and mixed soundtrack.

Usage: python3 make_audio.py <build_dir> [<voice_model_dir>]
voice_model_dir holds vits-piper-hi_IN-priyamvada-medium (Piper voice), see README.
Writes <build_dir>/timeline.json and <build_dir>/voice_mix.wav
"""
import io, json, re, subprocess, sys, wave, os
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
#   filter = ffmpeg chain; asetrate raises/lowers pitch AND voice size, atempo restores the tempo
#   anim   = how strongly the per-phrase intonation contours are applied (kids are more animated)
VOICES = {
    # elderly lady: warm, unhurried, slightly deeper, gentle old-age tremble
    "dadi":  (0.90, "asetrate=22050*0.94,aresample=44100,atempo=1.0638,vibrato=f=5.5:d=0.04,lowpass=f=6500,bass=g=2", 1.0),
    # small child: higher, smaller voice, quick and bouncy
    "golu":  (1.06, "asetrate=22050*1.30,aresample=44100,atempo=0.80,treble=g=2", 1.45),
    # parrot: very high, squeaky and quick
    "mithu": (1.12, "asetrate=22050*1.55,aresample=44100,atempo=0.74,tremolo=f=10:d=0.2", 1.7),
}
VOICE = PiperVoice.load(os.path.join(MODELS, "vits-piper-hi_IN-priyamvada-medium", "hi_IN-priyamvada-medium.onnx"))
TAKES = 4  # takes per phrase; the one with the most lively pitch movement is kept

def tts(text, speed):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        VOICE.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=1 / speed, noise_scale=0.85, noise_w_scale=0.95))
    buf.seek(0)
    with wave.open(buf) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    # trim leading/trailing silence so phrases join naturally
    a = np.abs(x) > 0.02
    if a.any():
        i0, i1 = np.argmax(a), len(a) - np.argmax(a[::-1])
        x = x[max(0, i0 - 300): i1 + 600]
    return x, sr

def f0_track(x, sr):
    out = []
    for k in range(0, len(x) - 1024, 256):
        fr = x[k:k + 1024]
        if np.sqrt(np.mean(fr ** 2)) < 0.03:
            continue
        ac = np.correlate(fr, fr, "full")[1023:]
        lo, hi = int(sr / 500), int(sr / 90)
        lag = lo + np.argmax(ac[lo:hi])
        if ac[lag] > 0.3 * ac[0]:
            out.append(sr / lag)
    return np.array(out)

def liveliness(x, sr):
    f0 = f0_track(x, sr)
    if len(f0) < 5:
        return 0.0
    st = 12 * np.log2(f0 / np.median(f0))
    st = st[np.abs(st) < 7]  # ignore octave errors
    return float(np.std(st))

def contour(x, pts, bumps=()):
    """Vari-speed intonation: pts = [(pos 0..1, ratio)], ratio>1 raises pitch at that point.
    bumps = [(pos, amount)] adds a short pitch lift to stress a word."""
    n = len(x)
    pos = np.linspace(0, 1, n)
    rate = np.interp(pos, [p for p, _ in pts], [r for _, r in pts])
    for bp, amt in bumps:
        rate *= 1 + amt * np.exp(-((pos - bp) / 0.07) ** 2)
    read = np.cumsum(rate)
    read = read[read < n - 1]
    return np.interp(read, np.arange(n), x).astype(np.float32)

def gain(x, db):
    return x * (10 ** (db / 20))

def phrases(text):
    parts = re.findall(r"[^,!?।.]+(?:\.\.\.|[,!?।]+)?", text)
    return [p.strip() for p in parts if p.strip()]

def synth_line(text, who, hl=()):
    """Speak a line phrase by phrase with expressive intonation; returns float32 audio at the model rate."""
    speed, _, anim = VOICES[who]
    out, sr = [], 22050
    ps = phrases(text)
    for j, ph in enumerate(ps):
        end = ph[-3:] if ph.endswith("...") else ph[-1]
        sp, db, pause = speed, 0.0, 0.0
        A = lambda v: 1 + (v - 1) * anim  # scale a pitch ratio by the character's animation level
        if end == "!":
            sp *= 1.07; db = 1.5; pause = 0.20
            pts = [(0, A(1.05)), (0.35, A(1.15)), (0.8, A(1.04)), (1, A(0.95))]
        elif end == "?":
            db = 1.0; pause = 0.26
            pts = [(0, A(1.02)), (0.55, A(0.96)), (0.85, A(1.12)), (1, A(1.24))]
        elif end == ",":
            pause = 0.13
            pts = [(0, A(1.03)), (0.45, A(1.07)), (0.85, A(0.99)), (1, A(1.08))]
        elif end == "...":
            sp *= 0.85; db = -2.5; pause = 0.0
            pts = [(0, A(1.0)), (0.6, A(0.95)), (1, A(0.88))]
        else:  # statement end
            pause = 0.30
            pts = [(0, A(1.05)), (0.3, A(1.10)), (0.75, A(0.99)), (1, A(0.89))]
        if j % 2 == 1:  # gentle alternation so consecutive phrases never sit on one note
            pts = [(p, r * A(0.975)) for p, r in pts]
        best, score = None, -1
        for _ in range(TAKES):
            x, sr = tts(ph, sp)
            sc = liveliness(x, sr)
            if sc > score:
                best, score = x, sc
        bumps = []  # stress the highlighted key words
        for w in hl:
            k = ph.find(w)
            if k >= 0:
                bumps.append(((k + len(w) / 2) / len(ph), 0.10 * anim))
        y = gain(contour(best, pts, bumps), db)
        out.append(y)
        if j < len(ps) - 1:
            out.append(np.zeros(int(sr * pause), np.float32))
    return np.concatenate(out), sr

def synth(text, who, path, hl=()):
    x, sr = synth_line(text, who, hl)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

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
    _, filt, _ = VOICES[ln["who"]]
    raw = f"{BUILD}/line{i:02d}_raw.wav"
    out = f"{BUILD}/line{i:02d}.wav"
    synth(ln["text"], ln["who"], raw, ln.get("hl", []))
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
