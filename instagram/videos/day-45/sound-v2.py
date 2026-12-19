# Synthesises the sound-effects track and a soft background-music bed for the Day 39 edit.
# python3 sound.py <out_dir> <duration_seconds>
import sys, wave
import numpy as np

SR = 44100
out_dir, dur = sys.argv[1], float(sys.argv[2])
N = int(SR * dur) + SR
rng = np.random.default_rng(7)
t_ = lambda d: np.arange(int(SR * d)) / SR

def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def whoosh(d=0.45, up=True):
    n = int(SR * d); x = rng.standard_normal(n)
    # sweep a simple one-pole low-pass cutoff for a rushing-air sound
    cut = np.linspace(0.02, 0.35, n) if up else np.linspace(0.35, 0.02, n)
    y = np.zeros(n); s = 0.0
    for i in range(n): s += cut[i] * (x[i] - s); y[i] = s
    shape = np.sin(np.linspace(0, np.pi, n)) ** 2
    return 0.9 * y * shape / (np.abs(y).max() + 1e-9)

def pop(f=520):
    t = t_(0.12); f_t = f * (1 + 2.5 * np.exp(-t * 60))
    return 0.6 * np.sin(2 * np.pi * np.cumsum(f_t) / SR) * env(len(t), 0.002, 0.03)

def chime(notes=(1046.5, 1318.5, 1568.0, 2093.0), gap=0.07):
    out = np.zeros(int(SR * (gap * len(notes) + 0.9)))
    for i, f in enumerate(notes):
        t = t_(0.8); tone = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env(len(t), 0.003, 0.25)
        s = int(SR * gap * i); out[s:s + len(t)] += 0.32 * tone
    return out

def ding():
    t = t_(1.2); f = 1567.98
    return 0.45 * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * env(len(t), 0.002, 0.45)

def tick(hi=True):
    t = t_(0.05); f = 2200 if hi else 1700
    return 0.22 * np.sin(2 * np.pi * f * t) * env(len(t), 0.001, 0.012)

def blow(d=1.5):
    n = int(SR * d); x = rng.standard_normal(n); y = np.zeros(n); s = 0.0
    for i in range(n): s += 0.08 * (x[i] - s); y[i] = s
    shape = np.minimum(1, np.arange(n) / (0.15 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.5 * SR))
    return 0.9 * y * shape / (np.abs(y).max() + 1e-9)

sfx = np.zeros(N)
def put(t, sound, gain=1.0):
    s = int(t * SR); e = min(N, s + len(sound))
    if s < N: sfx[s:e] += gain * sound[:e - s]

def vroom(d=1.0, rise=True):
    t = t_(d); f = (70 + 110 * (t / d) ** 0.7) if rise else (150 - 60 * t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.5 + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3.01 * ph)
    rumble = 1 + 0.4 * np.sin(2 * np.pi * 28 * t)
    return 0.35 * x * rumble * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.25)

def slide_down(d=1.2):
    t = t_(d); f = 700 * np.exp(-t * 1.1)
    return 0.3 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.3)

# Day 45 biggest mistake (comic-strip format, edit-v3.html)
def buzzer(d=0.45):
    t = t_(d); x = np.sign(np.sin(2 * np.pi * 140 * t)) * 0.5 + np.sin(2 * np.pi * 70 * t) * 0.5
    return 0.22 * x * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.08)
def boing(f=300, d=0.35):
    t = t_(d); fr = f * (1 + 0.6 * np.exp(-t * 12)) * (1 + 0.08 * np.sin(2 * np.pi * 18 * t))
    return 0.35 * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 6)
def thud(d=0.4):
    t = t_(d); f = 110 * np.exp(-t * 6) + 40
    return 0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + 0.15 * np.random.randn(len(t)) * np.exp(-t * 40)
for t in (5.5, 8.2, 11.0, 16.0, 19.5, 21.5, 25.0, 29.2, 34.0, 38.0, 42.5, 45.5, 50.5, 54.0):
    put(t - 0.08, whoosh(0.32), 0.45)
put(0.4, pop(600)); put(1.0, pop(700)); put(1.6, buzzer(), 0.8); put(3.2, pop(640)); put(3.4, pop(560))
for k in range(7):
    put(5.9 + 0.28 * k, boing(260 + 40 * k), 0.6)
put(8.25, boing(220), 0.7); put(8.5, pop(640)); put(9.6, pop(500)); put(9.7, thud(), 0.8); put(10.1, buzzer(0.3), 0.6)
for k, t in enumerate((11.2, 12.0, 12.7, 13.6, 14.3, 15.0)):
    put(t, boing(300 + 50 * k), 0.6)
put(16.2, pop(600)); put(17.2, thud(), 0.8); put(17.6, thud(), 0.8); put(17.3, slide_down(0.9), 0.5)
put(19.6, pop(600)); put(19.9, thud(), 1.0); put(20.0, buzzer(), 0.6)
put(21.55, pop(560)); put(22.0, pop(620)); put(22.6, buzzer(0.35), 0.7); put(23.8, pop(500))
put(25.05, pop(560)); put(25.2, pop(640)); put(25.6, pop(720)); put(25.65, chime(), 0.6); put(26.8, pop(520))
put(29.3, pop(560)); put(29.5, pop(640)); put(31.0, buzzer(0.3), 0.6); put(32.0, pop(620)); put(32.5, buzzer(0.25), 0.5); put(32.8, pop(660)); put(33.3, buzzer(0.25), 0.5)
put(34.1, pop(560)); put(34.8, pop(680)); put(35.2, ding(), 0.6); put(36.2, pop(720)); put(36.6, ding(), 0.6)
put(38.2, pop(600)); put(38.6, pop(700)); put(40.3, pop(640)); put(40.5, pop(560))
put(42.6, pop(520)); put(43.3, pop(600))
for k in range(3):
    put(43.6 + 0.35 * k, pop(680 + 60 * k))
put(44.4, chime(), 0.6)
put(45.7, pop(600)); put(46.0, pop(720)); put(47.0, pop(640)); put(47.6, pop(560)); put(48.6, ding(), 0.6)
put(50.6, pop(520)); put(50.8, pop(600)); put(51.0, pop(660)); put(51.6, pop(720)); put(51.65, chime((783.99, 1046.5, 1318.5, 1567.98)), 0.7)
put(54.05, pop(600)); put(55.0, pop(680)); put(55.2, whoosh(0.6), 0.5); put(55.6, pop(640)); put(56.8, tick(True), 1.0); put(56.85, ding(), 0.6)

# ---- soft background music: ukulele-like plucks, C - G - Am - F, 96 bpm ----
music = np.zeros(N)
beat = 60 / 96
chords = [(261.63, 329.63, 392.0), (196.0, 246.94, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 349.23)]
def pluck(f, d=0.9):
    t = t_(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t)) * env(len(t), 0.004, 0.22)
pattern = [0, 1, 2, 1, 0, 2, 1, 2]  # arpeggio note index per half-beat
time = 0.0; bar = 0
while time < dur + 1:
    ch = chords[bar % 4]
    for k, idx in enumerate(pattern):
        s = int((time + k * beat / 2) * SR); p = pluck(ch[idx] * (1 if k < 4 else 2) / (1 if k < 4 else 2))
        if s >= N: continue
        e = min(N, s + len(p)); music[s:e] += 0.16 * p[:e - s]
    bs = int(time * SR); b = pluck(ch[0] / 2, 1.6); e = min(N, bs + len(b))
    if bs < N: music[bs:e] += 0.2 * b[:e - bs]
    time += 4 * beat; bar += 1
fade = np.ones(N); fl = int(1.5 * SR); end = int(dur * SR)
fade[end - fl:end] = np.linspace(1, 0, fl); fade[end:] = 0
music *= fade

def save(name, x):
    x = np.clip(x, -1, 1); st = np.stack([x, x], 1)
    with wave.open(f'{out_dir}/{name}', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
save('sfx.wav', sfx[:int(dur * SR)]); save('music.wav', music[:int(dur * SR)])
print('ok')
