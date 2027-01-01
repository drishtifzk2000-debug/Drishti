# Mixed LOW under her voice (sfx 0.14, music 0.07, music ducks while she talks) so parents hear every word.
# Sound design for the Day 58 edit (reference style: a whoosh on every keyword and picture, pops on the small
# lines and callouts, dings on "right" moments, a camera-flash swish into each picture) + a soft original music bed.
# Event times are read from WORDS / PICS in edit.html.  python3 sound.py <out_dir> <duration>
import re, sys, wave, numpy as np
SR = 44100; out, dur = sys.argv[1], float(sys.argv[2]); N = int(SR * dur); rng = np.random.default_rng(5)
src = open(__file__.replace('sound.py', 'edit.html'), encoding='utf-8').read()
words = [float(a) for a in re.findall(r"^  \[([\d.]+), [\d.]+, '[^']+', '[^']*', '\w+'\]", src, re.M)]
pics = [(float(a), k) for a, k in re.findall(r"\[([\d.]+), [\d.]+, '(point|dinner|happy|icons)'\]", src)]
sfx = np.zeros(N); T = lambda d: np.arange(int(SR * d)) / SR
def put(t0, x, g):
    i = int(t0 * SR); j = min(N, i + len(x))
    if 0 <= i < N: sfx[i:j] += g * x[:j - i]
def whoosh(d=0.4):
    n = rng.standard_normal(int(SR * d)); x = T(d); env = np.sin(np.pi * np.minimum(1, x / d)) ** 2
    y = np.zeros_like(n); a = 0.0; c = np.linspace(0.02, 0.35, len(n))
    for i in range(len(n)): a += c[i] * (n[i] - a); y[i] = a
    return y * env * 2.2
def pop(f=650): x = T(0.12); return np.sin(2 * np.pi * f * x * (1 + 2 * np.exp(-x * 40))) * np.exp(-x / 0.03)
def ding(f=1320): x = T(0.9); return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2.76 * f * x)) * np.exp(-x / 0.25)
def swish(): x = T(0.25); return rng.standard_normal(len(x)) * np.exp(-x / 0.05) * 0.5 + np.sin(2 * np.pi * 2400 * x) * np.exp(-x / 0.02) * 0.3
def thud(): x = T(0.4); return np.sin(2 * np.pi * (70 + 60 * np.exp(-x * 30)) * x) * np.exp(-x / 0.12)
for w in words: put(w, whoosh(0.35), 0.35); put(w + 0.27, pop(700), 0.3)
for t0, k in pics: put(t0 - 0.15, whoosh(0.3), 0.3); put(t0, swish(), 0.35)
put(0.0, thud(), 0.5); put(7.68 + 0.8, thud(), 0.4)                                # hook hit, red strike on MERA/TERA
for k2, tc in enumerate((0.05, 2.05, 3.55)): put(tc, pop(620 + 160 * k2), 0.35); put(tc + 0.05, ding(1350 + 120 * k2), 0.15)   # glass callouts
put(4.25, ding(), 0.25); put(15.3 + 0.4, pop(760), 0.4); put(15.7, ding(1500), 0.3)
for d in (0.4, 0.8, 1.4): put(18.3 + d, pop(560 + 200 * d), 0.3)
put(26.7, pop(800), 0.4); put(26.75, ding(1400), 0.2)
# soft original bed: warm pluck arpeggio, I-V-vi-IV in D, 100 bpm
t = np.arange(N) / SR; music = np.zeros(N); beat = 0.6
ch = [(293.7, 370.0, 440.0), (220.0, 277.2, 329.6), (246.9, 293.7, 370.0), (196.0, 246.9, 293.7)]
k = 0; tm = 0.0
while tm < dur:
    c = ch[(k // 8) % 4]; f = c[k % 3] * (2 if k % 8 >= 4 else 1); x = T(0.7); p = (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x)) * np.exp(-x / 0.25)
    i = int(tm * SR); j = min(N, i + len(p)); music[i:j] += 0.1 * p[:j - i]; tm += beat / 2; k += 1
music *= np.minimum(1, t / 0.8) * np.clip((dur - t) / 1.2, 0, 1)
def save(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(f'{out}/{name}', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([x, x], 1) * 32767).astype(np.int16).tobytes())
save('sfx.wav', sfx * 0.9); save('music.wav', music); print('ok', len(words), 'words', len(pics), 'pics')
