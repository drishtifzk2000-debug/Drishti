"""Sound design for the GRWM + study-with-me vlog, YouTube 16:9 (mixed UNDER her own voice + song track).

Usage: python3 sound.py <outdir> <duration>
Writes <outdir>/sfx.wav (keyboard typing timed to the typed labels, whooshes on cuts,
pops on tick stamps, pen scratch on the syllabus shots, follow click) and
<outdir>/lofi.wav (a soft, original lo-fi bed: Rhodes-like chords, vinyl crackle, a gentle kick/hat).
Shot times and label texts are read from edit.html so the clicks always match the typing.
"""
import re, sys, wave, numpy as np

SR = 44100
out, dur = sys.argv[1], float(sys.argv[2])
N = int(SR * dur)
rng = np.random.default_rng(7)
src = open(__file__.replace('sound.py', 'edit.html')).read()
shots = [(float(a), k, (t[1:-1] if t != 'null' else None), z) for a, k, t, z in
         re.findall(r"\[([\d.]+), '(\w+)', ('[^']*'|\"[^\"]*\"|null), '(\w+)'\]", src)]
TYPE = float(re.search(r"const TYPE = ([\d.]+)", src).group(1))
ends = [s[0] for s in shots[1:]] + [dur]

sfx = np.zeros(N)
def put(t, x, g):
    i = int(t * SR)
    if 0 <= i < N:
        j = min(N, i + len(x)); sfx[i:j] += g * x[: j - i]

def env(n, a=0.002, d=0.05):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def key_click(var):
    n = int(0.05 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    hp = np.diff(noise, prepend=0)                       # bright "clack"
    body = np.sin(2 * np.pi * (1800 + 400 * var) * t) * np.exp(-t / 0.006)
    thock = np.sin(2 * np.pi * (180 + 40 * var) * t) * np.exp(-t / 0.012)
    return (0.55 * hp * env(n, 0.0005, 0.008) + 0.35 * body + 0.5 * thock) * 0.8

def space_bar():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return (np.diff(rng.standard_normal(n), prepend=0) * env(n, 0.001, 0.015) * 0.5 + np.sin(2 * np.pi * 140 * t) * np.exp(-t / 0.02) * 0.6)

def whoosh(d=0.35):
    n = int(d * SR); x = rng.standard_normal(n)
    # sweep a simple one-pole low-pass from dark to bright and back
    a = 0.02 + 0.25 * np.sin(np.pi * np.arange(n) / n) ** 2
    y = np.zeros(n); s = 0.0
    for i in range(n): s += a[i] * (x[i] - s); y[i] = s
    return y * np.sin(np.pi * np.arange(n) / n) ** 1.5 * 2.2

def pop(f=600):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t * (1 + 2.5 * np.exp(-t / 0.015))) * env(n, 0.001, 0.04)

def ding():
    n = int(0.9 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * env(n, 0.002, 0.25) * 0.5

def scratch(d=1.2):
    n = int(d * SR); x = rng.standard_normal(n); y = np.diff(x, prepend=0)
    t = np.arange(n) / SR
    strokes = (np.sin(2 * np.pi * 3.2 * t) > 0.2).astype(float)      # pen strokes on/off
    sm = np.convolve(strokes, np.ones(400) / 400, 'same')
    return y * sm * 0.12

# typing: one click per typed character (space -> space bar), slight timing humanisation
for (t0, kind, txt, z), t1 in zip(shots, ends):
    if not txt: continue
    for c, ch in enumerate(txt):
        tt = t0 + 0.15 + c * TYPE + rng.uniform(-0.006, 0.006)
        if tt > t1 - 0.05: break
        put(tt, space_bar() if ch == ' ' else key_click(rng.uniform(-1, 1)), 0.32 if ch == ' ' else 0.28)
    put(t0 + 0.15 + min(len(txt), (t1 - t0 - 0.2) / TYPE) * TYPE + 0.05, key_click(0.8), 0.32)   # final "enter"

# cuts: whoosh into every punch zoom, soft swish on the others; ticks and stamps
for (t0, kind, txt, z) in shots[1:]:
    put(t0 - 0.12, whoosh(0.35 if z == 'punch' else 0.25), 0.32 if z == 'punch' else 0.16)
for (t0, kind, txt, z), t1 in zip(shots, ends):
    if kind in ('hook', 'notes', 'pen'):
        put(t0 + 0.05, scratch(min(1.2, t1 - t0 - 0.1)), 1.0)
    if kind in ('tick', 'hook'):
        put(t0 + (1.0 if kind == 'hook' else 0.6), pop(720), 0.45); put(t0 + (1.0 if kind == 'hook' else 0.6) + 0.03, ding(), 0.25)
put(0.0, pop(520), 0.45); put(0.2, pop(660), 0.3)
# die-cut stickers: a pop when each one lands (times read from STICKERS in edit.html)
for t0 in re.findall(r"^  \[([\d.]+), [\d.]+, '(?:pacifico|bangers|marker)'", src, re.M):
    put(float(t0) + 0.05, pop(rng.uniform(560, 820)), 0.35)
put(8.5, whoosh(0.5), 0.35)                                            # preview -> vlog
put(191.5 + 0.6, pop(760), 0.45); put(191.5 + 0.63, ding(), 0.25)    # session-done check

# ---- original lo-fi bed (no samples, nothing copyrighted) ----
t = np.arange(N) / SR
bpm = 78; beat = 60 / bpm
chords = [[220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 349.23], [164.81, 207.65, 246.94, 329.63]]
lofi = np.zeros(N)
bar = 4 * beat
for b in range(int(dur / bar) + 2):
    ch = chords[b % 4]; s = int(b * bar * SR); n = int(bar * SR)
    if s >= N: break
    n = min(n, N - s); tt = np.arange(n) / SR
    tone = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 5 * tt)) * (0.9 ** k) for k, f in enumerate(ch))
    tone *= np.minimum(1, tt / 0.08) * np.exp(-tt / 2.4) * 0.12
    lofi[s:s + n] += tone
for k in range(int(dur / beat) + 1):
    s = int(k * beat * SR)
    if s >= N: break
    n = min(int(0.25 * SR), N - s); tt = np.arange(n) / SR
    if k % 2 == 0: lofi[s:s + n] += np.sin(2 * np.pi * 55 * tt * (1 + np.exp(-tt / 0.02))) * np.exp(-tt / 0.09) * 0.35
    hs = s + int(beat / 2 * SR)
    if hs < N:
        m = min(int(0.05 * SR), N - hs); lofi[hs:hs + m] += np.diff(rng.standard_normal(m), prepend=0) * np.exp(-np.arange(m) / SR / 0.01) * 0.05
crackle = (rng.random(N) > 0.9993) * rng.uniform(-0.25, 0.25, N); lofi += np.convolve(crackle, np.ones(30) / 30, 'same')
y = np.zeros(N); s = 0.0                                   # warm low-pass
for i in range(0, N):
    s += 0.18 * (lofi[i] - s); y[i] = s
lofi = y * np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.5)

def write(name, x):
    x = x / max(1e-9, np.max(np.abs(x))) * 0.9
    st = np.stack([x, x], 1); w = wave.open(f'{out}/{name}', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes()); w.close()
write('sfx.wav', sfx); write('lofi.wav', lofi)
print('ok')
