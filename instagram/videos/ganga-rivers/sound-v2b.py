# Synthesises the sound-effects track and a soft background-music bed for the Ganga river system reel.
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

# Ganga river system reel (living river map)
def buzzer(d=0.45):
    t = t_(d); x = np.sign(np.sin(2 * np.pi * 140 * t)) * 0.5 + np.sin(2 * np.pi * 70 * t) * 0.5
    return 0.22 * x * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.08)
def boing(f=300, d=0.35):
    t = t_(d); fr = f * (1 + 0.6 * np.exp(-t * 12)) * (1 + 0.08 * np.sin(2 * np.pi * 18 * t))
    return 0.35 * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 6)
def splash(d=0.6):
    # soft water splash: band-limited noise burst with a falling bubble tone
    t = t_(d); n = rng.standard_normal(len(t)); n = np.convolve(n, np.ones(12) / 12, mode='same')
    bub = np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 5) + 300) / SR) * np.exp(-t * 9)
    return (0.35 * n * np.exp(-t * 7) + 0.25 * bub) * np.minimum(1, t / 0.01)
def flow(d=1.6):
    # gentle stream while a river is drawn
    t = t_(d); n = rng.standard_normal(len(t)); n = np.convolve(n, np.ones(30) / 30, mode='same')
    return 0.5 * n * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)) * np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.4)
def gong(f=196.0, d=2.0):
    t = t_(d); return 0.3 * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f * t) + 0.3 * np.sin(2 * np.pi * 5.4 * f * t)) * np.exp(-t * 2.2) * np.minimum(1, t / 0.005)
# fact-card changes (v2 timeline)
for t in (4.5, 7.0, 8.8, 15.5, 22.5, 29.5, 36.0, 40.5, 45.0, 50.0, 53.0, 60.5, 64.5, 70.0, 73.5, 79.0, 88.0, 92.0, 97.0, 101.0, 104.0, 112.5, 119.5):
    put(t - 0.08, whoosh(0.32), 0.35)
put(0.1, pop(520)); put(0.5, pop(640)); put(0.6, splash(), 0.4)
for k in range(5): put(4.7 + k * 0.15, pop(600 + 60 * k), 0.5)
for k in range(4): put(7.2 + k * 0.25, pop(560 + 70 * k), 0.6)
for t in (9.0, 16.0, 23.2, 30.0): put(t, pop(600))
for t in (10.8, 17.8, 25.0, 32.7): put(t, chime((1568.0, 2093.0, 2637.0), 0.05), 0.35)
for t, d in ((13.2, 2.2), (20.5, 2.2), (27.0, 2.2), (34.0, 2.2), (40.6, 2.2), (42.5, 1.8), (50.6, 1.8), (61.6, 2.0), (70.6, 2.0), (80.0, 2.8), (83.1, 2.2), (93.8, 2.2), (95.6, 1.8), (119.6, 1.8)):
    put(t, flow(d), 0.45)
put(36.4, ding(), 0.5); put(36.5, chime(), 0.4)
for k in range(5): put(37.4 + k * 0.3, pop(620 + 60 * k), 0.6)
for t in (47.3, 65.8, 74.3, 89.8, 98.3): put(t, splash(), 0.7); put(t + 0.05, ding(), 0.7)
put(53.2, pop(560)); put(53.8, buzzer(0.3), 0.4); put(54.4, pop(640)); put(57.5, ding(), 0.6)
put(67.3, chime((1318.5, 1568.0, 2093.0), 0.06), 0.5)
put(75.3, pop(600)); put(75.9, boing(380), 0.5); put(76.3, pop(660)); put(76.8, pop(720)); put(77.3, ding(), 0.5)
put(92.3, ding(), 0.6)
put(101.0, gong(), 0.8); put(101.05, chime(), 0.7); put(101.2, flow(1.6), 0.5)
for t in (104.8, 105.8, 107.0, 108.3, 110.3): put(t, pop(620))
put(112.6, ding(), 0.6)
for k, t in enumerate((114.5, 115.5, 116.5, 117.5, 118.5)): put(t, tick(k % 2 == 0), 0.8)
put(121.6, splash(), 0.7); put(122.0, chime(), 0.6); put(122.4, pop(700))
put(124.4, pop(600)); put(124.7, pop(700)); put(124.9, pop(760)); put(124.5, chime((1046.5, 1318.5, 1568.0, 2093.0)), 0.6)
for k in range(5): put(124.55 + k * 0.35, tick(k % 2 == 0), 0.5)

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
