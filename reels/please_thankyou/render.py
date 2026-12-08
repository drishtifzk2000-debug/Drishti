"""Dinner pe 'Please' aur 'Thank you' — talking-head reel edit.

Usage: python3 render.py <source.mp4> <out.mp4> <selfie_segmenter.tflite> [--preview]

The black-background shot is moved down DY px (top filled with matching black) so headline/cards live in the
top band and never touch the face. Animated stickers (drawn in code) sit in the lower corner over the arm.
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
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_pt")
os.makedirs(TMP, exist_ok=True)
DY = 360                    # speaker shift down (face then sits ~y 650-1110)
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
CUTS = [(5.86, 6.13), (7.62, 7.79), (15.38, 15.66), (17.33, 17.53), (28.19, 28.37)]
SRC_DUR = 32.05
def o2n(t):
    s = 0.0
    for a, b in CUTS:
        if t >= b: s += b - a
        elif t > a: return a - s
    return t - s
OUT_DUR = o2n(SRC_DUR)
NFRAMES = int(round(OUT_DUR * FPS))

# ------------------------------------------------------------------ transcript (Hinglish as spoken)
SEGMENTS = [
    (0.00, 2.50, "Aaj dinner pe bacche ko please aur thank you bolna sikhayein."),
    (2.50, 4.80, "Plate lo, roti lo usmein aur bolo thank you."),
    (4.80, 6.20, "Phir aap bacche ko roti do"),
    (6.20, 8.20, "aur bacche ko bolo, thank you bolo."),
    (8.20, 11.00, "Baccha nahi bolta hai, toh aap bol do, thank you mummy."),
    (11.00, 12.50, "This is a daily-based task."),
    (12.50, 15.20, "Jab aap daily yeh cheez karoge toh baccha ek din zaroor bolega."),
    (15.20, 17.00, "Lekin ise daily karna padega."),
    (17.00, 18.30, "That is the most important thing."),
    (18.30, 21.20, "Baccha yeh cheez daily sunega toh definitely ek din zaroor bolega."),
    (21.20, 24.20, "So there is no pressure, no frustration, just repeat."),
    (24.20, 28.00, "Aur yeh daily task ki questioning aur daily task mein yeh cheez baccha zaroor bolna seekhega."),
    (28.00, 29.50, "Aaj yeh cheez try karo"),
    (29.50, 32.05, "aur kal play time ke idea ke liye mujhe follow kar lena."),
]
KEYWORDS = {"dinner", "please", "thank", "you", "roti", "plate", "daily", "dailybased", "task", "zaroor", "bolega",
            "important", "pressure", "frustration", "repeat", "seekhega", "try", "play", "time", "follow", "mummy"}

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
        full = len(cur) >= 4 or len(txt) >= 18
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

# ------------------------------------------------------------------ cards
def build_question():
    """H1 + H3: label pill + yellow box with the full hook (visible from frame 1)."""
    cw = 960
    pf = F("pop", 30); lab = "DINNER TIME TIP"
    pw = int(pf.getlength(lab)) + 110
    pill = rounded((pw, 58), 29, (255, 255, 255, 240))
    pill.alpha_composite(heart(34), (24, 12))
    ImageDraw.Draw(pill).text((70, 29), lab, font=pf, fill=INK, anchor="lm")
    f1, f2 = F("pop_sb", 42), F("baloo", 86)
    l1 = "Dinner pe bachche ko sikhayein"
    box_h = 30 + 54 + 96 + 26
    box = rounded((cw, box_h), 34, YELLOW + (255,))
    d = ImageDraw.Draw(box)
    d.text((cw // 2, 30 + 27), l1, font=f1, fill=(70, 50, 10), anchor="mm")
    segs = [("“Please”", True), (" aur ", False), ("“Thank you”", True)]
    x = (cw - rwidth(segs, f2)) / 2
    for tx, hl in segs:
        if hl:
            d.rounded_rectangle([x - 6, 30 + 62, x + f2.getlength(tx) + 6, 30 + 62 + 84], 18, fill=INK)
        d.text((x, 30 + 50), tx, font=f2, fill=YELLOW if hl else INK)
        x += f2.getlength(tx)
    boxs, bpad = with_shadow(box, op=120)
    return pill, boxs, bpad

def build_behind_title():
    f = F("pop_xb", 170); txt = "THANK YOU"
    w = int(f.getlength(txt)) + 40
    im = Image.new("RGBA", (w, 260), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w // 2, 130), txt, font=f, fill=(255, 210, 63, 95), anchor="mm")
    if im.width > W - 20:
        im = im.resize((W - 20, int(260 * (W - 20) / im.width)), Image.LANCZOS)
    return im

def build_rows_card(title, items, icons, accent, outline=None):
    """B3 list with per-row icons; compact so it fits above the head."""
    cw, row_h = 960, 66
    tf, itf = F("fredoka", 46), F("pop_sb", 37)
    ch = 24 + 56 + 8 + row_h * len(items) + 14
    card = rounded((cw, ch), 34, CREAM + (248,), outline=outline, width=6 if outline else 0)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([32, 24, 44, 24 + 50], 6, fill=accent + (255,))
    d.text((62, 24 + 26), title, font=tf, fill=INK, anchor="lm")
    base, pad = with_shadow(card, op=120)
    rows = []
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0))
        rich(ImageDraw.Draw(r), 70, 10, parse(it), itf, INK, accent)
        rows.append((r, pad + 32, pad + 24 + 56 + 8 + i * row_h, icons[i](50)))
    return base, rows

def build_sticky():
    w, h = 660, 220
    note = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(note)
    d.rectangle([0, 0, w - 1, h - 1], fill=(255, 236, 150, 255))
    d.polygon([(w - 50, h), (w, h - 50), (w, h)], fill=(236, 210, 110, 255))
    f = F("kalam", 80)
    d.text((40, 30), "Roz karna hai!", font=f, fill=INK)
    d.text((42, 134), "that is the most important thing", font=F("kalam", 38), fill=(120, 80, 40))
    note.alpha_composite(heart(52), (int(40 + f.getlength("Roz karna hai!") + 16), 58))
    note.alpha_composite(Image.new("RGBA", (180, 44), (255, 255, 255, 150)), ((w - 180) // 2, 0))
    note, _ = with_shadow(note, op=130, off=(6, 14))
    return note.rotate(-3, resample=Image.BICUBIC, expand=True)

DAYS = ["M", "T", "W", "T", "F", "S", "S"]
def build_week():
    """animated 'roz' tracker: base card + day circle positions"""
    cw, ch = 960, 250
    card = rounded((cw, ch), 34, CREAM + (248,))
    d = ImageDraw.Draw(card)
    segs = parse("Roz *sunega* → ek din *zaroor bolega*")
    f = F("baloo", 54)
    rich(d, (cw - rwidth(segs, f)) / 2, 20, segs, f, INK, TEAL)
    pos = []
    for i, lab in enumerate(DAYS):
        cx = 110 + i * 123; cy = 170
        d.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], outline=(220, 205, 180), width=5)
        d.text((cx, cy), lab, font=F("pop_xb", 34), fill=(190, 175, 150), anchor="mm")
        pos.append((cx, cy))
    base, pad = with_shadow(card, op=120)
    return base, [(x + pad, y + pad) for x, y in pos]

def build_save():
    cw, row_h = 960, 70
    items = ["*Roti* do, khud bolo *“Thank you”*", "Nahi bola? *Aap bol do*", "*Roz* repeat · no pressure"]
    ch = 26 + 58 + 12 + row_h * 3 + 16
    card = rounded((cw, ch), 34, (255, 255, 255, 250)); d = ImageDraw.Draw(card)
    s = 4; bm = Image.new("RGBA", (34 * s, 46 * s), (0, 0, 0, 0))
    ImageDraw.Draw(bm).polygon([(0, 0), (34 * s, 0), (34 * s, 46 * s), (17 * s, 33 * s), (0, 46 * s)], fill=TEAL + (255,))
    card.alpha_composite(bm.resize((34, 46), Image.LANCZOS), (40, 32))
    d.text((92, 26 + 29), "SAVE THIS", font=F("pop_xb", 46), fill=TEAL, anchor="lm")
    d.text((cw - 40, 26 + 29), "roz dinner pe try karo", font=F("kalam", 34), fill=(120, 100, 95), anchor="rm")
    base, pad = with_shadow(card, op=120)
    rows = []
    nf, f = F("pop_xb", 30), F("pop_sb", 38)
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0)); rd = ImageDraw.Draw(r)
        rd.ellipse([0, 10, 48, 58], fill=TEAL); rd.text((24, 34), str(i + 1), font=nf, fill=WHITE, anchor="mm")
        rich(rd, 70, 11, parse(it), f, INK, TEAL)
        rows.append((r, pad + 40, pad + 26 + 58 + 12 + i * row_h))
    return base, rows

def build_comment():
    cw, ch = 960, 320
    card = rounded((cw, ch), 38, YELLOW + (255,)); d = ImageDraw.Draw(card)
    f1, fk = F("baloo", 64), F("pop_xb", 58)
    a, kw = "Comment ", "PLAYTIME"
    kw_w = fk.getlength(kw) + 48
    x = (cw - (f1.getlength(a) + kw_w)) / 2; y = 30
    d.text((x, y + 2), a, font=f1, fill=INK); x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 82], 22, fill=INK)
    d.text((x + kw_w / 2, y + 39), kw, font=fk, fill=YELLOW, anchor="mm")
    d.text((cw // 2, 152), "aur main kal ka playtime idea DM karungi", font=F("pop_sb", 35), fill=(70, 55, 15), anchor="mm")
    sf = F("pop", 36); st = "Follow karo · kal: Playtime idea"
    pw = int(sf.getlength(st)) + 120
    d.rounded_rectangle([(cw - pw) // 2, 212, (cw + pw) // 2, 282], 35, fill=WHITE)
    d.text(((cw - pw) // 2 + 38, 247), st, font=sf, fill=INK, anchor="lm")
    card.alpha_composite(heart(40), (int((cw + pw) // 2 - 66), 227))
    return with_shadow(card, op=130)

# ------------------------------------------------------------------ animated stickers (lower right, over the arm)
def sticker(im, border=10):
    """white die-cut border + soft shadow, like a sticker"""
    a = np.asarray(im.split()[3])
    pad = border + 30
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.uint8)
    big[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
    dil = cv2.dilate((big > 40).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * border + 1,) * 2))
    dil = cv2.GaussianBlur(dil, (0, 0), 1.2)
    out = Image.new("RGBA", (big.shape[1], big.shape[0]), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 8), Image.fromarray(dil).point(lambda v: v * 120 // 255))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    white = Image.new("RGBA", out.size, (255, 255, 255, 255)); white.putalpha(Image.fromarray(dil))
    out.alpha_composite(white)
    out.alpha_composite(im, (pad, pad))
    return out

def mini_bubble(text, fill=WHITE, ink=INK, size=44):
    f = F("baloo", size)
    lines = text.split("\n"); lh = int(size * 1.05)
    w = int(max(f.getlength(l) for l in lines)) + 56; h = lh * len(lines) + 30
    b = Image.new("RGBA", (w, h + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], min(h // 2, 40), fill=fill + (255,))
    d.polygon([(w * 0.42, h - 2), (w * 0.42 + 34, h - 2), (w * 0.4, h + 24)], fill=fill + (255,))
    for i, l in enumerate(lines):
        d.text((w / 2, 15 + lh * i + lh / 2 + 2), l, font=f, fill=ink, anchor="mm")
    sh, _ = with_shadow(b, blur=10, off=(0, 6), op=110, pad=24)
    return sh

def sparkle(size, col=(255, 236, 150)):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = n / 2
    d.polygon([(c, 0), (c + n * .1, c - n * .1), (n, c), (c + n * .1, c + n * .1), (c, n), (c - n * .1, c + n * .1),
               (0, c), (c - n * .1, c - n * .1)], fill=col + (255,))
    return im.resize((size, size), Image.LANCZOS)

def repeat_icon(size=240):
    k = 3; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=TEAL + (255,))
    m = n * .2; w = int(n * .08)
    d.arc([m, m, n - m, n - m], 20, 160, fill=WHITE, width=w)
    d.arc([m, m, n - m, n - m], 200, 340, fill=WHITE, width=w)
    for ang in (160, 340):
        a = math.radians(ang); r = (n - 2 * m) / 2
        px, py = n / 2 + r * math.cos(a), n / 2 + r * math.sin(a)
        t = math.radians(ang + 90)
        d.polygon([(px + n * .09 * math.cos(t), py + n * .09 * math.sin(t)),
                   (px + n * .08 * math.cos(a), py + n * .08 * math.sin(a)),
                   (px - n * .08 * math.cos(a), py - n * .08 * math.sin(a))], fill=WHITE)
    return im.resize((size, size), Image.LANCZOS)

def build_stickers():
    plate = sticker(illus.food_icon("roti", 290))
    kid_o = illus.high_chair_kid(hold="none", mouth="o"); kid_o = kid_o.resize((int(kid_o.width * .52), int(kid_o.height * .52)), Image.LANCZOS)
    kid_t = illus.high_chair_kid(hold="none", mouth="open"); kid_t = kid_t.resize(kid_o.size, Image.LANCZOS)
    kid_h = illus.high_chair_kid(hold="none", mouth="smile", eyes="closed"); kid_h = kid_h.resize(kid_o.size, Image.LANCZOS)
    roti = illus.food_icon("roti", 150)
    rep = repeat_icon(240)
    rep_txt = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    ImageDraw.Draw(rep_txt).text((120, 120), "ROZ", font=F("pop_xb", 60), fill=WHITE, anchor="mm")
    return dict(plate=plate, kid_o=sticker(kid_o), kid_t=sticker(kid_t), kid_h=sticker(kid_h), roti=roti,
                rep=rep, rep_txt=rep_txt,
                b_ty=mini_bubble("Thank\nyou!"), b_tym=mini_bubble("Thank you\nmummy!", PINK, WHITE, 44),
                b_ty2=mini_bubble("Thank\nyou!", PINK, WHITE), spark=sparkle(46))

SX, SY = 680, 1055          # sticker area (top-left, incl. 40px sticker padding): content x>=720, clear of the face
BX = 766                    # bubbles: content x>=790, right of the face

def rot(im, deg):
    return im.rotate(deg, resample=Image.BICUBIC, expand=True)

# ------------------------------------------------------------------ main
def main():
    global SFX
    words = word_times()
    caps = chunk_captions(words)
    json.dump([(round(a, 2), round(b, 2), "".join(t for t, _ in s)) for a, b, s in caps],
              open(os.path.join(TMP, "captions.json"), "w"), indent=1, ensure_ascii=False)
    cap_spr = [build_caption(s) for _, _, s in caps]
    N = o2n
    fw = lambda tok, after=0.0: N(find(words, tok, after))

    T = dict(
        q=(0.0, N(2.45)),
        steps=(N(2.5), N(10.95)),
        s_ticks=[fw("plate") - 0.05, fw("phir") - 0.05, fw("baccha", 8.0) - 0.05],
        glass1=(N(11.0), N(15.3)),
        sticky=(N(15.4), N(18.25)),
        week=(N(18.3), N(21.15)),
        rules=(N(21.2), N(24.15)),
        r_ticks=[fw("pressure") - 0.05, fw("frustration") - 0.05, fw("repeat") - 0.05],
        save=(N(24.2), OUT_DUR - 3.05),
        comment=(OUT_DUR - 3.0, OUT_DUR),
        # stickers
        st_plate=(N(2.55), N(4.75)), ty1=fw("thank", 3.5),
        st_kid=(N(4.85), N(10.95)), roti_in=fw("roti", 4.8), tym=fw("thank", 9.5),
        st_rep=(N(11.05), N(18.25)),
        st_kid2=(N(18.35), N(21.15)), ty2=fw("zaroor", 19.0),
    )
    week_t = [T["week"][0] + 0.35 + 0.27 * i for i in range(7)]
    ZMAX = 1.09
    ZOOMS = [(fw("daily", 11.0) - 0.1, 0.35, N(12.45), 0.45),
             (fw("most") - 0.1, 0.35, N(18.25), 0.45),
             (fw("just") - 0.1, 0.35, N(24.1), 0.45)]
    ANCHOR = (540, 1150)       # chin line after the shift -> face grows upward

    def zoom_at(t):
        z = 1.0
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if ri and t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1 + (ZMAX - 1) * v)
        return z

    pill, qbox, qpad = build_question()
    behind = build_behind_title()
    steps = build_rows_card("Dinner pe aise karo",
                            ["Roti lo, khud bolo *“Thank you”*", "Bachche ko roti do: *“Thank you bolo”*",
                             "Nahi bola? Aap bolo: *“Thank you mummy”*"],
                            [icon_tick] * 3, TEAL)
    rules = build_rows_card("Yaad rakho", ["No *pressure*", "No *frustration*", "Just *repeat* — roz"],
                            [icon_cross, icon_cross, icon_tick], CORAL)
    g1, g1m = build_glass([("Ye ek *daily task* hai", F("baloo", 70), INK, TEAL, 84),
                           ("roz karoge toh baccha *ek din zaroor bolega*", F("pop", 37), INK, TEAL, 56)], 190)
    sticky = build_sticky()
    week, week_pos = build_week()
    tick_small = icon_tick(80)
    save_base, save_rows = build_save()
    comment, _ = build_comment()
    ST = build_stickers()

    lib, gain = _sfx_lib()
    events = [(T[k][0], "pop") for k in ("steps", "glass1", "sticky", "week", "rules", "save", "comment")]
    events += [(t, "ding") for t in T["s_ticks"]]
    events += [(T["r_ticks"][0], "boop"), (T["r_ticks"][1], "boop"), (T["r_ticks"][2], "ding")]
    events += [(t, "tick") for t in week_t]
    events += [(s - (0.12 if ri else 0.18), "whoosh") for s, ri, _, _ in ZOOMS]
    events += [(T["st_plate"][0], "clink"), (T["ty1"], "pop"), (T["roti_in"] - 0.1, "swish"), (T["roti_in"] + 0.35, "clink"),
               (T["tym"], "chime"), (T["st_rep"][0], "pop"), (T["ty2"], "chime")]
    SFX = (lib, gain)
    audio = build_audio(events)
    person_mask = make_segmenter()

    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR + 1)
    segs = list(zip(b[0::2], b[1::2]))
    fc = [f"[0:v]trim={a}:{c},setpts=PTS-STARTPTS[v{i}]" for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,scale=1080:1920:flags=lanczos,"
              "colorbalance=rs=0.02:gs=0.005:bs=-0.025:rm=0.015:bm=-0.02,eq=contrast=1.03:saturation=1.03:gamma=1.02,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264",
                            "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "17",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    only = [int(float(x) * FPS) for x in os.environ.get("ONLY", "").split(",") if x]
    cx = lambda spr: (W - spr.width) / 2
    for fi in range(NFRAMES):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        if only and fi not in only: continue
        t = fi / FPS
        frame = reframe(np.frombuffer(buf, np.uint8).reshape(H, W, 3))
        z = zoom_at(t)
        if z > 1.0005:
            ax, ay = ANCHOR
            frame = cv2.warpAffine(frame, np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]]), (W, H),
                                   flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

        # ---- intro: H2 title behind the head + H1/H3 hook box (visible from the first frame)
        q0, q1 = T["q"]
        a = env(t, q0, q1, fin=0, fout=0.3)
        if a > 0:
            m = person_mask(frame)
            layer = np.zeros((H, W, 4), np.uint8)
            arr = np.asarray(behind); tx, ty = int(cx(behind)), 590
            layer[ty:ty + arr.shape[0], tx:tx + arr.shape[1]] = arr
            al = layer[..., 3:4].astype(np.float32) / 255 * a * (1 - m[..., None])
            frame = (frame * (1 - al) + layer[..., :3] * al).astype(np.uint8)
            blit(frame, pill, cx(pill), TOP + 4, a)
            blit(frame, qbox, cx(qbox), TOP + 70 - qpad - 12 * (1 - a), a)

        # ---- lists (steps / rules)
        for key, ticks, spr in (("steps", "s_ticks", steps), ("rules", "r_ticks", rules)):
            base, rows = spr
            t0, t1 = T[key]
            a = env(t, t0, t1)
            if a <= 0: continue
            by = TOP - 34
            blit(frame, base, cx(base), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for (row, rx, ry, icon), tt in zip(rows, T[ticks]):
                ra = env(t, tt, t1, fin=0.22) * a
                if ra <= 0: continue
                k = ease_out_back((t - tt) / 0.3)
                blit(frame, row, cx(base) + rx + 28 * (1 - min(1, k)), by + ry, ra)
                blit(frame, icon, cx(base) + rx, by + ry + 8, ra, max(0.01, k))

        # ---- glass card
        t0, t1 = T["glass1"]
        a = env(t, t0, t1, fin=0.4)
        if a > 0:
            gx, gy = (W - GLASS_W) // 2, int(TOP + 40 + 18 * (1 - ease((t - t0) / 0.4)))
            gh = g1m.shape[0]
            reg = frame[gy:gy + gh, gx:gx + GLASS_W].astype(np.float32)
            frost = cv2.GaussianBlur(reg, (0, 0), 20) * 0.12 + 255 * 0.86
            mm = g1m[..., None] * a
            frame[gy:gy + gh, gx:gx + GLASS_W] = (reg * (1 - mm) + frost * mm).astype(np.uint8)
            blit(frame, g1, gx, gy, a)

        # ---- sticky note
        t0, t1 = T["sticky"]
        a = env(t, t0, t1)
        if a > 0:
            blit(frame, sticky, cx(sticky), TOP + 10 - 20 * (1 - ease_out_back((t - t0) / 0.45)), a,
                 0.85 + 0.15 * ease_out_back((t - t0) / 0.45))

        # ---- week tracker (ticks fill in day by day)
        t0, t1 = T["week"]
        a = env(t, t0, t1)
        if a > 0:
            by = TOP - 30
            blit(frame, week, cx(week), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for (px, py), tt in zip(week_pos, week_t):
                if t >= tt:
                    k = ease_out_back((t - tt) / 0.25)
                    blit(frame, tick_small, cx(week) + px - 40, by + py - 40, a, max(0.01, k))

        # ---- save card
        t0, t1 = T["save"]
        a = env(t, t0, t1)
        if a > 0:
            by = TOP - 34
            blit(frame, save_base, cx(save_base), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for i, (row, rx, ry) in enumerate(save_rows):
                rt = t0 + 0.3 + 0.28 * i
                ra = env(t, rt, t1, fin=0.25) * a
                blit(frame, row, cx(save_base) + rx + 22 * (1 - ease((t - rt) / 0.3)), by + ry, ra)

        # ---- comment keyword card (last 3 s)
        t0, t1 = T["comment"]
        a = env(t, t0, t1 + 1, fout=0)
        if a > 0:
            blit(frame, comment, cx(comment), TOP - 40, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.4))

        # ---- animated stickers (lower right)
        t0, t1 = T["st_plate"]
        a = env(t, t0, t1, fin=0.25, fout=0.25)
        if a > 0:
            k = ease_out_back((t - t0) / 0.4)
            p = rot(ST["plate"], 6 * math.sin(t * 3))
            blit(frame, p, SX + 20, SY + 40 + 30 * (1 - min(1, k)), a, max(0.01, 0.6 + 0.4 * k))
            if t >= T["ty1"]:
                kb = ease_out_back((t - T["ty1"]) / 0.3)
                blit(frame, ST["b_ty"], BX, SY - 150, a, max(0.01, kb))
        t0, t1 = T["st_kid"]
        a = env(t, t0, t1, fin=0.25, fout=0.25)
        if a > 0:
            k = ease_out_back((t - t0) / 0.4)
            talking = T["tym"] <= t < T["tym"] + 1.4 and int(t * 8) % 2 == 0
            kid = ST["kid_t"] if talking else ST["kid_o"]
            bob = 4 * math.sin(t * 4)
            blit(frame, kid, SX, SY + bob + 30 * (1 - min(1, k)), a, max(0.01, 0.6 + 0.4 * k))
            ri = T["roti_in"]
            if ri - 0.2 <= t < ri + 0.45:            # roti flies in from the left onto the tray
                u = ease((t - ri + 0.2) / 0.55)
                rx = 1110 + (SX + 150 - 1110) * u          # from the right edge, never across the face
                ry = SY + 330 + (SY + 230 - (SY + 330)) * u - 90 * math.sin(math.pi * u)
                blit(frame, rot(ST["roti"], 360 * u), rx, ry, a)
            if t >= T["tym"]:
                kb = ease_out_back((t - T["tym"]) / 0.3)
                blit(frame, ST["b_tym"], BX - 10, SY - 160, a, max(0.01, kb))
                for j, (dx, dy) in enumerate(((110, 330), (350, -20), (360, 180), (120, 140))):
                    tw = 0.5 + 0.5 * math.sin(t * 7 + j * 1.7)
                    blit(frame, ST["spark"], SX + dx, SY + dy, a * tw, 0.6 + 0.5 * tw)
        t0, t1 = T["st_rep"]
        a = env(t, t0, t1, fin=0.3, fout=0.3)
        if a > 0:
            k = ease_out_back((t - t0) / 0.4)
            ang = -(t - t0) * 90
            r_ = rot(ST["rep"], ang)
            sc = max(0.01, 0.6 + 0.4 * k)
            blit(frame, r_, SX + 90 + (ST["rep"].width - r_.width) / 2, SY + 80 + (ST["rep"].height - r_.height) / 2, a, sc)
            blit(frame, ST["rep_txt"], SX + 90, SY + 80, a, sc)
        t0, t1 = T["st_kid2"]
        a = env(t, t0, t1, fin=0.25, fout=0.25)
        if a > 0:
            k = ease_out_back((t - t0) / 0.4)
            kid = ST["kid_t"] if (T["ty2"] <= t < T["ty2"] + 1.0 and int(t * 8) % 2 == 0) else ST["kid_h"]
            blit(frame, kid, SX, SY + 4 * math.sin(t * 4) + 30 * (1 - min(1, k)), a, max(0.01, 0.6 + 0.4 * k))
            if t >= T["ty2"]:
                kb = ease_out_back((t - T["ty2"]) / 0.3)
                blit(frame, ST["b_ty2"], BX, SY - 150, a, max(0.01, kb))
                for j, (dx, dy) in enumerate(((110, 330), (350, -20), (360, 180), (120, 140))):
                    tw = 0.5 + 0.5 * math.sin(t * 7 + j * 1.7)
                    blit(frame, ST["spark"], SX + dx, SY + dy, a * tw, 0.6 + 0.5 * tw)

        # ---- captions on a dark band, below the chin
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                k = ease_out_back((t - c0) / 0.16)
                al = 1.0 if c0 == 0 else min(1, (t - c0) / 0.08 + 0.25)
                blit(frame, spr, 520 - spr.width / 2, 1522 - spr.height / 2, al, 1.0 if c0 == 0 else 0.92 + 0.08 * k)
                break

        if only:
            Image.fromarray(frame).save(f"{OUT}_{fi / FPS:.2f}.png")
            if fi >= max(only): break
            continue
        enc.stdin.write(frame.tobytes())
        if fi % 300 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s")

if __name__ == "__main__":
    main()
