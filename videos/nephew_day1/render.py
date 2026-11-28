"""Day 1 / 365 — nephew memories montage (YouTube Shorts, 1080x1920).

Usage: python3 render.py <source.mp4> <out.mp4> [--preview]

- Re-cut to an ORIGINAL lullaby composed below (no copyrighted music -> no Content ID claims).
- Instagram song labels are cropped out; "Capture the Moment" template text is covered by caption pills.
- Black bars removed; the landscape photo gets a blurred fill.
- Warm dreamy grade, soft glow, Ken Burns drift, beat-timed dissolves, floating bokeh & hearts.
"""
import math, os, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
PREVIEW = "--preview" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_nephew")
os.makedirs(TMP, exist_ok=True)

BPM = 72
B = 60 / BPM  # one beat in seconds
TAIL = 2.6    # end card hold after the last bar

FONT_DIR = os.path.join(HERE, "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, {"script": "Dancing-plain.ttf", "round": "Fredoka-plain.ttf",
                                                      "sans": "Nunito-plain.ttf"}[name]), size)

CREAM = (255, 246, 236)
ROSE = (214, 96, 120)
DEEP = (120, 52, 70)

# ------------------------------------------------------------------ shots
# crop regions (source px, 720x1280 frame)
CTM = (65, 0, 590, 1049)          # drops the song label at the bottom; template text sits under the top pill
LAV = (0, 50, 648, 1230)          # removes black border
SHOTS = [
    # src_in, src_out, beats, crop, special, kenburns
    dict(a=0.05, b=2.80, beats=4, kb=(1.00, 1.06)),
    dict(a=2.86, b=4.55, beats=3, kb=(1.07, 1.01)),
    dict(a=4.62, b=6.40, beats=3, kb=(1.00, 1.06)),
    dict(a=6.45, b=8.80, beats=3, kb=(1.06, 1.00)),
    dict(a=8.87, b=10.52, beats=2, kb=(1.00, 1.05)),
    dict(a=10.57, b=11.90, beats=2, kb=(1.06, 1.01)),
    dict(a=11.95, b=13.30, beats=2, special="letterbox", lb=(0, 438, 720, 404), kb=(1.00, 1.04)),
    dict(a=13.36, b=16.50, beats=4, kb=(1.00, 1.06)),
    dict(a=16.57, b=19.68, beats=4, kb=(1.07, 1.01)),
    dict(a=19.74, b=22.27, beats=3, kb=(1.00, 1.06)),
    dict(a=22.32, b=23.90, beats=2, kb=(1.05, 1.00)),
    dict(a=23.94, b=24.48, beats=2, crop=CTM, kb=(1.0, 1.0)),
    # playtime burst (quick dissolves)
    dict(a=24.52, b=25.64, beats=2, crop=CTM, kb=(1.0, 1.0), xf=0.16),
    dict(a=25.69, b=26.31, beats=1, crop=(0, 0, 590, 1049), kb=(1.0, 1.0), xf=0.16),
    dict(a=26.36, b=27.77, beats=2, crop=(0, 0, 590, 1049), kb=(1.0, 1.0), xf=0.16),
    dict(a=27.81, b=28.44, beats=1, crop=CTM, kb=(1.0, 1.0), xf=0.16),
    dict(a=28.48, b=29.11, beats=2, crop=CTM, kb=(1.0, 1.0), xf=0.16),
    dict(a=29.30, b=33.40, beats=6, kb=(1.00, 1.06)),
    dict(a=37.70, b=39.90, beats=3, kb=(1.06, 1.00)),
    dict(a=41.00, b=45.00, beats=5, crop=LAV, kb=(1.00, 1.06)),
    dict(a=47.00, b=50.40, beats=4, kb=(1.06, 1.00)),
    dict(a=52.00, b=55.80, beats=4, kb=(1.00, 1.10), last=True),
]
XF = 0.42
t = 0.0
for i, s in enumerate(SHOTS):
    s["start"] = t
    t += s["beats"] * B
    s["end"] = t
MUSIC_BEATS = int(round(t / B))
SHOTS[-1]["end"] += TAIL
OUT_DUR = SHOTS[-1]["end"]
NFRAMES = int(round(OUT_DUR * FPS))
for i, s in enumerate(SHOTS):
    xin = SHOTS[i].get("xf", XF) if i > 0 else 0.0
    xout = SHOTS[i + 1].get("xf", XF) if i + 1 < len(SHOTS) else 0.0
    s["on"] = s["start"] - xin / 2
    s["off"] = s["end"] + xout / 2
    s["xin"], s["xout"] = xin, xout
    active = s["off"] - s["on"]
    s["speed"] = float(np.clip((s["b"] - s["a"]) / active, 0.45, 1.0))

def beat_t(beats): return beats * B
def shot_t(i): return SHOTS[i]["start"]

CAPTIONS = [  # (start, end, text, style)
    (shot_t(1) + 0.15, shot_t(2) - 0.1, "so tiny, so new", "low"),
    (shot_t(2) + 0.15, shot_t(4) - 0.1, "cuddle time", "low"),
    (shot_t(4) + 0.10, shot_t(5) - 0.1, "tiny fingers", "low"),
    (shot_t(5) + 0.10, shot_t(6) - 0.1, "sweet dreams", "low"),
    (shot_t(6) + 0.10, shot_t(7) - 0.1, "say cheese!", "low"),
    (shot_t(7) + 0.15, shot_t(8) - 0.1, "all the kisses", "low"),
    (shot_t(8) + 0.15, shot_t(9) - 0.1, "look at me!", "low"),
    (shot_t(9) + 0.15, shot_t(11) - 0.1, "growing every day", "low"),
    (shot_t(11) - 0.20, shot_t(12) + 0.02, "hold my hand", "pill"),
    (shot_t(12) - 0.02, shot_t(17) + 0.02, "playtime!", "pill"),
    (shot_t(17) + 0.15, shot_t(18) - 0.1, "clap clap!", "low"),
    (shot_t(18) + 0.15, shot_t(21) - 0.1, "my happy place", "low"),
]
TITLE = (0.0, shot_t(1) - 0.05)
ENDCARD = shot_t(len(SHOTS) - 1) + 0.6

# ------------------------------------------------------------------ frame readers
GRADE = ("colorbalance=rs=0.035:gs=0.01:bs=-0.035:rm=0.025:bm=-0.03:rh=0.01:bh=-0.01,"
         "eq=contrast=1.02:saturation=1.07:gamma=1.04")

class Reader:
    def __init__(self, s):
        n_src = (s["off"] - s["on"]) * s["speed"] + 0.2
        crop = s.get("crop")
        if s.get("special") == "letterbox":
            x, y, w, h = s["lb"]
            vf = (f"crop={w}:{h}:{x}:{y},split[a][b];"
                  f"[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.04:saturation=1.1[bg];"
                  f"[b]scale=1000:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-60")
        else:
            c = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
            vf = f"{c}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
        sp = s["speed"]
        tail = f",setpts=(PTS-STARTPTS)/{sp:.4f}," + ("framerate=fps=30:interp_start=0:interp_end=255:scene=100" if sp < 0.95 else "fps=30")
        vf = f"[0:v]{vf}{tail},{GRADE},format=rgb24"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s['a']:.3f}", "-t", f"{n_src:.3f}", "-i", SRC,
                                   "-filter_complex", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        self.last = None
    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        return self.last
    def close(self):
        try: self.p.kill()
        except Exception: pass

# ------------------------------------------------------------------ drawing helpers
def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def heart(size, color, alpha=255):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for k in range(200):
        th = 2 * math.pi * k / 200
        x = 16 * math.sin(th) ** 3
        y = 13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th)
        pts.append((n / 2 + x * n / 36, n / 2 - y * n / 36 + n * 0.04))
    ImageDraw.Draw(im).polygon(pts, fill=color + (alpha,))
    return im.resize((size, size), Image.LANCZOS)

def glow_text(text, font, fill=(255, 255, 255), glow=(90, 40, 50), glow_a=150, blur=10, pad=40, stroke=0):
    w = int(font.getlength(text)) + 2 * pad
    asc, desc = font.getmetrics()
    h = asc + desc + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad, pad + 3), text, font=font, fill=glow + (glow_a,), stroke_width=stroke + 3, stroke_fill=glow + (glow_a,))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(im).text((pad, pad), text, font=font, fill=fill + (255,), stroke_width=stroke, stroke_fill=fill + (255,))
    return im

def caption_sprite(text, style):
    if style == "pill":
        f = F("script", 92)
        tw = int(f.getlength(text))
        pw, ph = max(640, tw + 150), 210
        im = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([30, 38, 30 + pw, 38 + ph], ph // 2, fill=(80, 30, 40, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        ImageDraw.Draw(im).rounded_rectangle([30, 30, 30 + pw, 30 + ph], ph // 2, fill=CREAM + (250,))
        d = ImageDraw.Draw(im)
        d.text((30 + pw / 2 - 22, 30 + ph / 2 + 4), text, font=f, fill=DEEP, anchor="mm")
        hz = heart(46, ROSE)
        im.alpha_composite(hz, (int(30 + pw / 2 + tw / 2 - 4), int(30 + ph / 2 - 26)))
        return im
    f = F("script", 112)
    im = glow_text(text, f, glow_a=170, blur=12)
    hz = heart(52, (255, 170, 185))
    out = Image.new("RGBA", (im.width + 60, im.height), (0, 0, 0, 0))
    out.alpha_composite(im)
    out.alpha_composite(hz, (im.width - 46, im.height // 2 - 30))
    return out

def title_sprite():
    w, h = 900, 560
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    big = glow_text("Day 1", F("round", 210), glow_a=150, blur=16)
    im.alpha_composite(big, ((w - big.width) // 2, 10))
    sub = glow_text("of 365", F("round", 78), fill=(255, 226, 232), glow_a=150, blur=10)
    im.alpha_composite(sub, ((w - sub.width) // 2, 228))
    scr = glow_text("little memories", F("script", 104), glow_a=160, blur=12)
    im.alpha_composite(scr, ((w - scr.width) // 2, 318))
    im.alpha_composite(heart(54, ROSE), (w // 2 - 27, 488))
    return im

def end_sprite():
    w, h = 940, 760
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    a = glow_text("Day 1", F("round", 200), glow_a=140, blur=16)
    im.alpha_composite(a, ((w - a.width) // 2, 0))
    b = glow_text("of 365", F("round", 76), fill=(255, 226, 232), glow_a=140, blur=10)
    im.alpha_composite(b, ((w - b.width) // 2, 212))
    c = glow_text("see you tomorrow", F("script", 112), glow_a=160, blur=12)
    im.alpha_composite(c, ((w - c.width) // 2, 300))
    im.alpha_composite(heart(58, ROSE), (w // 2 - 29, 470))
    # subscribe pill
    f = F("sans", 46)
    txt = "subscribe for more little moments"
    pw = int(f.getlength(txt)) + 90
    pill = Image.new("RGBA", (pw, 96), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, pw - 1, 95], 48, fill=CREAM + (240,))
    ImageDraw.Draw(pill).text((pw // 2, 48), txt, font=f, fill=DEEP, anchor="mm")
    im.alpha_composite(pill, ((w - pw) // 2, 590))
    return im

def blit(frame, spr, x, y, alpha=1.0, scale=1.0):
    if alpha <= 0.003: return
    if abs(scale - 1) > 1e-3:
        nw, nh = max(1, int(spr.width * scale)), max(1, int(spr.height * scale))
        x += (spr.width - nw) / 2; y += (spr.height - nh) / 2
        spr = spr.resize((nw, nh), Image.BILINEAR)
    a = np.asarray(spr)
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + a.shape[1]), min(H, y + a.shape[0])
    if x1 <= x0 or y1 <= y0: return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255 * alpha
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (reg * (1 - al) + s[..., :3] * al).astype(np.uint8)

# ------------------------------------------------------------------ look
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.47) / (H * 0.62)) ** 2)
VIGNETTE = (1 - 0.30 * np.clip(r - 0.55, 0, 1) ** 1.6)[..., None].astype(np.float32)
del yy, xx, r

def look(frame):
    f = frame.astype(np.float32)
    small = cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (0, 0), 9)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    f = 255 - (255 - f) * (255 - g * 0.20) / 255  # soft screen glow
    f *= VIGNETTE
    return np.clip(f, 0, 255).astype(np.uint8)

def kenburns(frame, z, anchor=(540, 820)):
    if abs(z - 1) < 1e-3: return frame
    ax, ay = anchor
    M = np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# floating bokeh + hearts
rng = np.random.default_rng(7)
PARTS = []
for i in range(18):
    kind = "heart" if i % 3 == 0 else "dot"
    size = int(rng.uniform(18, 40) if kind == "heart" else rng.uniform(10, 30))
    if kind == "heart":
        spr = heart(size, (255, 190, 205))
    else:
        d = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
        ImageDraw.Draw(d).ellipse([size, size, size * 2, size * 2], fill=(255, 240, 215, 255))
        spr = d.filter(ImageFilter.GaussianBlur(size / 3))
    PARTS.append(dict(spr=spr, x=rng.uniform(40, W - 80), y0=rng.uniform(0, H + 300), v=rng.uniform(35, 80),
                      sway=rng.uniform(15, 45), ph=rng.uniform(0, 6.28), a=rng.uniform(0.22, 0.5)))

def particles(frame, t):
    for p in PARTS:
        y = (p["y0"] - p["v"] * t) % (H + 300) - 150
        x = p["x"] + p["sway"] * math.sin(t * 0.8 + p["ph"])
        tw = 0.65 + 0.35 * math.sin(t * 2.1 + p["ph"] * 3)
        blit(frame, p["spr"], x, y, p["a"] * tw)

# ------------------------------------------------------------------ music (original composition)
SR = 48000
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

def env_adsr(n, a, d_rate, rel_start, rel):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t * d_rate)
    rs = int(rel_start * SR)
    if rs < n:
        e[rs:] *= np.exp(-(t[rs:] - t[rs]) / rel)
    return e

def piano(f, dur, vel):
    ring = dur + 1.6
    n = int(ring * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, 9):
        fk = k * f * math.sqrt(1 + 0.0004 * k * k)
        if fk > 12000: break
        out += (1 / k ** 1.4) * np.sin(2 * np.pi * fk * t) * np.exp(-t * (1.1 + 0.7 * k))
    return out * vel * np.minimum(1, t / 0.006) * np.where(t < dur + 0.25, 1, np.exp(-(t - dur - 0.25) / 0.45))

def musicbox(f, vel):
    n = int(2.8 * SR); t = np.arange(n) / SR
    out = (np.sin(2 * np.pi * f * t) * np.exp(-t * 1.6)
           + 0.32 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 3.2)
           + 0.12 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 7)
           + 0.05 * np.sin(2 * np.pi * f * 8.9 * t) * np.exp(-t * 12))
    return out * vel * np.minimum(1, t / 0.002)

def pad(freqs, dur, vel, det):
    n = int((dur + 1.5) * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for c in (-det, 0, det):
            fc = f * 2 ** (c / 1200)
            out += np.sin(2 * np.pi * fc * t + rng.uniform(0, 6.28)) + 0.18 * np.sin(4 * np.pi * fc * t)
    e = np.minimum(1, t / 0.9) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.6))
    return out * e * vel / (3 * len(freqs))

def bass(f, dur, vel):
    n = int((dur + 0.8) * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.15 * np.sin(4 * np.pi * f * t)
    return s * vel * np.minimum(1, t / 0.03) * np.exp(-t * 0.5) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.25))

CHORDS = {"F": [53, 57, 60], "Dm": [50, 53, 57], "Bb": [46, 50, 53], "C": [48, 52, 55]}
PROG = ["F", "F", "Dm", "Bb", "C", "F", "Dm", "Bb", "C", "F", "Dm", "Bb", "C", "Bb", "C", "F"]
PHRASE_A = [  # (midi, beat-in-bar, length) per bar
    [(72, 0, 1), (77, 1, 1), (81, 2, 1.5), (79, 3.5, .5)],
    [(77, 0, 1), (74, 1, 1), (77, 2, 2)],
    [(74, 0, 1), (77, 1, 1), (82, 2, 1.5), (81, 3.5, .5)],
    [(79, 0, 3), (76, 3, 1)],
    [(72, 0, 1), (77, 1, 1), (81, 2, 1.5), (84, 3.5, .5)],
    [(81, 0, 1.5), (79, 1.5, .5), (77, 2, 2)],
    [(74, 0, 1), (77, 1, 1), (79, 2, 1), (81, 3, 1)],
    [(79, 0, 2), (76, 2, 1), (72, 3, 1)],
]
ENDING = [
    [(86, 0, 1), (84, 1, 1), (82, 2, 1), (81, 3, 1)],
    [(79, 0, 2), (76, 2, 1), (79, 3, 1)],
    [(77, 0, 4), (81, 0.08, 4), (84, 0.16, 4)],
]

def compose(total_s):
    n = int((total_s + 3) * SR)
    L = np.zeros(n); R = np.zeros(n)
    hr = np.random.default_rng(11)
    def add(sig, t0, pan, gain):
        i = int(max(0, t0) * SR)
        sig = sig[: n - i] * gain
        L[i:i + len(sig)] += sig * math.cos((pan + 1) * math.pi / 4)
        R[i:i + len(sig)] += sig * math.sin((pan + 1) * math.pi / 4)
    nbars = len(PROG)
    for bar, ch in enumerate(PROG):
        t0 = bar * 4 * B
        notes = CHORDS[ch]
        last = bar == nbars - 1
        dur = 4 * B + (TAIL if last else 0)
        # pad (enters bar 1)
        if bar >= 1:
            add(pad([midi(x + 12) for x in notes], dur, 0.9, 6), t0, 0.0, 0.10)
        # bass
        if bar >= 1:
            add(bass(midi(notes[0] - 12), dur, 1.0), t0, 0.0, 0.20)
        # broken-chord piano in eighths
        pattern = [notes[0], notes[1] + 12, notes[2] + 12, notes[1] + 12, notes[0] + 12, notes[2] + 12, notes[1] + 12, notes[2] + 12] \
            if not last else [notes[0], notes[1] + 12, notes[2] + 12, notes[0] + 24]
        step = B / 2 if not last else B / 3
        for k, m in enumerate(pattern):
            v = 0.55 if k % 2 == 0 else 0.4
            add(piano(midi(m), (2.5 if last else 0.6), v * hr.uniform(0.85, 1.05)),
                t0 + k * step + hr.uniform(-0.006, 0.006), -0.35, 0.16)
        # melody (music box) — bars 1..12 phrase A + reprise, 13..15 ending
        mel = None
        if 1 <= bar <= 8: mel = PHRASE_A[bar - 1]
        elif 9 <= bar <= 12: mel = PHRASE_A[bar - 9]
        elif bar >= 13: mel = ENDING[bar - 13]
        if mel:
            for m, bt, ln in mel:
                tt = t0 + bt * B + hr.uniform(-0.008, 0.008)
                add(musicbox(midi(m), hr.uniform(0.85, 1.0)), tt, 0.3, 0.20)
                if bar >= 9:  # reprise: soft octave sparkle
                    add(musicbox(midi(m + 12), 0.5), tt + 0.012, 0.55, 0.10)
                if ln >= 1.5:
                    add(piano(midi(m), ln * B, 0.35), tt, 0.25, 0.10)
        if bar == 0:  # intro chime glissando
            for k, m in enumerate([77, 81, 84, 89, 93]):
                add(musicbox(midi(m), 0.6), t0 + 0.05 + k * 0.09, 0.4, 0.12)
    # reverb: stereo exponential-decay noise IR
    ir_n = int(2.6 * SR); ti = np.arange(ir_n) / SR
    def ir(seed):
        z = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-ti / 0.55)
        z = np.convolve(z, np.ones(6) / 6, mode="same")
        z[: int(0.012 * SR)] = 0
        return z / np.sqrt((z ** 2).sum())
    def conv(x, h):
        m = 1 << int(math.ceil(math.log2(len(x) + len(h))))
        return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[: len(x)]
    Lw, Rw = conv(L, ir(1)), conv(R, ir(2))
    L2, R2 = L * 0.78 + Lw * 0.42, R * 0.78 + Rw * 0.42
    st = np.stack([L2, R2], 1)[: int(total_s * SR)]
    fade = int(1.8 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    st[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
    st /= np.abs(st).max() / 0.9
    raw = os.path.join(TMP, "music_raw.wav")
    with wave.open(raw, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((st * 32767).astype(np.int16).tobytes())
    out = os.path.join(TMP, "music.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), out], check=True)
    return out

# ------------------------------------------------------------------ render
def main():
    assert MUSIC_BEATS == len(PROG) * 4, (MUSIC_BEATS, len(PROG) * 4)
    music = compose(OUT_DUR)
    cap_sprites = [caption_sprite(c[2], c[3]) for c in CAPTIONS]
    title = title_sprite()
    endc = end_sprite()

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", music,
                            "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "16",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "256k",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    readers = {}
    for fi in range(NFRAMES):
        t = fi / FPS
        layers = []
        for i, s in enumerate(SHOTS):
            if s["on"] - 1e-6 <= t < s["off"] or (i == len(SHOTS) - 1 and t >= s["on"]):
                if i not in readers: readers[i] = Reader(s)
                fr = readers[i].next()
                if fr is None: continue
                u = (t - s["on"]) / max(1e-3, s["off"] - s["on"])
                z = s["kb"][0] + (s["kb"][1] - s["kb"][0]) * ease(u) if s["kb"][0] != s["kb"][1] else s["kb"][0]
                fr = kenburns(fr, z)
                w = 1.0
                if s["xin"] and t < s["on"] + s["xin"]: w = ease((t - s["on"]) / s["xin"])
                layers.append((fr, w))
        for i in [k for k in readers if SHOTS[k]["off"] < t - 0.05 and k != len(SHOTS) - 1]:
            readers.pop(i).close()
        if len(layers) == 1:
            frame = layers[0][0]
        else:
            (a, _), (b, wb) = layers[0], layers[-1]
            frame = (a.astype(np.float32) * (1 - wb) + b.astype(np.float32) * wb).astype(np.uint8)
        # end card background: soft blur + warm dim
        if t >= ENDCARD:
            k = ease((t - ENDCARD) / 0.8)
            bl = cv2.GaussianBlur(cv2.resize(frame, (W // 4, H // 4)), (0, 0), 6)
            bl = cv2.resize(bl, (W, H)).astype(np.float32) * 0.82 + np.array([20, 8, 4], np.float32)
            frame = np.clip(frame.astype(np.float32) * (1 - k) + bl * k, 0, 255).astype(np.uint8)
        frame = look(frame)
        particles(frame, t)

        # title
        a0, a1 = TITLE
        if t < a1:
            al = ease((t - 0.15) / 0.7) * (1 - ease((t - (a1 - 0.45)) / 0.45))
            blit(frame, title, (W - title.width) / 2 - 30, 1080 + 20 * (1 - ease((t - 0.15) / 0.7)), al)
        # captions
        for (c0, c1, txt, style), spr in zip(CAPTIONS, cap_sprites):
            if c0 <= t < c1:
                if style == "pill":
                    al = min(1, (t - c0) / 0.12) * (1 - ease((t - (c1 - 0.12)) / 0.12))
                    # sits over the template text at the top of these clips (source y≈200-305)
                    blit(frame, spr, (W - spr.width) / 2 + 10, 300, al)
                else:
                    al = ease((t - c0) / 0.45) * (1 - ease((t - (c1 - 0.35)) / 0.35))
                    blit(frame, spr, (W - spr.width) / 2 - 30, 1330 + 18 * (1 - ease((t - c0) / 0.45)), al)
        # end card
        if t >= ENDCARD + 0.3:
            al = ease((t - ENDCARD - 0.3) / 0.8)
            blit(frame, endc, (W - endc.width) / 2 - 20, 640 + 24 * (1 - al), al)

        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    for r in readers.values(): r.close()
    enc.stdin.close(); enc.wait()
    print("done", OUT, f"{OUT_DUR:.2f}s")

if __name__ == "__main__":
    main()
