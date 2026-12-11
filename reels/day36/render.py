"""Day 36 of 100 — playtime: tokri wala game (ball tokri mein daalo). Full 9:16 frame, reference-style B-roll edit.

Usage: python3 render.py <source.mp4> <out.mp4> <selfie_segmenter.tflite> [--preview]

Cards live in the black top band (face starts ~y 660). Animated overlays are real downloaded assets:
Google Noto Animated Emoji (CC BY 4.0) and Microsoft Fluent 3D emoji (MIT), in ./assets.
Times in this file are ORIGINAL video times; dead-air cuts are mapped automatically.
"""
import json, math, os, re, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT, SEG_MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
PREVIEW = "--preview" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "carousel_din1"))
import illus
W, H, FPS = 1080, 1920, 30
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_d36")
os.makedirs(TMP, exist_ok=True)
DY = 0                      # face already sits ~y 660-1220
BG = np.array([7, 7, 7], np.uint8)
TOP = 250                   # safe-zone top
SAFE_BOTTOM = 1580

CREAM = (255, 248, 238); INK = (36, 26, 22); YELLOW = (255, 210, 63); AMBER = (245, 166, 35)
TEAL = (22, 128, 120); GREEN = (46, 158, 91); CORAL = (226, 92, 80); WHITE = (255, 255, 255)
PINK = (240, 110, 150)

FD = os.path.join(HERE, "..", "din_regression", "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {
        "baloo": "Baloo2-ExtraBold.ttf", "baloo_sb": "Baloo2-SemiBold.ttf", "kalam": "Kalam-Bold.ttf",
        "pop": "Poppins-Bold.ttf", "pop_sb": "Poppins-SemiBold.ttf", "pop_xb": "Poppins-ExtraBold.ttf",
        "fredoka": "Fredoka-plain.ttf"}[name]), size)


# ------------------------------------------------------------------ dead-air cuts (measured pauses; no words)
CUTS = [(7.68, 8.28), (21.22, 21.66), (22.76, 23.20), (31.14, 31.38)]
SRC_DUR = 37.20
def o2n(t):
    s = 0.0
    for a, b in CUTS:
        if t >= b: s += b - a
        elif t > a: return a - s
    return t - s
OUT_DUR = o2n(SRC_DUR)
NFRAMES = int(round(OUT_DUR * FPS))

# ------------------------------------------------------------------ transcript (Hinglish as spoken; reconstructed from Whisper hi+en passes)
SEGMENTS = [
    (0.34, 3.14, "Aaj ke playtime mein ek tokri lo, aur 3 se 4 toys lo,"),
    (3.80, 7.56, "aur phir bachche ke saath baitho, aur bachche ko bolo:"),
    (8.40, 10.20, "“Ball tokri mein daalo.”"),
    (10.24, 12.56, "Phir ruko, aur bachche ko “ball” ya “daalo”"),
    (12.66, 14.70, "bolne ka mauka do."),
    (14.80, 18.06, "Agar woh sirf ishaara bhi kare, toh khush ho jao aur usi ko"),
    (18.20, 19.86, "expand karo:"),
    (20.30, 21.06, "“Yay!"),
    (21.76, 22.58, "Ball!"),
    (23.26, 24.40, "Daalo!”"),
    (24.70, 26.90, "Isse bachcha “daalo”, “nikaalo” jaise"),
    (27.00, 28.70, "naye words seekhta hai,"),
    (28.90, 30.72, "aur bachche ki vocabulary enhance hoti hai."),
    (31.42, 33.30, "Aaj playtime mein bachche ke saath ye try karo."),
    (33.38, 36.04, "Kal milte hain Day 37 mein, next tip ke saath."),
    (36.55, 37.20, "Follow karo!"),
]
KEYWORDS = {"tokri", "toys", "baitho", "ball", "daalo", "ruko", "mauka", "ishaara", "khush", "expand", "yay",
            "nikaalo", "words", "vocabulary", "try", "37", "follow"}

def load_db():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(a) // 320
    return 20 * np.log10(np.sqrt((a[: n * 320].reshape(n, 320) ** 2).mean(1)) + 1e-9)

def syl(w):
    w = re.sub(r"[^a-z0-9]", "", w.lower())
    if w.isdigit(): return 2
    return max(1, len(re.findall(r"[aeiouy]+", w)))

def word_times():
    """Every word with an estimated start time (original timeline): segment text spread over voiced frames by syllables."""
    db = load_db()
    words = []
    for s, e, text in SEGMENTS:
        i0, i1 = int(s / 0.02), min(len(db), int(e / 0.02))
        cum = np.concatenate([[0], np.cumsum((db[i0:i1] > -36).astype(float) + 0.04)]); cum /= cum[-1]
        ws = text.split()
        wt = np.array([syl(w) + (0.7 if re.search(r"[,.?!:]$", w) else 0) for w in ws], float)
        wc = np.concatenate([[0], np.cumsum(wt)]) / wt.sum()
        for k, w in enumerate(ws):
            words.append(dict(w=w, t=s + np.searchsorted(cum, wc[k]) * 0.02, seg_end=e))
    for k in range(len(words)):
        words[k]["end"] = min(words[k + 1]["t"], words[k]["seg_end"]) if k + 1 < len(words) else SRC_DUR
    return words

def find(words, token, after=0.0):
    for w in words:
        if w["t"] >= after and re.sub(r"[^a-z0-9]", "", w["w"].lower()) == token: return w["t"]
    raise KeyError(token)

def chunk_captions(words):
    """2-4 word caption lines; break at punctuation; short closing words are absorbed so nothing flashes alone."""
    lines, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        txt = " ".join(x["w"] for x in cur)
        end_seg = nxt is None or nxt["seg_end"] != w["seg_end"]
        hard = bool(re.search(r"[.?!:]$", w["w"])) or end_seg
        soft = bool(re.search(r",$", w["w"])) and len(cur) >= 2
        full = len(cur) >= 3 or len(txt) >= 16
        if nxt is not None and not hard and (full or soft):
            tail = [nxt]
            if not re.search(r"[,.?!:]$", nxt["w"]) and k + 2 < len(words) and re.search(r"[,.?!:]$", words[k + 2]["w"]):
                tail.append(words[k + 2])
            ttxt = " ".join(x["w"] for x in tail)
            if re.search(r"[,.?!:]$", tail[-1]["w"]) and len(ttxt) <= 9 and len(txt) + len(ttxt) <= 27:
                continue
        if hard or soft or full:
            lines.append(cur[:]); cur.clear()
    if cur: lines.append(cur[:])
    merged = []
    for ln in lines:
        if merged and len(" ".join(x["w"] for x in ln)) <= 9 and len(" ".join(x["w"] for x in merged[-1] + ln)) <= 28 \
                and merged[-1][-1]["seg_end"] == ln[0]["seg_end"]:
            merged[-1] = merged[-1] + ln
        else:
            merged.append(ln)
    lines = merged
    out = []
    for i, ln in enumerate(lines):
        t0 = ln[0]["t"]
        t1 = lines[i + 1][0]["t"] if i + 1 < len(lines) else SRC_DUR
        t1 = min(t1, ln[-1]["end"] + 0.6)
        segs, hl = [], 0
        for j, w in enumerate(ln):
            key = re.sub(r"[^a-z0-9]", "", w["w"].lower())
            is_hl = key in KEYWORDS and hl < 2
            hl += is_hl
            segs.append((w["w"] + (" " if j < len(ln) - 1 else ""), is_hl))
        out.append((o2n(t0), o2n(t1), segs))
    return out

# ------------------------------------------------------------------ drawing helpers
def rounded(size, r, fill, outline=None, width=0):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill, outline=outline, width=width)
    return im

def with_shadow(card, blur=22, off=(0, 12), op=110, pad=44):
    w, h = card.size
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = card.split()[3].point(lambda v: v * op // 255)
    sh.paste(Image.new("RGBA", card.size, (0, 0, 0, 255)), (pad + off[0], pad + off[1]), a)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(card, (pad, pad))
    return out, pad

def rich(d, x, y, segs, font, base, hl):
    for t, h in segs:
        d.text((x, y), t, font=font, fill=hl if h else base)
        x += font.getlength(t)

def rwidth(segs, font): return sum(font.getlength(t) for t, _ in segs)

def parse(text):
    return [(tok[1:-1], True) if tok.startswith("*") else (tok, False) for tok in re.split(r"(\*[^*]+\*)", text) if tok]

def icon_tick(size, col=GREEN):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=col + (255,))
    d.line([(0.27 * n, 0.53 * n), (0.44 * n, 0.69 * n), (0.74 * n, 0.35 * n)], fill=WHITE + (255,), width=int(n * 0.11), joint="curve")
    return im.resize((size, size), Image.LANCZOS)

def icon_cross(size, col=CORAL):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=col + (255,))
    for a, b in (((0.32, 0.32), (0.68, 0.68)), ((0.68, 0.32), (0.32, 0.68))):
        d.line([(a[0] * n, a[1] * n), (b[0] * n, b[1] * n)], fill=WHITE + (255,), width=int(n * 0.1))
    return im.resize((size, size), Image.LANCZOS)

def heart(size, col=(240, 90, 120)):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for k in range(160):
        th = 2 * math.pi * k / 160
        x = 16 * math.sin(th) ** 3
        y = 13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th)
        pts.append((n / 2 + x * n / 36, n / 2 - y * n / 36 + n * 0.04))
    ImageDraw.Draw(im).polygon(pts, fill=col + (255,))
    return im.resize((size, size), Image.LANCZOS)

def chat_icon(size, col=INK):
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n * 0.72], n * 0.2, fill=col + (255,))
    d.polygon([(n * 0.22, n * 0.66), (n * 0.48, n * 0.66), (n * 0.18, n * 0.98)], fill=col + (255,))
    for k in range(3):
        cx = n * (0.28 + 0.22 * k)
        d.ellipse([cx - n * 0.06, n * 0.3, cx + n * 0.06, n * 0.42], fill=YELLOW + (255,))
    return im.resize((size, size), Image.LANCZOS)

def steth_icon(size, col=WHITE):
    """simple stethoscope-ish 'expert' mark: circle + arc"""
    s = 4; n = size * s
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = int(n * 0.09)
    d.arc([n * 0.1, n * 0.02, n * 0.7, n * 0.62], 0, 180, fill=col + (255,), width=w)
    d.line([(n * 0.4, n * 0.62), (n * 0.4, n * 0.78)], fill=col + (255,), width=w)
    d.arc([n * 0.4 - 0.0, n * 0.5, n * 0.86, n * 0.96], 90, 180, fill=col + (255,), width=w)
    d.ellipse([n * 0.72, n * 0.48, n * 0.98, n * 0.74], outline=col + (255,), width=w)
    return im.resize((size, size), Image.LANCZOS)

GLASS_W = 960
def build_glass(lines, h):
    """B7: lines = [(text_with_*hl*, font, base, hl)]"""
    im = Image.new("RGBA", (GLASS_W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, GLASS_W - 2, h - 2], 38, outline=(255, 255, 255, 170), width=3)
    y = 30
    for text, font, base, hl, lh in lines:
        segs = parse(text)
        rich(d, (GLASS_W - rwidth(segs, font)) / 2, y, segs, font, base, hl)
        y += lh
    mi = Image.new("L", (GLASS_W, h), 0)
    ImageDraw.Draw(mi).rounded_rectangle([0, 0, GLASS_W - 1, h - 1], 38, fill=255)
    return im, np.asarray(mi).astype(np.float32) / 255

def build_list(title, items, icon, accent, title_font="fredoka", outline=None):
    """B3 tick list / red-outline card: base + per-row sprites."""
    cw, row_h = 980, 74
    tf, itf = F(title_font, 50), F("pop_sb", 40)
    ch = 26 + 62 + 10 + row_h * len(items) + 16
    card = rounded((cw, ch), 36, CREAM + (248,), outline=outline, width=6 if outline else 0)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([34, 24, 46, 24 + 54], 6, fill=accent + (255,))
    d.text((64, 26 + 28), title, font=tf, fill=INK, anchor="lm")
    base, pad = with_shadow(card, op=120)
    rows = []
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0))
        rich(ImageDraw.Draw(r), 74, 12, parse(it), itf, INK, accent)
        rows.append((r, pad + 34, pad + 26 + 62 + 10 + i * row_h))
    return base, rows, icon(54), pad

def build_caption(segs):
    size = 66
    while size > 48:
        font = F("pop_xb", size)
        if rwidth(segs, font) <= 820: break
        size -= 2
    font = F("pop_xb", size)
    tw = int(rwidth(segs, font))
    pw, ph = tw + 64, size + 44
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, pw - 1, ph - 1], 24, fill=(14, 12, 10, 205))
    rich(ImageDraw.Draw(im), 32, 14, segs, font, WHITE, YELLOW)
    return im

# ------------------------------------------------------------------ compositing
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

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease_out_back(x):
    x = min(1.0, max(0.0, x)); c = 1.4; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def env(t, t0, t1, fin=0.3, fout=0.3):
    if t < t0 or t > t1: return 0.0
    a = 1.0 if fin == 0 else ease((t - t0) / fin)
    return a * (1 - ease((t - (t1 - fout)) / fout)) if fout else a

# shift + feathered seam into matching black
SEAM = np.clip((np.arange(H)[:, None] - DY) / 70.0, 0, 1).astype(np.float32)[..., None]
def reframe(src):
    out = np.empty((H, W, 3), np.uint8)
    out[:] = BG
    out[DY:] = src[: H - DY]
    return (out.astype(np.float32) * SEAM + BG.astype(np.float32) * (1 - SEAM)).astype(np.uint8)

# ------------------------------------------------------------------ audio
SR = 48000
def sfx_pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 18) + 380) / SR) * np.exp(-t * 45) * 0.9
def sfx_ding():
    n = int(0.55 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(1318.5, 1.0), (2637, 0.25), (3955, 0.08)])
    return s * np.exp(-t * 8) * np.minimum(1, t / 0.004) * 0.55
def sfx_whoosh(dur=0.42):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(3).standard_normal(n); out = np.zeros(n); y = 0.0
    al = 1 - np.exp(-2 * np.pi * (300 + 2600 * np.sin(np.pi * t / dur) ** 2) / SR)
    for i in range(n): y += al[i] * (noise[i] - y); out[i] = y
    return out * np.sin(np.pi * t / dur) ** 2 * 0.6

def build_audio(events):
    voice = os.path.join(TMP, "voice.wav")
    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR + 1)
    segs = list(zip(b[0::2], b[1::2]))
    fc = [f"[0:a]atrim={a}:{c},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,areverse,afade=t=in:d=0.012,areverse[a{i}]"
          for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1,highpass=f=70,"
              "acompressor=threshold=-20dB:ratio=2:attack=10:release=150,loudnorm=I=-14:TP=-1.5:LRA=8[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                    "-ar", str(SR), "-ac", "1", voice], check=True)
    with wave.open(voice) as wf:
        v = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    mix = np.zeros(int(OUT_DUR * SR) + SR, np.float32); mix[:len(v)] += v
    lib, gain = SFX
    for t, k in events:
        s = lib[k] * gain[k]; i = int(max(0, t) * SR)
        mix[i:i + len(s)] += s[: len(mix) - i]
    mix = np.clip(mix[: int(OUT_DUR * SR)], -0.98, 0.98)
    p = os.path.join(TMP, "mix.wav")
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    return p

def make_segmenter():
    import mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpp.BaseOptions(model_asset_path=SEG_MODEL), output_confidence_masks=True))
    def person_mask(frame):
        small = np.ascontiguousarray(cv2.resize(frame, (540, 960), interpolation=cv2.INTER_AREA))
        m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small)).confidence_masks[0].numpy_view()
        m = m[..., 0] if m.ndim == 3 else m
        m = cv2.GaussianBlur(np.clip((m.astype(np.float32) - 0.25) / 0.5, 0, 1), (0, 0), 2)
        return cv2.resize(m, (W, H))
    return person_mask

# ------------------------------------------------------------------ extra sound effects (soft)
def sfx_chime():
    n = int(1.2 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        s = int(k * 0.07 * SR); tt = t[: n - s]
        out[s:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5) * np.minimum(1, tt / 0.003)
    return out * 0.45
def sfx_clink():
    n = int(0.5 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(2400, 1), (3710, .6), (5230, .35)])
    return s * np.exp(-t * 14) * 0.5
def sfx_swish():
    return sfx_whoosh(0.28)
def sfx_tick():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 90) * 0.8
def sfx_boop():
    n = int(0.16 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(330 - 120 * t / 0.16) / SR) * np.exp(-t * 18) * 0.8

def _sfx_lib():
    return ({"pop": sfx_pop(), "ding": sfx_ding(), "whoosh": sfx_whoosh(), "chime": sfx_chime(), "clink": sfx_clink(),
             "swish": sfx_swish(), "tick": sfx_tick(), "boop": sfx_boop()},
            {"pop": 0.15, "ding": 0.10, "whoosh": 0.08, "chime": 0.10, "clink": 0.09, "swish": 0.07, "tick": 0.10,
             "boop": 0.12})


# ------------------------------------------------------------------ more soft sound effects
def sfx_thunk():
    n = int(0.25 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(180 - 80 * t / 0.25) / SR) * np.exp(-t * 22)
    click = np.random.default_rng(1).standard_normal(n) * np.exp(-t * 300) * 0.4
    return (body + click) * 0.8
def sfx_scribble(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(2).standard_normal(n)
    bp = cv2.GaussianBlur(noise.reshape(1, -1).astype(np.float32), (0, 0), 2).ravel() - cv2.GaussianBlur(noise.reshape(1, -1).astype(np.float32), (0, 0), 12).ravel()
    strokes = (np.sin(2 * np.pi * 7 * t) > -0.2).astype(float)
    strokes = cv2.GaussianBlur(strokes.reshape(1, -1).astype(np.float32), (0, 0), 200).ravel()
    return bp * strokes * np.sin(np.pi * t / dur) * 1.4
def sfx_flip():
    n = int(0.18 * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(4).standard_normal(n).astype(np.float32)
    hp = noise - cv2.GaussianBlur(noise.reshape(1, -1), (0, 0), 6).ravel()
    return hp * np.exp(-t * 25) * np.minimum(1, t / 0.01) * 0.8

def _sfx_lib():
    return ({"pop": sfx_pop(), "ding": sfx_ding(), "whoosh": sfx_whoosh(), "chime": sfx_chime(), "clink": sfx_clink(),
             "swish": sfx_swish(), "tick": sfx_tick(), "boop": sfx_boop(), "thunk": sfx_thunk(),
             "scribble": sfx_scribble(), "flip": sfx_flip()},
            {"pop": 0.15, "ding": 0.10, "whoosh": 0.08, "chime": 0.09, "clink": 0.08, "swish": 0.07, "tick": 0.09,
             "boop": 0.11, "thunk": 0.13, "scribble": 0.05, "flip": 0.10})

# ------------------------------------------------------------------ cards
def fit(name, txts, maxw, start):
    sz = start
    while max(F(name, sz).getlength(t) for t in txts) > maxw: sz -= 2
    return F(name, sz)

# ------------------------------------------------------------------ extra sound effects for this reel
def sfx_clap():
    n = int(0.9 * SR); out = np.zeros(n); rng = np.random.default_rng(7)
    for k in range(6):
        s = int((k * 0.13 + rng.uniform(0, 0.02)) * SR); m = int(0.06 * SR)
        nz = rng.standard_normal(m).astype(np.float32)
        nz = nz - cv2.GaussianBlur(nz.reshape(1, -1), (0, 0), 3).ravel()
        out[s:s + m] += nz * np.exp(-np.arange(m) / SR * 60)
    return out * 0.9
def sfx_ring():
    n = int(0.7 * SR); t = np.arange(n) / SR
    gate = (np.sin(2 * np.pi * 14 * t) > 0).astype(float)
    return (np.sin(2 * np.pi * 1760 * t) + 0.5 * np.sin(2 * np.pi * 2350 * t)) * gate * np.exp(-t * 3.5) * 0.45
def sfx_sparkle():
    n = int(0.8 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k, f in enumerate((2093, 2637, 3136, 3520, 4186)):
        s = int(k * 0.05 * SR); tt = t[: n - s]
        out[s:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9)
    return out * 0.3

def sfx_library():
    lib, gain = _sfx_lib()
    lib.update(clap=sfx_clap(), ring=sfx_ring(), sparkle=sfx_sparkle())
    gain.update(clap=0.10, ring=0.06, sparkle=0.08)
    return lib, gain


# ------------------------------------------------------------------ sticker helpers
def sticker(im, border=10):
    a = np.asarray(im.split()[3]); pad = border + 30
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.uint8)
    big[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
    dil = cv2.dilate((big > 40).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * border + 1,) * 2))
    dil = cv2.GaussianBlur(dil, (0, 0), 1.2)
    out = Image.new("RGBA", (big.shape[1], big.shape[0]), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 8), Image.fromarray(dil).point(lambda v: v * 120 // 255))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    white = Image.new("RGBA", out.size, (255, 255, 255, 255)); white.putalpha(Image.fromarray(dil))
    out.alpha_composite(white); out.alpha_composite(im, (pad, pad))
    return out

def bubble(text, fill=WHITE, ink=INK, size=40):
    f = F("baloo", size); lines = text.split("\n"); lh = int(size * 1.05)
    w = int(max(f.getlength(l) for l in lines)) + 50; h = lh * len(lines) + 28
    b = Image.new("RGBA", (w, h + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], min(h // 2, 36), fill=fill + (255,))
    d.polygon([(w * 0.5, h - 2), (w * 0.5 + 30, h - 2), (w * 0.48, h + 24)], fill=fill + (255,))
    for i, l in enumerate(lines): d.text((w / 2, 14 + lh * i + lh / 2 + 2), l, font=f, fill=ink, anchor="mm")
    return with_shadow(b, blur=10, off=(0, 6), op=110, pad=24)[0]

def rot(im, deg): return im.rotate(deg, resample=Image.BICUBIC, expand=True)

# ------------------------------------------------------------------ downloaded animated stickers
AD = os.path.join(HERE, "assets")
FRAME_S = 0.05                     # Noto animated webp: ~20 fps loop
def load_anim(code, size, border=8):
    im = Image.open(os.path.join(AD, code + ".webp")); out = []
    for i in range(im.n_frames):
        im.seek(i)
        fr = im.convert("RGBA").resize((size, size), Image.LANCZOS)
        out.append(sticker(fr, border) if border else fr)
    return out
def load_png(name, size, border=8):
    im = Image.open(os.path.join(AD, name + ".png")).convert("RGBA").resize((size, size), Image.LANCZOS)
    return sticker(im, border) if border else im
def anim_at(frames, t, t0): return frames[int(max(0.0, t - t0) / FRAME_S) % len(frames)]

def chip(text, fill, ink=WHITE, size=38, icon=None):
    f = F("pop_xb", size); w = int(f.getlength(text)) + 56 + (48 if icon else 0); h = size + 30
    im = rounded((w, h), h // 2, fill + (255,)); x = 28
    if icon is not None: im.alpha_composite(icon.resize((40, 40), Image.LANCZOS), (22, (h - 40) // 2)); x = 72
    ImageDraw.Draw(im).text((x, h // 2 + 1), text, font=f, fill=ink, anchor="lm")
    return with_shadow(im, blur=10, off=(0, 6), op=110, pad=22)[0]

# ------------------------------------------------------------------ cards
def build_hook():
    cw = 980
    pf = F("pop_xb", 30); lab = "DAY 34 / 100  ·  SPEECH TIPS"
    pw = int(pf.getlength(lab)) + 64
    pill = rounded((pw, 60), 30, INK + (240,)); d = ImageDraw.Draw(pill)
    d.text((32, 30), lab, font=pf, fill=YELLOW, anchor="lm")
    bar = rounded((pw, 12), 6, (255, 255, 255, 60))
    ImageDraw.Draw(bar).rounded_rectangle([0, 0, int(pw * 0.34), 11], 6, fill=YELLOW + (255,))
    l1, l2 = "Aaj ka playtime game:", "BODY PARTS GAME"
    f1, f2 = F("baloo", 54), fit("pop_xb", [l2], cw - 80, 96)
    sub = "“Naak kahan hai?”  ·  sirf 5 minute"
    sf = fit("pop_sb", [sub], cw - 160, 36)
    box_h = 28 + 62 + 108 + 14 + 58 + 24
    box = rounded((cw, box_h), 34, YELLOW + (255,)); d = ImageDraw.Draw(box)
    d.text((cw // 2, 28 + 31), l1, font=f1, fill=INK, anchor="mm")
    d.text((cw // 2, 28 + 62 + 54), l2, font=f2, fill=INK, anchor="mm")
    sw = sf.getlength(sub) + 64; y = 28 + 62 + 108 + 14
    d.rounded_rectangle([cw / 2 - sw / 2, y, cw / 2 + sw / 2, y + 58], 29, fill=INK)
    d.text((cw // 2, y + 30), sub, font=sf, fill=YELLOW, anchor="mm")
    boxs, bpad = with_shadow(box, op=120)
    return pill, bar, boxs, bpad

def build_behind_title():
    f = F("pop_xb", 380); txt = "34"
    w = int(f.getlength(txt)) + 40
    im = Image.new("RGBA", (w, 420), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w // 2, 210), txt, font=f, fill=(255, 210, 63, 120), anchor="mm")
    return im

STEP_COL = [TEAL, (75, 115, 175), CORAL, GREEN]
def build_step(n, title, sub):
    cw = 980; col = STEP_COL[n - 1]
    tf = F("baloo", 62); sf = F("pop_sb", 38)
    while rwidth(parse(title), tf) > cw - 210: tf = F("baloo", tf.size - 2)
    while rwidth(parse(sub), sf) > cw - 210: sf = F("pop_sb", sf.size - 2)
    ch = 216
    card = rounded((cw, ch), 36, CREAM + (250,)); d = ImageDraw.Draw(card)
    d.ellipse([30, 30, 150, 150], fill=col)
    d.text((90, 92), str(n), font=F("pop_xb", 76), fill=WHITE, anchor="mm")
    d.text((90, 180), "STEP", font=F("pop", 24), fill=(130, 115, 105), anchor="mm")
    rich(d, 178, 28, parse(title), tf, INK, col)
    rich(d, 180, 120, parse(sub), sf, (80, 68, 60), col)
    for k in range(4):
        x = cw - 40 - (3 - k) * 30
        d.ellipse([x - 9, 182 - 9, x + 9, 182 + 9], fill=col if k < n else (225, 214, 200))
    return with_shadow(card, op=120)[0]

def build_save():
    cw, row_h = 980, 60
    items = ["Poocho: “*Naak* kahan hai?”", "Apni naak, phir *bachche ki naak* touch",
             "*Ruko*… phir poocho: “Eyes kahan hain?”", "Ishaara ya bole: *khush ho jao* + repeat"]
    ch = 26 + 56 + 12 + row_h * 4 + 16
    card = rounded((cw, ch), 34, (255, 255, 255, 250)); d = ImageDraw.Draw(card)
    s = 4; bm = Image.new("RGBA", (34 * s, 46 * s), (0, 0, 0, 0))
    ImageDraw.Draw(bm).polygon([(0, 0), (34 * s, 0), (34 * s, 46 * s), (17 * s, 33 * s), (0, 46 * s)], fill=TEAL + (255,))
    card.alpha_composite(bm.resize((34, 46), Image.LANCZOS), (40, 31))
    d.text((92, 26 + 28), "SAVE THIS", font=F("pop_xb", 44), fill=TEAL, anchor="lm")
    d.text((cw - 40, 26 + 28), "body parts game · roz 5 min", font=F("kalam", 34), fill=(120, 100, 95), anchor="rm")
    base, pad = with_shadow(card, op=120)
    rows = []
    nf, f = F("pop_xb", 28), F("pop_sb", 36)
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0)); rd = ImageDraw.Draw(r)
        rd.ellipse([0, 7, 44, 51], fill=STEP_COL[i]); rd.text((22, 29), str(i + 1), font=nf, fill=WHITE, anchor="mm")
        ff = f
        while rwidth(parse(it), ff) > cw - 160: ff = F("pop_sb", ff.size - 2)
        rich(rd, 64, 6, parse(it), ff, INK, STEP_COL[i])
        rows.append((r, pad + 40, pad + 26 + 56 + 12 + i * row_h))
    return base, rows

def build_comment():
    cw, ch = 980, 330
    card = rounded((cw, ch), 38, YELLOW + (255,)); d = ImageDraw.Draw(card)
    f1, fk = F("baloo", 64), F("pop_xb", 58)
    a, kw = "Comment ", "PLAYTIME"
    kw_w = fk.getlength(kw) + 48
    x = (cw - (f1.getlength(a) + kw_w)) / 2; y = 30
    d.text((x, y + 2), a, font=f1, fill=INK); x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 82], 22, fill=INK)
    d.text((x + kw_w / 2, y + 39), kw, font=fk, fill=YELLOW, anchor="mm")
    t2 = "aur main 10 playtime ideas ki checklist DM karungi"
    d.text((cw // 2, 152), t2, font=fit("pop_sb", [t2], cw - 80, 35), fill=(70, 55, 15), anchor="mm")
    sf = F("pop_xb", 36); st = "Kal Day 35: ek common mistake"
    pw = int(sf.getlength(st)) + 80
    d.rounded_rectangle([(cw - pw) // 2, 214, (cw + pw) // 2, 290], 38, fill=INK)
    d.text((cw // 2, 252), st, font=sf, fill=WHITE, anchor="mm")
    return with_shadow(card, op=130)[0]

def confetti(t, t0, rng_seed=5, n=46):
    """burst from the right side; particles stay right of the face (x>=730) or in the top band"""
    rng = np.random.default_rng(rng_seed)
    u = t - t0
    if u < 0 or u > 1.6: return []
    out = []
    cols = [YELLOW, CORAL, TEAL, PINK, (75, 115, 175), GREEN]
    for i in range(n):
        ang = rng.uniform(math.radians(100), math.radians(170)); sp = rng.uniform(700, 1300)
        x = 1000 + math.cos(ang) * sp * u * 0.55
        y = 1180 - math.sin(ang) * sp * u + 900 * u * u
        x = max(x, 735 + (i % 7) * 4)
        out.append((x, y, cols[i % len(cols)], rng.uniform(0, 360) + u * 400, max(0.0, 1 - u / 1.6)))
    return out

# ------------------------------------------------------------------ reference-style layout
BG_W, BG_H = 1240, 2160            # backdrops are bigger than the frame for Ken Burns
FACE_C = (480, 870)                # face centre in the 1080x1920 source scale
TITLE_Y = 312

def build_title():
    f = F("pop_sb", 64)
    a, b = "Day 35: Common ", "Mistake"
    w = int(f.getlength(a + b)) + 20
    im = Image.new("RGBA", (w, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((10, 45), a, font=f, fill=WHITE, anchor="lm")
    d.text((10 + f.getlength(a), 45), b, font=f, fill=YELLOW, anchor="lm")
    pill = rounded((w + 50, 104), 52, (14, 12, 10, 200)); pill.alpha_composite(im, (25, 7))
    return pill

def build_ref_caption(segs):
    f = F("pop_xb", 50)
    while rwidth(segs, f) > 900: f = F("pop_xb", f.size - 2)
    w = int(rwidth(segs, f)) + 40
    im = Image.new("RGBA", (w, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20
    for t, h in segs:
        d.text((x, 50), t, font=f, fill=YELLOW if h else WHITE, anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0))
        x += f.getlength(t)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (0, 4), im.split()[3])
    out = sh.filter(ImageFilter.GaussianBlur(6)); out.alpha_composite(im)
    return out

def keyword(text, size=118, col=YELLOW):
    f = F("pop_xb", size)
    while f.getlength(text) > 960: f = F("pop_xb", f.size - 4)
    w = int(f.getlength(text)) + 60; h = int(size * 1.5)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w / 2, h / 2), text, font=f, fill=col, anchor="mm", stroke_width=max(6, size // 14), stroke_fill=(40, 22, 10))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 170), (0, 8), im.split()[3])
    out = sh.filter(ImageFilter.GaussianBlur(8)); out.alpha_composite(im)
    return out

def paper_bg(seed, base=(246, 238, 222), ink=((214, 120, 80), (110, 150, 110), (200, 160, 70), (120, 140, 190))):
    """paper-collage backdrop with hand-drawn doodles (bigger than the band for Ken Burns)"""
    bw, bh = BG_W, BG_H
    rng = np.random.default_rng(seed)
    a = np.ones((bh, bw, 3), np.float32) * np.array(base, np.float32)
    a += rng.normal(0, 6, (bh, bw, 1)).astype(np.float32)
    a += cv2.GaussianBlur(rng.normal(0, 18, (bh, bw)).astype(np.float32), (0, 0), 40)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    for k in range(44):
        col = ink[k % len(ink)] + (150,)
        x, y = rng.uniform(0, bw), rng.uniform(0, bh); s = rng.uniform(30, 70); kind = k % 5
        if kind == 0:   # star
            pts = [(x + s * math.cos(math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else .45),
                    y - s * math.sin(math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else .45)) for i in range(10)]
            d.line(pts + [pts[0]], fill=col, width=5)
        elif kind == 1:  # swirl
            pts = [(x + (6 + i * 1.6) * math.cos(i * .35), y + (6 + i * 1.6) * math.sin(i * .35)) for i in range(40)]
            d.line(pts, fill=col, width=5)
        elif kind == 2:  # arrow
            ang = rng.uniform(0, 2 * math.pi); x2, y2 = x + s * 1.6 * math.cos(ang), y + s * 1.6 * math.sin(ang)
            d.line([(x, y), (x2, y2)], fill=col, width=6)
            for da in (2.6, -2.6):
                d.line([(x2, y2), (x2 + 26 * math.cos(ang + da), y2 + 26 * math.sin(ang + da))], fill=col, width=6)
        elif kind == 3:  # leaf
            d.ellipse([x - s, y - s * .35, x + s, y + s * .35], outline=col, width=5); d.line([(x - s, y), (x + s, y)], fill=col, width=3)
        else:            # dots
            for i in range(5): d.ellipse([x + i * 22 - 6, y - 6, x + i * 22 + 6, y + 6], fill=col)
    return np.asarray(im.convert("RGB"))

def flat_bg(seed, c1, c2):
    bw, bh = BG_W, BG_H
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    r = np.sqrt((xx - bw / 2) ** 2 + (yy - bh / 2) ** 2) / (bw * .7)
    a = np.array(c1, np.float32) * (1 - r[..., None]) + np.array(c2, np.float32) * r[..., None]
    a += np.random.default_rng(seed).normal(0, 4, (bh, bw, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed + 1)
    for _ in range(50):
        x, y, s = rng.uniform(0, bw), rng.uniform(0, bh), rng.uniform(4, 12)
        d.ellipse([x - s, y - s, x + s, y + s], fill=tuple(min(255, int(v * 1.25 + 20)) for v in c1))
    return np.asarray(im)

def torn_card(w, h, seed, fill=(255, 255, 255)):
    rng = np.random.default_rng(seed); pts = []
    for i in range(40): pts.append((i / 39 * w, rng.uniform(0, 14)))
    for i in range(30): pts.append((w - rng.uniform(0, 14), i / 29 * h))
    for i in range(40): pts.append(((1 - i / 39) * w, h - rng.uniform(0, 14)))
    for i in range(30): pts.append((rng.uniform(0, 14), (1 - i / 29) * h))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).polygon(pts, fill=fill + (255,))
    return with_shadow(im, blur=16, off=(0, 10), op=90, pad=30)[0]

def label_chip(text, col):
    f = F("pop_xb", 40); w = int(f.getlength(text)) + 50
    im = rounded((w, 70), 35, col + (255,)); ImageDraw.Draw(im).text((w / 2, 36), text, font=f, fill=WHITE, anchor="mm")
    return with_shadow(im, blur=8, off=(0, 5), op=110, pad=16)[0]

def big(name, size): return Image.open(os.path.join(AD, name + ".png")).convert("RGBA").resize((size, size), Image.LANCZOS)
def big_anim(code, size):
    im = Image.open(os.path.join(AD, code + ".webp")); out = []
    for i in range(im.n_frames):
        im.seek(i); out.append(im.convert("RGBA").resize((size, size), Image.LANCZOS))
    return out

def pip_of(frame):
    """speaker picture-in-picture (keeps her on screen during B-roll)"""
    cx, cy = FACE_C; w, h = 520, 620
    crop = frame[cy - 330:cy - 330 + h, cx - w // 2:cx + w // 2]
    im = Image.fromarray(np.ascontiguousarray(crop)).resize((250, 298), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 30, fill=255)
    im.putalpha(m)
    out = Image.new("RGBA", (im.width + 12, im.height + 12), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle([0, 0, out.width - 1, out.height - 1], 36, fill=(255, 255, 255, 255))
    out.alpha_composite(im, (6, 6))
    return with_shadow(out, blur=12, off=(0, 8), op=140, pad=20)[0]

def follow_card(avatar, state):
    """state 0: Follow, 1: Following"""
    w, h = 520, 250
    im = rounded((w, h), 34, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    av = avatar.resize((110, 110), Image.LANCZOS); m = Image.new("L", (110, 110), 0); ImageDraw.Draw(m).ellipse([0, 0, 109, 109], fill=255)
    d.ellipse([w / 2 - 61, 14, w / 2 + 61, 136], fill=(240, 110, 150)); im.paste(av, (int(w / 2 - 55), 20), m)
    d.text((w / 2, 160), "Drishti · Speech Therapist", font=F("pop_xb", 32), fill=INK, anchor="mm")
    bw_ = 220
    if state == 0:
        d.rounded_rectangle([w / 2 - bw_ / 2, 190, w / 2 + bw_ / 2, 236], 23, fill=(0, 149, 246))
        d.text((w / 2, 213), "Follow", font=F("pop_xb", 28), fill=WHITE, anchor="mm")
    else:
        d.rounded_rectangle([w / 2 - bw_ / 2, 190, w / 2 + bw_ / 2, 236], 23, fill=(239, 239, 239))
        d.text((w / 2 + 14, 213), "Following", font=F("pop_xb", 28), fill=INK, anchor="mm")
        im.alpha_composite(icon_tick(28, GREEN), (int(w / 2 - 92), 199))
    return with_shadow(im, blur=18, off=(0, 10), op=150, pad=30)[0]

def SS(w, h):
    k = 3; im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), k
def down(im, k): return im.resize((im.width // k, im.height // k), Image.LANCZOS)

def cursor_icon():
    im, d, k = SS(60, 80)
    pts = [(4, 4), (4, 64), (20, 50), (32, 76), (42, 72), (30, 46), (52, 46)]
    d.polygon([(x * k, y * k) for x, y in pts], fill=WHITE, outline=INK, width=4 * k)
    return down(im, k)

# ------------------------------------------------------------------ music bed (soft plucked chords)
def music_bed(dur):
    bpm = 96; beat = 60 / bpm; n = int(dur * SR); out = np.zeros(n + SR * 3)
    chords = [(261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6)]
    t = np.arange(int(1.6 * SR)) / SR
    def pluck(f, amp):
        return amp * (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 3.2) * np.minimum(1, t / .004)
    k = 0; tt = 0.0
    while tt < dur:
        ch = chords[(k // 8) % 4]
        for j, f in enumerate(ch if k % 2 == 0 else ch[1:] + (ch[0] * 2,)):
            i = int((tt + j * .045) * SR); s = pluck(f, .26 if k % 2 == 0 else .16); out[i:i + len(s)] += s
        if k % 4 == 0:
            i = int(tt * SR); b = pluck(ch[0] / 2, .35); out[i:i + len(b)] += b
        k += 1; tt += beat / 2
    out = out[:n]
    fade = np.minimum(1, np.arange(n) / (SR * .5)) * np.minimum(1, (n - np.arange(n)) / (SR * 1.0))
    return out * fade / (np.abs(out).max() + 1e-9)

def build_comment():
    cw, ch = 980, 300
    card = rounded((cw, ch), 38, YELLOW + (255,)); d = ImageDraw.Draw(card)
    f1, fk = F("baloo", 62), F("pop_xb", 56)
    a, kw = "Comment ", "CHECKLIST"
    kw_w = fk.getlength(kw) + 48
    x = (cw - (f1.getlength(a) + kw_w)) / 2; y = 28
    d.text((x, y + 2), a, font=f1, fill=INK); x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 80], 22, fill=INK)
    d.text((x + kw_w / 2, y + 38), kw, font=fk, fill=YELLOW, anchor="mm")
    t2 = "aur main aapko aise 10 aur tips DM karungi"
    d.text((cw // 2, 146), t2, font=fit("pop_sb", [t2], cw - 80, 36), fill=(70, 55, 15), anchor="mm")
    sf = F("pop_xb", 34); st = "Kal milte hain Day 36 mein"
    pw = int(sf.getlength(st)) + 80
    d.rounded_rectangle([(cw - pw) // 2, 200, (cw + pw) // 2, 268], 34, fill=INK)
    d.text((cw // 2, 234), st, font=sf, fill=WHITE, anchor="mm")
    return with_shadow(card, op=130)[0]

def big_digit(n, col):
    f = F("pop_xb", 300); im = Image.new("RGBA", (300, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((150, 180), str(n), font=f, fill=col, anchor="mm", stroke_width=14, stroke_fill=(40, 22, 10))
    return im

def balloon_text(text, w=700):
    f = F("baloo", 64)
    while f.getlength(text) > w - 90: f = F("baloo", f.size - 2)
    h = 170
    im = Image.new("RGBA", (w, h + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h], 60, fill=(255, 255, 255, 255), outline=INK, width=6)
    d.polygon([(120, h - 4), (200, h - 4), (90, h + 46)], fill=(255, 255, 255, 255), outline=None)
    d.line([(120, h - 1), (90, h + 46), (200, h - 1)], fill=INK, width=6)
    d.text((w / 2, h / 2), text, font=f, fill=INK, anchor="mm")
    return with_shadow(im, blur=14, off=(0, 8), op=110, pad=24)[0]

# ------------------------------------------------------------------ Day 36: animated 3D (Fluent) heroes
APNG_S = 0.042                     # animated Fluent APNG: 24 fps loop
_cache = {}
def a3d(name, size, border=0):
    """animated 3D Fluent emoji (APNG) -> list of RGBA frames (lightly sharpened after upscaling)"""
    key = (name, size, border)
    if key not in _cache:
        im = Image.open(os.path.join(AD, name + ".png")); out = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            fr = im.convert("RGBA").resize((size, size), Image.LANCZOS)
            if size > 256: fr = fr.filter(ImageFilter.UnsharpMask(2, 60, 2))
            out.append(sticker(fr, border) if border else fr)
        _cache[key] = out
    return _cache[key]
def at(frames, t, t0): return frames[int(max(0.0, t - t0) / APNG_S) % len(frames)]

def build_title():
    f = F("pop_sb", 64)
    a, b = "Day 36: ", "Tokri Wala Game"
    w = int(f.getlength(a + b)) + 20
    im = Image.new("RGBA", (w, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((10, 45), a, font=f, fill=WHITE, anchor="lm")
    d.text((10 + f.getlength(a), 45), b, font=f, fill=YELLOW, anchor="lm")
    pill = rounded((w + 50, 104), 52, (14, 12, 10, 200)); pill.alpha_composite(im, (25, 7))
    return pill

def word_chip(text, fill, ink=INK, size=60):
    f = F("baloo", size); w = int(f.getlength(text)) + 70; h = int(size * 1.45)
    im = rounded((w, h), h // 2, fill + (255,), outline=INK + (255,), width=5)
    ImageDraw.Draw(im).text((w / 2, h / 2 + 4), text, font=f, fill=ink, anchor="mm")
    return with_shadow(im, blur=10, off=(0, 7), op=130, pad=22)[0]

def bar_meter(p):
    """vocabulary meter (p 0..1)"""
    w, h = 620, 74
    im = rounded((w, h), 37, (255, 255, 255, 235), outline=INK + (255,), width=5)
    d = ImageDraw.Draw(im)
    if p > 0.02: d.rounded_rectangle([8, 8, 8 + (w - 16) * p, h - 9], 29, fill=GREEN)
    d.text((w / 2, h / 2 + 2), "VOCABULARY", font=F("pop_xb", 34), fill=INK, anchor="mm")
    return with_shadow(im, blur=10, off=(0, 6), op=120, pad=20)[0]


def main():
    global SFX
    words = word_times()
    caps = chunk_captions(words)
    json.dump([(round(a, 2), round(b, 2), "".join(t for t, _ in s)) for a, b, s in caps],
              open(os.path.join(HERE, "captions_timing.json"), "w"), indent=1, ensure_ascii=False)
    cap_spr = [build_ref_caption(s) for _, _, s in caps]
    N = o2n
    fw = lambda tok, after=0.0: N(find(words, tok, after))

    BR = [   # full-frame B-roll scenes (output times); the speaker stays on screen in the PiP
        (fw("tokri") - 0.15, N(3.14), "basket"),
        (N(8.40) - 0.05, N(10.20), "instruct"),
        (fw("ruko") - 0.1, N(14.70), "wait"),
        (fw("ishaara", 14.8) - 0.15, N(18.06), "ishaara"),
        (fw("daalo", 24.6) - 0.1, N(28.70), "learn"),
        (N(28.90) - 0.05, N(30.72), "vocab"),
        (fw("kal", 33.3) - 0.1, N(36.04), "day37"),
    ]
    T_SIT0, T_SIT1 = fw("saath", 3.8) - 0.15, N(7.56)
    T_YAY, T_BALL, T_DAALO, T_DEMO1 = fw("yay"), fw("ball", 21.5), fw("daalo", 23.0), N(24.42)
    T_TRY0, T_TRY1 = fw("try", 31.0) - 0.1, N(33.30)
    T_BOLNE, T_KHUSH, T_NIK, T_NAYE = fw("bolne", 12.5), fw("khush", 14.8), fw("nikaalo"), fw("naye")
    ZOOMS = [(fw("aur", 3.8) - 0.1, 0.3, N(7.4), 0.35), (fw("expand") - 0.1, 0.25, T_DEMO1 - 0.1, 0.3),
             (fw("aaj", 31.0) - 0.1, 0.3, T_TRY1 - 0.1, 0.3)]
    ANCHOR = (500, 1100)
    END0 = N(35.95)

    title = build_title()
    BGS = {"basket": paper_bg(21), "instruct": flat_bg(22, (255, 205, 70), (230, 130, 40)), "wait": paper_bg(23),
           "ishaara": flat_bg(24, (36, 120, 112), (12, 52, 50)), "learn": paper_bg(25),
           "vocab": flat_bg(26, (75, 115, 175), (24, 36, 70)), "day37": flat_bg(27, (52, 48, 70), (14, 12, 22))}
    KW = {"basket": keyword("1 TOKRI + 3-4 TOYS", 110), "instruct": keyword("BALL TOKRI MEIN DAALO", 92, WHITE),
          "wait": keyword("RUKO…", 130), "wait2": keyword("BOLNE KA MAUKA DO", 100),
          "ishaara": keyword("SIRF ISHAARA?", 116, WHITE), "ishaara2": keyword("KHUSH HO JAO!", 120),
          "learn": keyword("NAYE WORDS", 130), "vocab": keyword("VOCABULARY BADHTI HAI", 92, WHITE),
          "day37": keyword("KAL: DAY 37", 130)}
    BASKET = big("ms_basket_3d", 440); BASKET_S = big("ms_basket_3d", 340)
    WOMAN, GIRL, CHILD = big("ms_woman_tipping_hand_3d_medium", 400), big("ms_girl_3d_medium", 300), big("ms_child_3d_medium", 360)
    BALL = big("ms_soccer_ball_3d", 170)
    TOYS = [a3d("a_soccer_ball", 190), a3d("a_teddy_bear", 230), a3d("a_automobile", 220), a3d("a_yo-yo", 170)]
    A_HOUR, A_GIRL, A_THINK = a3d("a_hourglass_not_done", 300), a3d("a_girl", 330), a3d("a_thinking_face", 190)
    A_POINT, A_STAR, A_POP = a3d("a_backhand_index_pointing_right", 260), a3d("a_star-struck", 300), a3d("a_party_popper", 260)
    A_BOY, A_BOOKS, A_SPARK, A_CAL = a3d("a_boy", 330), big("a_books", 300), a3d("a_sparkles", 200), a3d("a_spiral_calendar", 420)
    A_CLAP = a3d("a_clapping_hands", 230)
    # stickers over the speaker (white die-cut border so they read on the black backdrop)
    S_WOMAN, S_GIRL = load_png("ms_woman_3d_medium", 230, 8), load_png("ms_girl_3d_medium", 190, 8)
    S_PARTY, S_BALL, S_DOWN = a3d("a_partying_face", 170, 8), a3d("a_soccer_ball", 150, 8), a3d("a_backhand_index_pointing_down", 160, 8)
    S_BASKET, S_THUMB, S_CLAP = load_png("ms_basket_3d", 170, 8), a3d("a_thumbs_up", 210, 8), a3d("a_clapping_hands", 170, 8)
    C_YAY, C_BALL, C_DAALO = word_chip("Yay!", YELLOW), word_chip("Ball!", WHITE), word_chip("Daalo!", (130, 220, 160))
    C_SIT = word_chip("Saath baitho", WHITE, size=50)
    C_D2, C_N2 = word_chip("daalo", YELLOW, size=58), word_chip("nikaalo", (130, 220, 160), size=58)
    VOC = ["ball", "tokri", "daalo", "nikaalo", "ruko"]
    C_VOC = [word_chip(v, c, size=46) for v, c in zip(VOC, [WHITE, YELLOW, (130, 220, 160), WHITE, YELLOW])]
    B_INS = balloon_text("“Ball tokri mein daalo!”", 640)
    CUR = cursor_icon()

    lib, gain = sfx_library()
    events = [(s, "whoosh") for s, _, _ in BR] + [(s + 0.14, "pop") for s, _, _ in BR]
    events += [(s - 0.12, "swish") for s, _, _, _ in ZOOMS]
    b0 = BR[0][0]
    events += [(b0 + 0.3 + 0.3 * i, "pop") for i in range(4)]
    events += [(T_SIT0, "pop"), (T_YAY, "sparkle"), (T_BALL, "pop"), (T_DAALO, "thunk"), (BR[1][0] + 0.9, "thunk"),
               (BR[2][0] + 0.2, "tick"), (BR[2][0] + 0.7, "tick"), (BR[2][0] + 1.2, "tick"), (T_KHUSH, "clap"),
               (T_KHUSH + 0.05, "chime"), (T_NIK, "boop"), (BR[5][0] + 0.2, "sparkle"), (BR[6][0] + 0.1, "flip"),
               (T_TRY0, "ding"), (END0 + 0.9, "tick"), (END0 + 0.95, "ding")]
    SFX = (lib, gain)
    audio = build_audio(events)
    with wave.open(audio) as wf:
        mix = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    mb = music_bed(len(mix) / SR + 0.1)[:len(mix)]; mix = mix[:len(mb)]
    mix = np.clip(mix + mb * 0.055, -0.98, 0.98)
    with wave.open(audio, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())

    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR)
    segs = [(a, c) for a, c in zip(b[0::2], b[1::2]) if c - a > 1e-3]
    fc = [f"[0:v]trim={a}:{c},setpts=PTS-STARTPTS[v{i}]" for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,scale=1080:1920:flags=lanczos,"
              "unsharp=5:5:0.5,colorbalance=rs=0.02:gs=0.006:bs=-0.02,eq=contrast=1.05:saturation=1.06:gamma=1.04,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264",
                            "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "18",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    only = [int(float(x) * FPS) for x in os.environ.get("ONLY", "").split(",") if x]
    avatar = None

    def zoom_at(t):
        z = 1.0 + 0.05 * (t / OUT_DUR)
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1.06 + 0.06 * v)
        return z

    def kb(bg, u):
        z = 1.0 + 0.06 * u
        cw, ch = BG_W / z, BG_H / z
        x0, y0 = (BG_W - cw) / 2 + 20 * u, (BG_H - ch) / 2
        M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
        return cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR)

    HY = 790
    def scene(kind, t, t0, t1):
        u = (t - t0) / max(0.1, t1 - t0)
        img = kb(BGS[kind], u).copy()
        pin = lambda d=0.0, dur=0.32: max(0.01, 0.55 + 0.45 * ease_out_back((t - t0 - d) / dur))
        cxb = W / 2; bob = 6 * math.sin(t * 5)
        kw = kind
        if kind == "basket":
            bx, by = cxb - 220 - 40, HY + 20
            # toys fly in one by one and land in the basket
            tgt = [(bx + 40, by - 95), (bx + 200, by - 150), (bx + 110, by - 40), (bx + 290, by - 40)]
            src_ = [(-300, by - 300), (W + 100, by - 400), (-300, by + 300), (W + 100, by + 200)]
            for i, fr in enumerate(TOYS):
                d0 = t0 + 0.3 + 0.3 * i
                if t < d0: continue
                p = ease_out_back((t - d0) / 0.4)
                x = src_[i][0] + (tgt[i][0] - src_[i][0]) * p; y = src_[i][1] + (tgt[i][1] - src_[i][1]) * p
                blit(img, at(fr, t, d0), x, y + (3 * math.sin(t * 6 + i)), 1)
            blit(img, BASKET, bx, by + 60, 1, pin(0.0))
        elif kind == "instruct":
            blit(img, WOMAN, 20, HY + 10 + bob, 1, pin(0.0))
            blit(img, B_INS, 40, HY - 250, 1, pin(0.15))
            bx, by = 600, HY + 230
            p = min(1.0, max(0.0, (t - t0 - 0.5) / 0.4))
            yb = HY + 40 + (by - 40 - (HY + 40)) * (p * p) - (0 if p < 1 else 30 * abs(math.sin((t - t0 - 0.9) * 9)) * math.exp(-(t - t0 - 0.9) * 5))
            blit(img, BALL, bx + 90, yb, 1, pin(0.3))
            blit(img, BASKET_S, bx, by, 1, pin(0.1))
        elif kind == "wait":
            blit(img, at(A_HOUR, t, t0), 110, HY - 20, 1, pin(0.0))
            blit(img, at(A_GIRL, t, t0), 590, HY + 60 + bob, 1, pin(0.2))
            if t < T_BOLNE: blit(img, at(A_THINK, t, t0), 790, HY - 40, 1, pin(0.45))
            else:
                blit(img, at(A_SPARK, t, T_BOLNE), 780, HY - 60, 1, max(0.01, 0.55 + 0.45 * ease_out_back((t - T_BOLNE) / 0.3)))
                kw = "wait2"
        elif kind == "ishaara":
            blit(img, CHILD, 70, HY + 20 + bob, 1, pin(0.0))
            if t < T_KHUSH:
                blit(img, at(A_POINT, t, t0), 450, HY + 60, 1, pin(0.2))
                blit(img, BASKET_S, 700, HY + 120, 1, pin(0.3))
            else:
                kw = "ishaara2"; pp = lambda d=0.0: max(0.01, 0.55 + 0.45 * ease_out_back((t - T_KHUSH - d) / 0.3))
                blit(img, at(A_STAR, t, T_KHUSH), 520, HY - 10, 1, pp())
                blit(img, at(A_POP, t, T_KHUSH), 760, HY + 260, 1, pp(0.1))
                for x, y, col, ang, al in confetti(t, T_KHUSH, 9):
                    s_ = Image.new("RGBA", (22, 12), col + (255,)).rotate(ang, expand=True)
                    blit(img, s_, x, y, al)
        elif kind == "learn":
            bx, by = cxb - 170, HY + 120
            blit(img, BASKET_S, bx, by, 1, pin(0.0))
            ph = ((t - t0) % 1.3) / 1.3                       # ball goes in, then comes out
            inside = ph < 0.5
            yb = by - 160 + (130 * ease(ph / 0.5) if inside else 130 * (1 - ease((ph - 0.5) / 0.5)))
            blit(img, BALL, bx + 85, yb, 1, pin(0.15))
            if inside and ph > 0.3: blit(img, BASKET_S, bx, by, 1, pin(0.0))
            blit(img, C_D2, 60, HY - 120, 1, pin(0.2))
            if t >= T_NIK: blit(img, C_N2, 560, HY - 60, 1, max(0.01, 0.55 + 0.45 * ease_out_back((t - T_NIK) / 0.3)))
            if t >= T_NAYE: blit(img, at(A_SPARK, t, T_NAYE), 80, HY + 230, 1, max(0.01, 0.55 + 0.45 * ease_out_back((t - T_NAYE) / 0.3)))
        elif kind == "vocab":
            blit(img, at(A_BOY, t, t0), cxb - 165 - 120, HY - 40 + bob, 1, pin(0.0))
            blit(img, A_BOOKS, cxb + 60, HY + 70, 1, pin(0.15))
            pos = [(40, HY - 200), (560, HY - 230), (20, HY + 210), (600, HY - 55), (330, HY - 300)]
            for i, (c, (x, y)) in enumerate(zip(C_VOC, pos)):
                d0 = t0 + 0.15 + 0.2 * i
                if t >= d0: blit(img, c, x, y + 4 * math.sin(t * 4 + i), 1, max(0.01, 0.55 + 0.45 * ease_out_back((t - d0) / 0.3)))
            m = bar_meter(0.2 + 0.75 * ease((t - t0 - 0.2) / 1.2)); blit(img, m, cxb - m.width / 2, 1085, 1, pin(0.1))
        elif kind == "day37":
            blit(img, at(A_CAL, t, t0), cxb - 210, HY - 110 + bob, 1, pin(0.0))
        k = KW[kw]
        ky = 1215 if kind != "vocab" else 1235
        if t >= t0 + 0.12: blit(img, k, cxb - k.width / 2, ky, 1, pin(0.12, 0.3))
        return img

    def overlays(frame, t):
        """animated 3D stickers next to the speaker (right side, clear of her face)"""
        pp = lambda d0: max(0.01, 0.55 + 0.45 * ease_out_back((t - d0) / 0.3))
        if T_SIT0 <= t < T_SIT1:
            blit(frame, S_WOMAN, 770, 760, 1, pp(T_SIT0)); blit(frame, S_GIRL, 820, 980, 1, pp(T_SIT0 + 0.15))
            blit(frame, C_SIT, 560, 1220, 1, pp(T_SIT0 + 0.3))
        if T_YAY <= t < T_DEMO1:
            blit(frame, C_YAY, 700, 700, 1, pp(T_YAY)); blit(frame, at(S_PARTY, t, T_YAY), 30, 760, 1, pp(T_YAY + 0.05))
            if t >= T_BALL: blit(frame, C_BALL, 720, 870, 1, pp(T_BALL)); blit(frame, at(S_BALL, t, T_BALL), 40, 960, 1, pp(T_BALL + 0.05))
            if t >= T_DAALO:
                blit(frame, C_DAALO, 700, 1040, 1, pp(T_DAALO))
                blit(frame, at(S_DOWN, t, T_DAALO), 860, 1140, 1, pp(T_DAALO + 0.05))
        if T_TRY0 <= t < T_TRY1:
            blit(frame, at(S_THUMB, t, T_TRY0), 790, 820, 1, pp(T_TRY0))

    for fi in range(NFRAMES):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        if only and fi not in only: continue
        t = fi / FPS
        src = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if avatar is None and t >= 1.0:
            cx_, cy_ = FACE_C; avatar = Image.fromarray(np.ascontiguousarray(src[cy_ - 300:cy_ + 180, cx_ - 240:cx_ + 240]))
        cur = next(((s, e, k) for s, e, k in BR if s <= t < e), None)
        if cur:
            frame = scene(cur[2], t, cur[0], cur[1])
            p = pip_of(src); blit(frame, p, W - p.width + 6, 372, 1)
        else:
            frame = src.copy()
            z = zoom_at(t)
            if z > 1.0005:
                ax, ay = ANCHOR
                frame = cv2.warpAffine(frame, np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]]), (W, H),
                                       flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            overlays(frame, t)
        blit(frame, title, (W - title.width) / 2, TITLE_Y - title.height / 2)
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                blit(frame, spr, (W - spr.width) / 2, (1530 if t >= END0 else 1440) - spr.height / 2, 1.0, 1.0 if c0 <= 0.01 else 0.93 + 0.07 * ease_out_back((t - c0) / 0.14))
                break
        if t >= END0 and avatar is not None:
            u = t - END0; st = 1 if u >= 0.95 else 0
            card = follow_card(avatar, st)
            blit(frame, card, 555, 1160 + 30 * (1 - ease(u / 0.35)), min(1, u / 0.3), 0.86 + 0.06 * ease_out_back(u / 0.4))
            if 0.4 <= u <= 1.6:
                p = ease((u - 0.4) / 0.5); cxp = 900 - 100 * p; cyp = 1440 - 60 * p
                blit(frame, CUR, cxp, cyp, 1.0, 0.85 if 0.9 <= u <= 1.0 else 1.0)
        if only:
            Image.fromarray(frame).save(f"{OUT}_{fi / FPS:.2f}.png")
            if fi >= max(only): break
            continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s", [(round(float(s), 2), round(float(e), 2), k) for s, e, k in BR])

if __name__ == "__main__":
    main()
