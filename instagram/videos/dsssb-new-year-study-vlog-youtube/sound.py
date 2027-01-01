# Sound for the New Year study vlog. Her voice-over is the star: stickers get only SOFT pops/chimes, the preview gets
# a whoosh per clip + firework pops, and an original warm lo-fi bed runs under everything. The mix (see README line in
# edit.html header) keeps sfx ~-16 dB under her voice and ducks the music whenever she speaks.
# Event times are read from edit.html.   python3 sound.py <out_dir>
import re, sys, wave, numpy as np
SR = 44100; out = sys.argv[1]; rng = np.random.default_rng(11)
src = open(__file__.replace('sound.py', 'edit.html'), encoding='utf-8').read()
PRE = float(re.search(r'const PRE = ([\d.]+)', src).group(1)); SRC = float(re.search(r'SRC = ([\d.]+)', src).group(1)); dur = PRE + SRC; N = int(SR * dur)
stick = [float(a) for a in re.findall(r"^  \[([\d.]+), [\d.]+, '(?:bangers|pacifico|marker)'", src, re.M)]
chap = [float(a) for a in re.findall(r"\[([\d.]+), 'CH \d'", src)]
T = lambda d: np.arange(int(SR * d)) / SR; sfx = np.zeros(N)
def put(t0, x, g):
    i = int(t0 * SR); j = min(N, i + len(x))
    if 0 <= i < N: sfx[i:j] += g * x[:j - i]
def whoosh(d=0.35):
    n = rng.standard_normal(int(SR * d)); x = T(d); env = np.sin(np.pi * x / d) ** 2; y = np.zeros_like(n); a = 0.0; c = np.linspace(0.02, 0.3, len(n))
    for i in range(len(n)): a += c[i] * (n[i] - a); y[i] = a
    return y * env * 2
def pop(f=700): x = T(0.12); return np.sin(2 * np.pi * f * x * (1 + 1.5 * np.exp(-x * 40))) * np.exp(-x / 0.03)
def chime(f=1568): x = T(1.0); return (np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * 1.5 * f * x)) * np.exp(-x / 0.3)
def crackle(d=0.8): x = T(d); return rng.standard_normal(len(x)) * (rng.random(len(x)) < 0.02) * np.exp(-x / 0.3)
def boom(): x = T(0.5); return np.sin(2 * np.pi * (60 + 50 * np.exp(-x * 25)) * x) * np.exp(-x / 0.15)
# preview: whoosh per clip, firework boom + crackle
for k in range(5): put(k * 1.2 - 0.12, whoosh(0.3), 0.5)
for fw in (0.2, 1.5, 3.0, 4.3): put(fw, boom(), 0.5); put(fw + 0.1, crackle(), 0.35)
put(PRE - 0.1, chime(1760), 0.35)
for s in stick: put(PRE + s, pop(720), 0.5); put(PRE + s + 0.05, chime(1568 + 200 * (s % 3)), 0.12)
for c in chap: put(PRE + c, whoosh(0.3), 0.35)
for fw in (127.1, 128.4, 129.8, 131.1): put(PRE + fw, boom(), 0.3); put(PRE + fw + 0.1, crackle(), 0.2)
# original warm lo-fi bed: soft electric-piano chords I-vi-IV-V in F, 78 bpm, gentle kick + brushed hat
t = np.arange(N) / SR; music = np.zeros(N); beat = 60 / 78
ch = [(174.6, 220.0, 261.6, 329.6), (146.8, 174.6, 220.0, 261.6), (116.5, 146.8, 174.6, 220.0), (130.8, 164.8, 196.0, 233.1)]
bar = 0; tm = 0.0
while tm < dur:
    c = ch[bar % 4]; x = T(beat * 4); i = int(tm * SR); j = min(N, i + len(x))
    chord = sum(np.sin(2 * np.pi * f * x) * (1 + 0.3 * np.sin(2 * np.pi * 5 * x)) for f in c) * np.exp(-x / 2.2) * 0.05
    music[i:j] += chord[:j - i]
    for b in range(4):
        tb = tm + b * beat; kk = T(0.3); k0 = int(tb * SR); k1 = min(N, k0 + len(kk))
        if b % 2 == 0: music[k0:k1] += 0.12 * (np.sin(2 * np.pi * (55 + 40 * np.exp(-kk * 30)) * kk) * np.exp(-kk / 0.1))[:k1 - k0]
        hh = T(0.08); h0 = int((tb + beat / 2) * SR); h1 = min(N, h0 + len(hh)); music[h0:h1] += 0.02 * (rng.standard_normal(len(hh)) * np.exp(-hh / 0.02))[:h1 - h0]
    tm += beat * 4; bar += 1
music *= np.minimum(1, t / 0.5) * np.clip((dur - t) / 2.0, 0, 1)
def save(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(f'{out}/{name}', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([x, x], 1) * 32767).astype(np.int16).tobytes())
save('sfx.wav', sfx); save('music.wav', music / max(1e-9, np.abs(music).max()) * 0.8); print('ok', len(stick), 'stickers', len(chap), 'chapters', round(dur, 3))
