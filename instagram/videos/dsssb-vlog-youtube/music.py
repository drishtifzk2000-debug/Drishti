"""Original lo-fi soundtrack for the FULL 4-part DSSSB study vlog (no samples, nothing copyrighted).

Usage: python3 music.py <out.wav> [duration]
Sections follow the parts of the full video (see join-full.sh):
  0:00   Part 1  "morning"   bright Rhodes chords + melody + full beat
  0:57   Part 2  "focus"     softer: no snare, pad + sparse melody (study-with-me timelapse)
  1:32   Part 3  "flow"      beat back in, new melody
  2:14   Part 4  "done"      uplifting progression, higher melody, resolves on the final "Done"
A short tom fill + riser leads into each new part.
"""
import sys, wave, numpy as np

SR = 44100
out = sys.argv[1]
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 169.2
PARTS = [0.0, 57.533, 92.233, 134.433, DUR]
N = int(SR * DUR)
rng = np.random.default_rng(29)
BPM = 84; BEAT = 60 / BPM; BAR = 4 * BEAT
L = np.zeros(N); R = np.zeros(N)

def add(t, x, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    j = min(N, i + len(x)); x = x[: j - i] * g
    L[i:j] += x * (1 - max(0, pan)); R[i:j] += x * (1 + min(0, pan))

def midi(m): return 440.0 * 2 ** ((m - 69) / 12)

def rhodes(f, d):
    n = int(d * SR); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.01) * np.exp(-t / 1.6)
    x = np.sin(2 * np.pi * f * t + 0.8 * np.exp(-t / 0.3) * np.sin(2 * np.pi * 2 * f * t))
    x += 0.25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.4)
    return x * env * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))       # tremolo

def pluck(f, d):
    n = int(d * SR); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.004) * np.exp(-t / 0.35)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.1 * np.sin(2 * np.pi * 4 * f * t)) * env

def pad(f, d):
    n = int(d * SR); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.8)
    return sum(np.sin(2 * np.pi * f * (1 + dt) * t) for dt in (-0.004, 0, 0.004)) / 3 * env

def bass(f, d):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.01) * np.exp(-t / 0.5)

def kick():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 50 * t * (1 + 1.5 * np.exp(-t / 0.03))) * np.exp(-t / 0.12)

def snare():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (0.6 * rng.standard_normal(n) * np.exp(-t / 0.06) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05))

def hat(o=False):
    n = int((0.12 if o else 0.04) * SR); t = np.arange(n) / SR
    return np.diff(rng.standard_normal(n), prepend=0) * np.exp(-t / (0.05 if o else 0.012))

def tom(f):
    n = int(0.3 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t * (1 + 0.3 * np.exp(-t / 0.05))) * np.exp(-t / 0.15)

def riser(d):
    n = int(d * SR); t = np.arange(n) / SR
    return np.diff(rng.standard_normal(n), prepend=0) * (t / d) ** 2 * 0.5

# chord progressions (MIDI, root first) and melodies (beat offset, midi, length in beats) per section
PROG = {
  'morning': [[48, 64, 67, 71, 74], [45, 64, 67, 69, 72], [41, 64, 65, 69, 72], [43, 62, 67, 71, 74]],   # Cmaj9 Am9 Fmaj7 G6
  'focus':   [[45, 64, 67, 72], [41, 64, 69, 72], [48, 64, 67, 71], [43, 62, 67, 71]],               # Am7 Fmaj7 Cmaj7 G
  'flow':    [[50, 65, 69, 72], [43, 65, 67, 71], [48, 64, 67, 71], [45, 64, 67, 72]],               # Dm7 G7 Cmaj7 Am7
  'done':    [[41, 65, 69, 72, 76], [43, 67, 71, 74], [40, 64, 67, 71], [45, 64, 69, 72, 76]],       # Fmaj9 G Em7 Am9
}
MEL = {
  'morning': [(0, 76, 1), (1, 79, 0.5), (1.5, 76, 0.5), (2, 74, 1.5), (4, 72, 1), (5, 74, 0.5), (5.5, 76, 1.5), (8, 77, 1), (9, 76, 1), (10, 72, 2), (12, 74, 1), (13, 71, 1), (14, 67, 2)],
  'focus':   [(0, 76, 2), (4, 72, 2), (8, 76, 1), (9, 74, 1), (12, 71, 3)],
  'flow':    [(0, 77, 0.5), (0.5, 76, 0.5), (1, 74, 1), (2, 72, 1), (4, 74, 0.5), (4.5, 77, 0.5), (5, 79, 1.5), (8, 76, 1), (9, 72, 1), (10, 74, 1), (12, 71, 1), (13, 72, 2)],
  'done':    [(0, 81, 1), (1, 79, 0.5), (1.5, 77, 0.5), (2, 76, 1), (3, 77, 1), (4, 79, 2), (6, 74, 1), (8, 76, 1), (9, 79, 1), (10, 84, 2), (12, 81, 1), (13, 79, 1), (14, 76, 2)],
}
SEC = ['morning', 'focus', 'flow', 'done']

for si, name in enumerate(SEC):
    s0, s1 = PARTS[si], PARTS[si + 1]
    nb = int(np.ceil((s1 - s0) / BAR))
    for b in range(nb):
        bt = s0 + b * BAR
        if bt >= s1: break
        ch = PROG[name][b % 4]; last_bar = bt + BAR > s1 - 0.01
        dur = min(BAR, s1 - bt) + 0.6
        # chords: two hits per bar (beat 1 and the "and" of 2), slightly strummed
        for hit, g in ((0, 1.0), (1.5 * BEAT, 0.55)):
            if bt + hit >= s1: continue
            for k, m in enumerate(ch[1:]):
                add(bt + hit + 0.012 * k, rhodes(midi(m), dur - hit), 0.055 * g, pan=(k - 1.5) * 0.15)
        add(bt, bass(midi(ch[0] - 12), BEAT * 1.8), 0.32); add(bt + 2 * BEAT, bass(midi(ch[0] - 12 + 7), BEAT * 1.5), 0.24)
        if name == 'focus':
            for m in ch[1:3]: add(bt, pad(midi(m + 12), min(BAR, s1 - bt) + 0.4), 0.05)
        # drums (swung eighths); 'focus' is kick + hat only; first bar of a part builds in
        for e in range(8):
            et = bt + e * BEAT / 2 + (0.06 if e % 2 else 0)
            if et >= s1 - 0.05: break
            if e in (0, 5) or (name != 'focus' and e == 3 and b % 2): add(et, kick(), 0.55)
            if name != 'focus' and e in (2, 6): add(et, snare(), 0.18, pan=0.1)
            add(et, hat(e == 7 and b % 2 == 1), 0.05 if name == 'focus' else 0.07, pan=-0.3)
    # melody, repeated every 4 bars, rests on the 2nd half of each 8-bar phrase in 'focus'
    for rep in range(int(np.ceil((s1 - s0) / (4 * BAR)))):
        r0 = s0 + rep * 4 * BAR
        if name == 'focus' and rep % 2: continue
        for (ob, m, ln) in MEL[name]:
            nt = r0 + ob * BEAT
            if nt < s1 - 0.3: add(nt, pluck(midi(m), ln * BEAT + 0.4), 0.11, pan=0.25)
    # transition into the next part: tom fill + riser in the last beat(s)
    if si < 3:
        for k, f in enumerate((180, 150, 120)): add(s1 - 0.42 + k * 0.13, tom(f), 0.25)
        add(s1 - 1.6, riser(1.6), 0.25)

# ending: resolve on C (Cmaj9) on the last "Done" and let it ring
end_t = DUR - 2.6
for k, m in enumerate([60, 64, 67, 71, 74, 79]): add(end_t + 0.03 * k, rhodes(midi(m), 2.6), 0.06, pan=(k - 2.5) * 0.12)
add(end_t, bass(midi(36), 2.4), 0.3)

# vinyl crackle + warm low-pass (FFT) + gentle fades
crack = (rng.random(N) > 0.9994) * rng.uniform(-0.3, 0.3, N); crack = np.convolve(crack, np.ones(20) / 20, 'same')
L += crack; R += crack
def lowpass(x, fc=5200):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / np.sqrt(1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
L, R = lowpass(L), lowpass(R)
t = np.arange(N) / SR; fade = np.minimum(1, t / 0.8) * np.minimum(1, (DUR - t) / 1.2)
L *= fade; R *= fade
rms = np.sqrt((np.mean(L ** 2) + np.mean(R ** 2)) / 2); L, R = L / rms * 0.16, R / rms * 0.16   # level by loudness, then
L, R = np.tanh(L * 1.6) / 1.6, np.tanh(R * 1.6) / 1.6                                             # soft-clip the stray peaks
peak = max(np.abs(L).max(), np.abs(R).max()); L, R = L / peak * 0.9, R / peak * 0.9
st = np.stack([L, R], 1); w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype('<i2').tobytes()); w.close()
print('ok', round(DUR, 2), 's')
