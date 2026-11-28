"""Happy 1st Birthday — from Bhua. Punjabi/bhangra-style birthday montage (1080x1920, YouTube Shorts).

Usage: python3 render_birthday.py <source.mp4> <out.mp4> [--preview]

Music is an ORIGINAL arrangement synthesised below: a music-box "Happy Birthday" intro (public-domain tune),
then a dhol / chimta / tumbi / flute bhangra version. No commercial recordings -> no Content ID claims.
Shots, crops and clean-up (song labels, template text, black bars) follow render.py.
"""
import math, os, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
PREVIEW = "--preview" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_bday")
os.makedirs(TMP, exist_ok=True)

BPM = 100
B = 60 / BPM
INTRO_BEATS = 13          # pickup + 4 bars of 3/4 (music-box Happy Birthday)
GROOVE_BARS = 16          # bhangra section, 4/4
TAIL = 3.2

FONT_DIR = os.path.join(HERE, "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, {"script": "Dancing-plain.ttf", "round": "Fredoka-plain.ttf",
                                                      "sans": "Nunito-plain.ttf"}[name]), size)
CREAM = (255, 246, 236)
ROSE = (226, 84, 120)
DEEP = (120, 40, 64)
GOLD = (255, 200, 70)

CTM = (65, 0, 590, 1049)
LAV = (0, 50, 648, 1230)
SHOTS = [
    dict(a=0.05, b=2.80, beats=7, kb=(1.00, 1.08), xf=0.0),
    dict(a=2.86, b=4.55, beats=6, kb=(1.08, 1.01), xf=0.6),
    # ---- drop (beat 13)
    dict(a=4.62, b=6.40, beats=3, kb=(1.00, 1.05), xf=0.0, flash=True),
    dict(a=6.45, b=8.80, beats=4, kb=(1.05, 1.00)),
    dict(a=8.87, b=10.52, beats=3, kb=(1.00, 1.05)),
    dict(a=10.57, b=11.90, beats=2, kb=(1.05, 1.01)),
    dict(a=11.95, b=13.30, beats=2, special="letterbox", lb=(0, 438, 720, 404), kb=(1.00, 1.04)),
    dict(a=13.36, b=16.50, beats=5, kb=(1.00, 1.06)),
    dict(a=16.57, b=19.68, beats=5, kb=(1.06, 1.00)),
    dict(a=19.74, b=22.27, beats=4, kb=(1.00, 1.05)),
    dict(a=22.32, b=23.90, beats=2, kb=(1.05, 1.00)),
    dict(a=23.94, b=24.48, beats=2, crop=CTM, kb=(1.0, 1.0)),
    dict(a=24.52, b=25.64, beats=2, crop=CTM, kb=(1.0, 1.0), xf=0.1),
    dict(a=25.69, b=26.31, beats=1, crop=(0, 0, 590, 1049), kb=(1.0, 1.0), xf=0.1),
    dict(a=26.36, b=27.77, beats=2, crop=(0, 0, 590, 1049), kb=(1.0, 1.0), xf=0.1),
    dict(a=27.81, b=28.44, beats=1, crop=CTM, kb=(1.0, 1.0), xf=0.1),
    dict(a=28.48, b=29.11, beats=2, crop=CTM, kb=(1.0, 1.0), xf=0.1),
    dict(a=29.30, b=33.40, beats=6, kb=(1.00, 1.06)),
    dict(a=37.70, b=39.90, beats=3, kb=(1.05, 1.00)),
    dict(a=41.00, b=45.00, beats=6, crop=LAV, kb=(1.00, 1.06)),
    dict(a=47.00, b=50.40, beats=5, kb=(1.05, 1.00)),
    dict(a=52.00, b=55.80, beats=4, kb=(1.00, 1.10), last=True),
]
XF = 0.2
t = 0.0
for s in SHOTS:
    s["start"] = t; t += s["beats"] * B; s["end"] = t
TOTAL_BEATS = int(round(t / B))
assert TOTAL_BEATS == INTRO_BEATS + GROOVE_BARS * 4, TOTAL_BEATS
DROP = INTRO_BEATS * B
SHOTS[-1]["end"] += TAIL
OUT_DUR = SHOTS[-1]["end"]
NFRAMES = int(round(OUT_DUR * FPS))
for i, s in enumerate(SHOTS):
    xin = s.get("xf", XF) if i > 0 else 0.0
    nxt = SHOTS[i + 1] if i + 1 < len(SHOTS) else None
    xout = nxt.get("xf", XF) if nxt else 0.0
    s["on"], s["off"], s["xin"] = s["start"] - xin / 2, s["end"] + xout / 2, xin
    s["speed"] = float(np.clip((s["b"] - s["a"]) / (s["off"] - s["on"]), 0.45, 1.0))

def st(i): return SHOTS[i]["start"]
CAPTIONS = [
    (st(1) + 0.3, st(2) - 0.15, "so tiny, so new", "low"),
    (st(4) + 0.1, st(5) - 0.08, "tiny fingers", "low"),
    (st(5) + 0.1, st(6) - 0.08, "sweet dreams", "low"),
    (st(6) + 0.1, st(7) - 0.08, "say cheese!", "low"),
    (st(7) + 0.1, st(8) - 0.08, "all the kisses", "low"),
    (st(8) + 0.1, st(9) - 0.08, "look at me!", "low"),
    (st(9) + 0.1, st(11) - 0.08, "growing every day", "low"),
    (st(11) - 0.16, st(12) - 0.08, "hold my hand", "pill"),
    (st(12) - 0.08, st(17) + 0.14, "playtime!", "pill"),
    (st(17) + 0.1, st(18) - 0.08, "clap clap!", "low"),
    (st(18) + 0.1, st(21) - 0.08, "Bhua loves you", "low"),
]
INTRO_TITLE = (0.0, st(1) + 0.6)
BIG_HB = (DROP, st(4) - 0.05)
ENDCARD = st(len(SHOTS) - 1) + 0.3

# ================================================================== video helpers (same approach as render.py)
GRADE = ("colorbalance=rs=0.04:gs=0.012:bs=-0.035:rm=0.03:bm=-0.03,"
         "eq=contrast=1.04:saturation=1.12:gamma=1.03")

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
        tail = f",setpts=(PTS-STARTPTS)/{sp:.4f}," + ("framerate=fps=30:scene=100" if sp < 0.95 else "fps=30")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s['a']:.3f}", "-t", f"{n_src:.3f}", "-i", SRC,
                                   "-filter_complex", f"[0:v]{vf}{tail},{GRADE},format=rgb24", "-an",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None
    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3: self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        return self.last
    def close(self):
        try: self.p.kill()
        except Exception: pass

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease_out_back(x):
    x = min(1.0, max(0.0, x)); c = 1.5; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def heart(size, color):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for k in range(160):
        th = 2 * math.pi * k / 160
        x = 16 * math.sin(th) ** 3
        y = 13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th)
        pts.append((n / 2 + x * n / 36, n / 2 - y * n / 36 + n * 0.04))
    ImageDraw.Draw(im).polygon(pts, fill=color + (255,))
    return im.resize((size, size), Image.LANCZOS)

def balloon(w, color):
    s = 3; h = int(w * 1.9)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bw, bh = w * s, int(w * 1.2 * s)
    d.ellipse([0, 0, bw - 1, bh], fill=color + (235,))
    d.ellipse([bw * 0.22, bh * 0.12, bw * 0.42, bh * 0.36], fill=(255, 255, 255, 110))
    d.polygon([(bw / 2 - 5 * s, bh - 2), (bw / 2 + 5 * s, bh - 2), (bw / 2, bh + 7 * s)], fill=color + (235,))
    pts = [(bw / 2 + 6 * s * math.sin(k / 3), bh + 7 * s + k * s * 2.2) for k in range(int((h * s - bh) / (2.2 * s)) - 4)]
    d.line(pts, fill=(255, 255, 255, 160), width=s)
    return im.resize((w, h), Image.LANCZOS)

def glow_text(text, font, fill=(255, 255, 255), glow=(110, 30, 55), glow_a=170, blur=12, pad=40, stroke=0, stroke_fill=None):
    w = int(font.getlength(text)) + 2 * pad
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (w, asc + desc + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad, pad + 4), text, font=font, fill=glow + (glow_a,), stroke_width=stroke + 4, stroke_fill=glow + (glow_a,))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(im).text((pad, pad), text, font=font, fill=fill + (255,), stroke_width=stroke,
                            stroke_fill=(stroke_fill or fill) + (255,))
    return im

def stack(parts, w, gap=0):
    h = sum(p.height for p, _ in parts) + gap * (len(parts) - 1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for p, dy in parts:
        im.alpha_composite(p, ((w - p.width) // 2, y + dy)); y += p.height + gap
    return im

def caption_sprite(text, style):
    if style == "pill":
        f = F("script", 92); tw = int(f.getlength(text))
        pw, ph = max(740, tw + 170), 220
        im = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([30, 38, 30 + pw, 38 + ph], ph // 2, fill=(80, 30, 40, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        ImageDraw.Draw(im).rounded_rectangle([30, 30, 30 + pw, 30 + ph], ph // 2, fill=CREAM + (250,))
        ImageDraw.Draw(im).text((30 + pw / 2 - 22, 30 + ph / 2 + 4), text, font=f, fill=DEEP, anchor="mm")
        im.alpha_composite(heart(46, ROSE), (int(30 + pw / 2 + tw / 2 - 4), int(30 + ph / 2 - 26)))
        return im
    im = glow_text(text, F("script", 112))
    out = Image.new("RGBA", (im.width + 60, im.height), (0, 0, 0, 0))
    out.alpha_composite(im); out.alpha_composite(heart(52, (255, 160, 180)), (im.width - 46, im.height // 2 - 30))
    return out

def intro_title():
    return stack([(glow_text("365 days", F("round", 150)), 0),
                  (glow_text("of you", F("script", 120)), -70),
                  (glow_text("a year of little memories", F("sans", 46), fill=(255, 232, 238)), -70)], 940)

def big_hb():
    a = glow_text("Happy", F("script", 150), fill=(255, 255, 255), glow=(150, 30, 70))
    b = glow_text("1st Birthday!", F("round", 150), fill=GOLD, glow=(120, 40, 20), stroke=3, stroke_fill=(255, 255, 255))
    return stack([(a, 0), (b, -80)], 1060)

def end_card():
    a = glow_text("Happy", F("script", 160), glow=(150, 30, 70))
    b = glow_text("1st Birthday!", F("round", 150), fill=GOLD, glow=(120, 40, 20), stroke=3, stroke_fill=(255, 255, 255))
    c = glow_text("love you always", F("script", 96), fill=(255, 236, 242))
    d = glow_text("— Bhua", F("round", 84), fill=(255, 255, 255))
    im = stack([(a, 0), (b, -80), (c, -70), (d, -70)], 1060)
    out = Image.new("RGBA", (im.width, im.height + 80), (0, 0, 0, 0))
    out.alpha_composite(im)
    out.alpha_composite(heart(70, ROSE), (im.width // 2 - 35, im.height - 40))
    return out

def blit(frame, spr, x, y, alpha=1.0, scale=1.0):
    if alpha <= 0.003: return
    if abs(scale - 1) > 1e-3:
        nw, nh = max(1, int(spr.width * scale)), max(1, int(spr.height * scale))
        x += (spr.width - nw) / 2; y += (spr.height - nh) / 2
        spr = spr.resize((nw, nh), Image.BILINEAR)
    a = np.asarray(spr); x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + a.shape[1]), min(H, y + a.shape[0])
    if x1 <= x0 or y1 <= y0: return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255 * alpha
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (reg * (1 - al) + s[..., :3] * al).astype(np.uint8)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.47) / (H * 0.62)) ** 2)
VIGNETTE = (1 - 0.28 * np.clip(_r - 0.55, 0, 1) ** 1.6)[..., None].astype(np.float32)
del yy, xx, _r

def look(frame):
    f = frame.astype(np.float32)
    g = cv2.GaussianBlur(cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9)
    g = cv2.resize(g, (W, H)).astype(np.float32)
    f = 255 - (255 - f) * (255 - g * 0.16) / 255
    return np.clip(f * VIGNETTE, 0, 255).astype(np.uint8)

def zoom(frame, z, anchor=(540, 820)):
    if abs(z - 1) < 1e-3: return frame
    ax, ay = anchor
    return cv2.warpAffine(frame, np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]]), (W, H),
                          flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

rng = np.random.default_rng(5)
BALLOON_COLS = [(255, 120, 150), (255, 196, 70), (120, 190, 255), (160, 220, 150), (200, 150, 255), (255, 150, 90)]
BALLOONS = [dict(spr=balloon(int(rng.uniform(46, 78)), BALLOON_COLS[i % 6]), x=rng.uniform(20, W - 100),
                 y0=rng.uniform(0, H + 400), v=rng.uniform(60, 120), sway=rng.uniform(10, 35), ph=rng.uniform(0, 6.3))
            for i in range(10)]
SPARK = []
for i in range(14):
    sz = int(rng.uniform(10, 26))
    d = Image.new("RGBA", (sz * 3, sz * 3), (0, 0, 0, 0))
    ImageDraw.Draw(d).ellipse([sz, sz, sz * 2, sz * 2], fill=(255, 238, 205, 255))
    SPARK.append(dict(spr=d.filter(ImageFilter.GaussianBlur(sz / 3)), x=rng.uniform(30, W - 60), y0=rng.uniform(0, H),
                      v=rng.uniform(30, 70), ph=rng.uniform(0, 6.3), a=rng.uniform(0.2, 0.45)))

def floaters(frame, t, balloon_amt):
    for p in SPARK:
        y = (p["y0"] - p["v"] * t) % (H + 200) - 100
        blit(frame, p["spr"], p["x"] + 20 * math.sin(t + p["ph"]), y, p["a"] * (0.65 + 0.35 * math.sin(t * 2 + p["ph"])))
    if balloon_amt <= 0: return
    for p in BALLOONS:
        y = (p["y0"] - p["v"] * t) % (H + 500) - 250
        blit(frame, p["spr"], p["x"] + p["sway"] * math.sin(t * 0.9 + p["ph"]), y, 0.85 * balloon_amt)

CONF_COLS = [(255, 90, 130), (255, 205, 60), (90, 180, 255), (120, 210, 140), (190, 130, 255), (255, 255, 255)]
def make_confetti(t0, n, seed):
    r = np.random.default_rng(seed)
    return dict(t0=t0, x=r.uniform(0, W, n), y=r.uniform(-500, -20, n), vx=r.uniform(-120, 120, n), vy=r.uniform(150, 420, n),
                rot=r.uniform(0, 6.3, n), vr=r.uniform(-8, 8, n), w=r.uniform(10, 20, n), h=r.uniform(18, 32, n),
                c=r.integers(0, len(CONF_COLS), n), sw=r.uniform(1, 3, n))
CONFETTI = [make_confetti(DROP - 0.05, 150, 1), make_confetti(ENDCARD, 170, 2)]

def draw_confetti(frame, t):
    for C in CONFETTI:
        dt = t - C["t0"]
        if dt < 0 or dt > 7: continue
        x = C["x"] + C["vx"] * dt + 40 * np.sin(dt * C["sw"] * 2)
        y = C["y"] + C["vy"] * dt + 60 * dt * dt
        ang = C["rot"] + C["vr"] * dt
        flip = np.abs(np.cos(dt * C["sw"] * 3))
        for i in range(len(x)):
            if not (-40 < y[i] < H + 40): continue
            ca, sa = math.cos(ang[i]), math.sin(ang[i])
            hw, hh = C["w"][i] / 2, C["h"][i] / 2 * (0.25 + 0.75 * flip[i])
            pts = np.array([[x[i] + ca * dx - sa * dy, y[i] + sa * dx + ca * dy] for dx, dy in
                            ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))], np.int32)
            cv2.fillConvexPoly(frame, pts, CONF_COLS[C["c"][i]], lineType=cv2.LINE_AA)

# ================================================================== music
SR = 48000
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
NOTE = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "Gb": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
def nm(s):  # "F5" -> midi
    return 12 * (int(s[-1]) + 1) + NOTE[s[:-1]]

def musicbox(f, vel):
    n = int(2.6 * SR); t = np.arange(n) / SR
    o = (np.sin(2 * np.pi * f * t) * np.exp(-t * 1.7) + 0.32 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3.4)
         + 0.12 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 7))
    return o * vel * np.minimum(1, t / 0.002)

def piano(f, dur, vel):
    n = int((dur + 1.4) * SR); t = np.arange(n) / SR; o = np.zeros(n)
    for k in range(1, 8):
        o += (1 / k ** 1.4) * np.sin(2 * np.pi * k * f * math.sqrt(1 + 0.0004 * k * k) * t) * np.exp(-t * (1.0 + 0.7 * k))
    return o * vel * np.minimum(1, t / 0.006) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.4))

def tumbi(f, vel, dur=0.5):
    """Karplus-Strong pluck, bright and twangy."""
    n = int((dur + 0.3) * SR); p = max(2, int(SR / f))
    r = np.random.default_rng(int(f * 10))
    buf = r.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        v = buf[i % p]; out[i] = v
        buf[i % p] = 0.996 * (0.62 * v + 0.38 * buf[(i + 1) % p])
    t = np.arange(n) / SR
    out = out + 0.35 * np.sign(out) * np.abs(out) ** 0.5 * np.exp(-t * 6)  # buzz
    return out * vel * np.exp(-t * 3.2)

def flute(f, dur, vel):
    n = int((dur + 0.25) * SR); t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t / 0.25)
    glide = 1 - 0.03 * np.exp(-t / 0.03)  # scoop into the note
    ph = 2 * np.pi * np.cumsum(f * vib * glide) / SR
    breath = np.convolve(np.random.default_rng(int(f)).standard_normal(n), np.ones(20) / 20, "same") * 0.06
    s = np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph) + breath
    e = np.minimum(1, t / 0.035) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.07))
    return s * e * vel

def harmonium(freqs, dur, vel):
    n = int((dur + 0.3) * SR); t = np.arange(n) / SR; o = np.zeros(n)
    for f in freqs:
        for k in range(1, 9):
            o += (0.7 ** k) * np.sin(2 * np.pi * k * f * 1.002 * t) + (0.7 ** k) * np.sin(2 * np.pi * k * f * 0.998 * t)
    e = np.minimum(1, t / 0.08) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.12)) * (1 + 0.08 * np.sin(2 * np.pi * 5 * t))
    return o * e * vel / (len(freqs) * 3)

def bass(f, dur, vel):
    n = int((dur + 0.2) * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)
    return s * vel * np.minimum(1, t / 0.01) * np.exp(-t * 2.2) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.06))

def dagga(vel, ge=False):
    n = int(0.6 * SR); t = np.arange(n) / SR
    f = 62 + 85 * np.exp(-t / 0.035) + (25 * np.exp(-t / 0.18) if ge else 0)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (5 if not ge else 3.5))
    thump = np.random.default_rng(3).standard_normal(n) * np.exp(-t * 60) * 0.25
    return (body + np.convolve(thump, np.ones(30) / 30, "same")) * vel

def tilli(vel):
    n = int(0.18 * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(int(vel * 1000)).standard_normal(n)
    hp = noise - np.convolve(noise, np.ones(8) / 8, "same")
    tone = np.sin(2 * np.pi * 540 * t) * np.exp(-t * 40) + 0.5 * np.sin(2 * np.pi * 1150 * t) * np.exp(-t * 55)
    hp = np.convolve(hp, np.ones(3) / 3, "same")
    return (hp * np.exp(-t * 70) * 0.55 + tone) * vel

def clap(vel):
    n = int(0.25 * SR); t = np.arange(n) / SR
    z = np.random.default_rng(9).standard_normal(n)
    bp = np.convolve(z, np.ones(4) / 4, "same") - np.convolve(z, np.ones(24) / 24, "same")
    env = sum(np.exp(-np.maximum(0, t - d) * 90) * (t >= d) for d in (0, 0.009, 0.018)) + np.exp(-t * 18) * 0.6
    return bp * env * vel

def chimta(vel):
    n = int(0.22 * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) for f in (3150, 4420, 5870, 7330, 8910))
    return s * np.exp(-t * 28) * vel / 5

def compose():
    total = OUT_DUR
    n = int((total + 3) * SR)
    L = np.zeros(n); R = np.zeros(n)
    hr = np.random.default_rng(4)
    def add(sig, t0, pan, gain):
        i = int(max(0, t0) * SR); sig = sig[: n - i] * gain
        L[i:i + len(sig)] += sig * math.cos((pan + 1) * math.pi / 4)
        R[i:i + len(sig)] += sig * math.sin((pan + 1) * math.pi / 4)

    # ---- intro: music-box Happy Birthday (3/4), pickup on beat 0
    hb = [("C5", 0, .75), ("C5", .75, .25), ("D5", 1, 1), ("C5", 2, 1), ("F5", 3, 1), ("E5", 4, 2),
          ("C5", 6, .75), ("C5", 6.75, .25), ("D5", 7, 1), ("C5", 8, 1), ("G5", 9, 1), ("F5", 10, 3)]
    for note, b, ln in hb:
        add(musicbox(midi(nm(note) + 12), hr.uniform(.85, 1)), b * B, 0.25, 0.22)
        add(piano(midi(nm(note)), ln * B, 0.3), b * B, 0.2, 0.08)
    for b, ch in [(1, ["F3", "A3", "C4"]), (4, ["C3", "E3", "Bb3"]), (7, ["C3", "E3", "Bb3"]), (10, ["F3", "A3", "C4"])]:
        for k, x in enumerate(ch):
            add(piano(midi(nm(x)), 2.4 * B, 0.35), (b + k * 0.33) * B, -0.3, 0.12)
    # dhol roll + riser into the drop (beats 10..13)
    for k in range(18):
        tt = (10 + k / 6) * B
        add(tilli(0.25 + 0.75 * k / 17), tt, (-0.3 if k % 2 else 0.3), 0.30)
    add(dagga(1.0), (12.5) * B, 0, 0.5)
    z = np.random.default_rng(1).standard_normal(int(3 * B * SR))
    tz = np.arange(len(z)) / SR
    add(np.convolve(z, np.ones(6) / 6, "same") * (tz / tz[-1]) ** 2.5, 10 * B, 0, 0.10)

    # ---- bhangra groove (4/4, triplet swing)
    g0 = INTRO_BEATS * B
    trip = B / 3
    CH = {"F": ["F3", "A3", "C4"], "Eb": ["Eb3", "G3", "Bb3"], "C": ["C3", "E3", "G3"], "Bb": ["Bb2", "D3", "F3"]}
    prog = ["F", "F", "Eb", "F",           # tumbi riff
            "F", "C", "C", "F", "F", "Bb", "F", "F",   # Happy Birthday on flute
            "F", "Eb", "F", "C"]           # riff out
    riffs = {"F": ["F5", None, "F5", "A5", None, "C6", "A5", None, "F5", "G5", None, "A5"],
             "Eb": ["Eb5", None, "Eb5", "G5", None, "Bb5", "G5", None, "F5", "Eb5", None, "F5"],
             "C": ["E5", None, "E5", "G5", None, "C6", "Bb5", None, "G5", "E5", None, "G5"],
             "Bb": ["D5", None, "D5", "F5", None, "Bb5", "F5", None, "D5", "C5", None, "D5"]}
    for bar, ch in enumerate(prog):
        b0 = g0 + bar * 4 * B
        last = bar == len(prog) - 1
        # dhol chaal
        for slot in range(12):
            tt = b0 + slot * trip + hr.uniform(-0.004, 0.004)
            if last and slot >= 6:  # fill into the end
                add(tilli(0.5 + 0.5 * (slot - 6) / 5), tt, 0.2, 0.30)
                add(tilli(0.4), tt + trip / 2, -0.2, 0.22)
                continue
            if slot in (0, 6): add(dagga(1.0), tt, -0.05, 0.30)
            elif slot in (2, 8): add(dagga(0.45, ge=True), tt, -0.05, 0.24)
            elif slot == 11: add(dagga(0.6), tt, -0.05, 0.24)
            if slot in (3, 9): add(tilli(1.0), tt, 0.15, 0.32)
            elif slot in (2, 5, 8, 11): add(tilli(0.45), tt, 0.15, 0.25)
            if slot in (3, 9): add(clap(1.0), tt + 0.005, -0.25, 0.22)
            if slot % 3 == 0: add(chimta(0.9), tt, 0.5, 0.13)
            elif slot % 3 == 2: add(chimta(0.55), tt, 0.5, 0.10)
        # bass (root on 1, fifth on "and" of 2, root on 3)
        root = midi(nm(CH[ch][0]) - 12)
        for sl, f in ((0, root), (5, root * 1.5), (6, root), (11, root * 1.5)):
            add(bass(f, trip * 2, 1.0), b0 + sl * trip, 0, 0.12)
        # harmonium chord stabs on the offbeats
        for sl in (2, 5, 8, 11):
            add(harmonium([midi(nm(x) + 12) for x in CH[ch]], trip * 0.9, 1.0), b0 + sl * trip, -0.4, 0.15)
        # tumbi riff (bars 0-3, 12-15) and softly under the melody
        if bar < 4 or bar >= 12:
            for sl, note in enumerate(riffs[ch]):
                if note: add(tumbi(midi(nm(note)), 1.0), b0 + sl * trip, 0.35, 0.34)
        elif bar % 2 == 1:
            for sl in (0, 3, 6, 9):
                add(tumbi(midi(nm(CH[ch][0]) + 24), 0.6), b0 + sl * trip, 0.4, 0.12)
    # flute melody: bhangra "Happy Birthday" over bars 4-11 (swung)
    mel = [("C5", -1, .67), ("C5", -.33, .33), ("D5", 0, 1), ("C5", 1, 1), ("F5", 2, 1), ("E5", 3, 2.5),
           ("C5", 7, .67), ("C5", 7.67, .33),
           ("D5", 8, 1), ("C5", 9, 1), ("G5", 10, 1), ("F5", 11, 3.6), ("C5", 15, .67), ("C5", 15.67, .33),
           ("C6", 16, 1), ("A5", 17, 1), ("F5", 18, 1), ("E5", 19, 1), ("D5", 20, 2.6), ("Bb5", 23, .67), ("Bb5", 23.67, .33),
           ("A5", 24, 1), ("F5", 25, 1), ("G5", 26, 1), ("F5", 27, 4.5)]
    m0 = g0 + 4 * 4 * B
    for note, b, ln in mel:
        tt = m0 + b * B
        add(flute(midi(nm(note)), ln * B * 0.92, 1.0), tt, -0.1, 0.36)
        add(flute(midi(nm(note) + 12), ln * B * 0.92, 0.35), tt + 0.01, 0.2, 0.09)
    # final hit + shimmer
    end_t = g0 + len(prog) * 4 * B
    add(dagga(1.0), end_t, 0, 0.7)
    add(tilli(1.0), end_t, 0.1, 0.4)
    add(chimta(1.0), end_t, 0.5, 0.2)
    add(harmonium([midi(nm(x) + 12) for x in CH["F"]], 2.2, 1.0), end_t, -0.3, 0.12)
    for k, x in enumerate(["F5", "A5", "C6", "F6"]):
        add(musicbox(midi(nm(x)), 0.8), end_t + 0.25 + k * 0.12, 0.3, 0.16)

    # room reverb
    ir_n = int(1.3 * SR); ti = np.arange(ir_n) / SR
    def ir(seed):
        z = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-ti / 0.28)
        z = np.convolve(z, np.ones(5) / 5, "same"); z[: int(0.01 * SR)] = 0
        return z / np.sqrt((z ** 2).sum())
    def conv(x, h):
        m = 1 << int(math.ceil(math.log2(len(x) + len(h))))
        return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[: len(x)]
    st2 = np.stack([L * 0.85 + conv(L, ir(1)) * 0.28, R * 0.85 + conv(R, ir(2)) * 0.28], 1)[: int(total * SR)]
    fade = int(1.4 * SR); st2[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    st2 /= np.abs(st2).max() / 0.95
    raw = os.path.join(TMP, "music_raw.wav")
    with wave.open(raw, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((st2 * 32767).astype(np.int16).tobytes())
    out = os.path.join(TMP, "music.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "highpass=f=38,lowpass=f=11500,equalizer=f=110:t=q:w=1:g=-3,equalizer=f=2500:t=q:w=1.2:g=2,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120,loudnorm=I=-14:TP=-1.2:LRA=9",
                    "-ar", str(SR), out], check=True)
    return out

# ================================================================== render
def pulse(t):
    """small zoom bump on the dhol downbeats (beats 1 & 3) in the groove"""
    if t < DROP or t > ENDCARD: return 0.0
    ph = ((t - DROP) / B) % 2
    return 0.018 * math.exp(-ph * 7)

def main():
    music = compose()
    caps = [caption_sprite(c[2], c[3]) for c in CAPTIONS]
    it, hb, ec = intro_title(), big_hb(), end_card()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", music, "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "slow",
                            "-crf", "26" if PREVIEW else "16", "-pix_fmt", "yuv420p", "-profile:v", "high",
                            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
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
                z = s["kb"][0] + (s["kb"][1] - s["kb"][0]) * ease(u)
                fr = zoom(fr, z + pulse(t))
                w = ease((t - s["on"]) / s["xin"]) if s["xin"] and t < s["on"] + s["xin"] else 1.0
                layers.append((fr, w))
        for k in [k for k in readers if SHOTS[k]["off"] < t - 0.05 and k != len(SHOTS) - 1]:
            readers.pop(k).close()
        if len(layers) == 1: frame = layers[0][0]
        else:
            (a, _), (b, wb) = layers[0], layers[-1]
            frame = (a.astype(np.float32) * (1 - wb) + b.astype(np.float32) * wb).astype(np.uint8)
        if t >= ENDCARD:
            k = ease((t - ENDCARD) / 0.7)
            bl = cv2.resize(cv2.GaussianBlur(cv2.resize(frame, (W // 4, H // 4)), (0, 0), 6), (W, H)).astype(np.float32)
            bl = bl * 0.78 + np.array([24, 8, 10], np.float32)
            frame = np.clip(frame.astype(np.float32) * (1 - k) + bl * k, 0, 255).astype(np.uint8)
        frame = look(frame)
        # drop flash
        if DROP - 0.02 <= t < DROP + 0.25:
            k = 1 - (t - DROP + 0.02) / 0.27
            frame = np.clip(frame.astype(np.float32) * (1 - 0.55 * k) + 255 * 0.55 * k, 0, 255).astype(np.uint8)
        floaters(frame, t, ease((t - DROP) / 1.0) * (0.55 if t < ENDCARD else 0.55 + 0.45 * ease((t - ENDCARD) / 0.8)))
        draw_confetti(frame, t)

        a0, a1 = INTRO_TITLE
        if t < a1:
            al = ease((t - 0.2) / 0.8) * (1 - ease((t - (a1 - 0.5)) / 0.5))
            blit(frame, it, (W - it.width) / 2 - 30, 1140 + 20 * (1 - ease((t - 0.2) / 0.8)), al)
        h0, h1 = BIG_HB
        if h0 <= t < h1:
            k = ease_out_back((t - h0) / 0.45)
            al = min(1, (t - h0) / 0.1) * (1 - ease((t - (h1 - 0.3)) / 0.3))
            blit(frame, hb, (W - hb.width) / 2 - 20, 1120, al, 0.6 + 0.4 * k)
        for (c0, c1, txt, style), spr in zip(CAPTIONS, caps):
            if c0 <= t < c1:
                if style == "pill":
                    # the two pills swap instantly (no dip) so the template text underneath never shows
                    fin = min(1, (t - c0) / 0.05) if txt == "hold my hand" else 1.0
                    fout = 1 - ease((t - (c1 - 0.05)) / 0.05) if txt == "playtime!" else 1.0
                    al = fin * fout
                    blit(frame, spr, (W - spr.width) / 2 + 10, 300, al)
                else:
                    al = ease((t - c0) / 0.3) * (1 - ease((t - (c1 - 0.25)) / 0.25))
                    blit(frame, spr, (W - spr.width) / 2 - 30, 1330 + 16 * (1 - ease((t - c0) / 0.3)), al,
                         0.9 + 0.1 * ease_out_back((t - c0) / 0.35))
        if t >= ENDCARD + 0.2:
            k = ease_out_back((t - ENDCARD - 0.2) / 0.6)
            blit(frame, ec, (W - ec.width) / 2 - 20, 560, min(1, (t - ENDCARD - 0.2) / 0.25), 0.7 + 0.3 * k)
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    for r in readers.values(): r.close()
    enc.stdin.close(); enc.wait()
    print("done", OUT, f"{OUT_DUR:.2f}s")

if __name__ == "__main__":
    main()
