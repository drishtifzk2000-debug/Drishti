# Original soundtrack for the New Year 2027 blessings reel (nothing sampled): tanpura-like drone (Sa-Pa),
# a temple bell on every word, deep booms on scene changes, a conch-like swell at the start and at "har har
# mahadev", a damru roll before it, soft fire crackle. Times are read from WORDS / SCENES in edit.html.
# python3 sound.py <out_dir> <duration>
import re, sys, wave, numpy as np
SR = 44100; out, dur = sys.argv[1], float(sys.argv[2]); N = int(SR * dur); rng = np.random.default_rng(3)
src = open(__file__.replace('sound.py', 'edit.html'), encoding='utf-8').read()
words = [float(x) for x in re.findall(r"\[([\d.]+), '[^']+', '[^']*'\]", src)]
scenes = [float(x) for x in re.findall(r"\[([\d.]+), '(?:kalash|bokeh|garland|diya|bilva|leaf|fire|linga|halo|outro)'\]", src)]
t = np.arange(N) / SR; mix = np.zeros(N)
def put(t0, x, g):
    i = int(t0 * SR); j = min(N, i + len(x))
    if 0 <= i < N: mix[i:j] += g * x[:j - i]
tt = lambda d: np.arange(int(SR * d)) / SR
# drone: Sa (C#3) and Pa, rich harmonics with slow beating; swells in
sa = 138.6; drone = np.zeros(N)
for f, a in ((sa, 1.0), (sa * 1.5, 0.6), (sa * 2, 0.7), (sa / 2, 0.5)):
    for h in range(1, 9): drone += a / h ** 1.2 * np.sin(2 * np.pi * f * h * t * (1 + 0.0007 * h) + 0.3 * np.sin(2 * np.pi * 0.21 * h * t))
drone *= 0.025 * (0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t)) * np.minimum(1, t / 2.0) * np.clip((dur - t) / 2.0, 0, 1)
mix += drone
def bell(f=660, d=3.5):
    x = tt(d); return sum(a * np.sin(2 * np.pi * f * r * x) * np.exp(-x / (d * dd)) for r, a, dd in ((1, 1, .5), (2.32, .5, .28), (4.25, .3, .14), (5.4, .2, .1), (0.5, .4, .7))) * np.minimum(1, x / 0.002)
def boom(d=2.0):
    x = tt(d); return np.sin(2 * np.pi * (48 + 30 * np.exp(-x * 6)) * x) * np.exp(-x / 0.6) + 0.3 * rng.standard_normal(len(x)) * np.exp(-x / 0.05)
def conch(d=2.8):
    x = tt(d); f = sa * 2 * (1 + 0.01 * np.sin(2 * np.pi * 5 * x)) * (0.97 + 0.03 * np.minimum(1, x / 0.6)); ph = 2 * np.pi * np.cumsum(f) / SR
    return sum(np.sin(ph * h) / h for h in range(1, 7)) * np.minimum(1, x / 0.5) * np.clip((d - x) / 0.8, 0, 1)
def damru(d=1.2):
    x = np.zeros(int(SR * d)); r = 0.0
    while r < d - 0.05:
        i = int(r * SR); y = tt(0.06); hit = np.sin(2 * np.pi * (180 + 80 * np.exp(-y * 60)) * y) * np.exp(-y / 0.02); x[i:i + len(y)] += hit[:len(x) - i]; r += 0.07 - 0.03 * r / d
    return x
for i, w in enumerate(words): put(w, bell(620 if i % 2 else 740), 0.22)
for s in scenes[1:]: put(s - 0.05, boom(), 0.35)
put(0.0, conch(), 0.12); put(33.4, conch(3.0), 0.14); put(32.15, damru(), 0.35); put(10.6, boom(2.5), 0.4)
crack = (rng.random(N) > 0.9985) * rng.uniform(-0.4, 0.4, N); crack = np.convolve(crack, np.ones(12) / 12, 'same')
fire = ((t > 15.4) & (t < 26.4)).astype(float); mix += crack * np.convolve(fire, np.ones(SR) / SR, 'same') * 0.5
mix *= np.clip((dur - t) / 1.2, 0, 1); mix = np.tanh(1.4 * mix / (np.abs(mix).max() + 1e-9)) * 0.8
with wave.open(f'{out}/music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
print('ok', len(words), 'words', len(scenes), 'scenes')
