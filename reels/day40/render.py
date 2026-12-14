"""Day 40 of 100 — "Ishaara + Word": don't hand things over silently; name them ("Biscuit! Ye lo biscuit."). 3D playroom B-roll in the style of the 3D kids reference reels (drawn in code + free Fluent 3D emoji).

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
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_d40")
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
CUTS = [(12.62, 12.92), (14.80, 15.18)]
SRC_DUR = 24.44
SHIFT = 220                 # speaker frame moved down so the title never touches her face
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
    (0.08, 4.16, "Aaj Day 40. Bachcha kisi cheez ki taraf dekhta hai, aur hum bina bole usko wo cheez de dete hain."),
    (4.42, 6.16, "Ye hamari sabse badi galti hai."),
    (6.38, 8.30, "Ishaare ke saath mein bachche se wo cheez bulwao."),
    (8.40, 10.40, "Agar bachcha nahi bolta, toh aap khud bolo."),
    (10.68, 12.52, "Agar wo biscuit ki taraf ishaara kar raha hai, toh bolo:"),
    (13.02, 13.58, "“Biscuit.”"),
    (14.02, 14.70, "“Ye lo biscuit.”"),
    (15.28, 19.70, "Ishaara aur uske saath mein word jab add karte ho, toh bachche ko samajh aata hai"),
    (20.04, 21.26, "ki is cheez ka ye naam hai."),
    (21.42, 24.42, "Toh usse bachche ki vocabulary enhance hoti hai, aur bachcha speech mein seekhta hai."),
]
KEYWORDS = {"bina", "bole", "galti", "ishaare", "ishaara", "bulwao", "khud", "bolo", "biscuit", "word", "samajh", "naam",
            "vocabulary", "speech"}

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
            is_hl = key in KEYWORDS and hl < 2 and True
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
FACE_C = (540, 820)                # face centre in the 1080x1920 source scale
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
    a, b = "Day 40: ", "Ishaara + Word"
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


# ------------------------------------------------------------------ Day 37: soft 3D playroom backdrop (look of the 3D kids reels)
def playroom_bg(seed, wall=((255, 222, 214), (206, 226, 255)), floor=(226, 170, 118)):
    """pastel kids' room: gradient wall, rainbow, window, shelf with 3D toys, wooden floor + play mat; softly blurred"""
    bw, bh = BG_W, BG_H
    yy = np.linspace(0, 1, bh)[:, None, None]
    a = np.array(wall[0], np.float32) * (1 - yy) + np.array(wall[1], np.float32) * yy
    a = np.repeat(a, bw, 1)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    # window with sky
    wx, wy = 760, 300
    d.rounded_rectangle([wx, wy, wx + 380, wy + 460], 24, fill=(255, 255, 255, 255))
    d.rounded_rectangle([wx + 22, wy + 22, wx + 358, wy + 438], 14, fill=(170, 215, 250, 255))
    d.ellipse([wx + 60, wy + 260, wx + 220, wy + 330], fill=(255, 255, 255, 255)); d.ellipse([wx + 140, wy + 240, wx + 300, wy + 320], fill=(255, 255, 255, 255))
    d.line([(wx + 190, wy + 22), (wx + 190, wy + 438)], fill=(255, 255, 255, 255), width=14)
    rb = Image.open(os.path.join(AD, "ms_rainbow_3d.png")).convert("RGBA").resize((460, 460), Image.LANCZOS)
    im.alpha_composite(rb, (60, 260))
    # shelf with toys
    sy = 1060
    d.rounded_rectangle([40, sy, 700, sy + 34], 10, fill=(240, 236, 228, 255))
    for name, x, sz in (("ms_teddy_bear_3d", 90, 220), ("ms_potted_plant_3d", 350, 190)):
        t_ = Image.open(os.path.join(AD, name + ".png")).convert("RGBA").resize((sz, sz), Image.LANCZOS)
        im.alpha_composite(t_, (x, sy - sz + 18))
    for k, col in enumerate([(255, 120, 110), (120, 190, 255), (255, 210, 90)]):
        d.rounded_rectangle([560 + k * 40, sy - 150, 592 + k * 40, sy], 6, fill=col + (255,))
    # floor + play mat
    fy = 1420
    d.rectangle([0, fy, bw, bh], fill=floor + (255,))
    for k in range(9): d.line([(0, fy + 40 + k * 90), (bw, fy + 40 + k * 90)], fill=(205, 150, 100, 255), width=4)
    cols = [(255, 120, 110), (120, 190, 255), (255, 210, 90), (140, 210, 140), (200, 150, 230)]
    for i in range(7):
        for j in range(3):
            x0, y0 = 90 + i * 150, fy + 230 + j * 150
            d.rounded_rectangle([x0, y0, x0 + 144, y0 + 144], 18, fill=cols[(i + j) % 5] + (255,))
    arr = np.asarray(im.convert("RGB")).astype(np.float32)
    arr = cv2.GaussianBlur(arr, (0, 0), 9)                       # depth of field: heroes stay sharp
    arr += rng.normal(0, 2.5, arr.shape[:2])[..., None]
    return np.clip(arr, 0, 255).astype(np.uint8)

def bi_label(en, hi, col=YELLOW):
    """reference-style bilingual label: big English line + Hindi line on a white rounded card"""
    fe, fh = F("pop_xb", 92), F("baloo", 62)
    while fe.getlength(en) > 880: fe = F("pop_xb", fe.size - 4)
    while fh.getlength(hi) > 880: fh = F("baloo", fh.size - 2)
    w = int(max(fe.getlength(en), fh.getlength(hi))) + 90; h = fe.size + fh.size + 70
    im = rounded((w, h), 40, (255, 255, 255, 245), outline=INK + (255,), width=6); d = ImageDraw.Draw(im)
    d.text((w / 2, 26 + fe.size / 2), en, font=fe, fill=INK, anchor="mm")
    d.text((w / 2, 36 + fe.size + fh.size / 2), hi, font=fh, fill=(229, 70, 50) if col == YELLOW else col, anchor="mm")
    return with_shadow(im, blur=14, off=(0, 9), op=140, pad=26)[0]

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
    t2 = "aur main aapko 10 aur tips DM karungi"
    d.text((cw // 2, 146), t2, font=fit("pop_sb", [t2], cw - 80, 36), fill=(70, 55, 15), anchor="mm")
    sf = F("pop_xb", 34); st = "Kal Day 38: dinner tip"
    pw = int(sf.getlength(st)) + 80
    d.rounded_rectangle([(cw - pw) // 2, 200, (cw + pw) // 2, 268], 34, fill=INK)
    d.text((cw // 2, 234), st, font=sf, fill=WHITE, anchor="mm")
    return with_shadow(card, op=130)[0]



# ------------------------------------------------------------------ Day 40: 3D playroom scenes (reference style), free assets only
def jar_with_cookies(size=330):
    """3D jar with 3D cookies stacked inside (Fluent 3D)"""
    jar = big("ms_jar_3d", size); ck = big("ms_cookie_3d", int(size * 0.34))
    out = Image.new("RGBA", jar.size, (0, 0, 0, 0))
    for x, y in ((0.27, 0.52), (0.45, 0.58), (0.36, 0.40), (0.52, 0.44)):
        out.alpha_composite(ck, (int(size * x), int(size * y)))
    j = jar.copy(); j.putalpha(j.split()[3].point(lambda v: int(v * 0.78)))
    out.alpha_composite(j)
    return out

def tint_red(img, k):
    if k <= 0: return img
    return np.clip(img.astype(np.float32) * (1 - 0.22 * k) + np.array([210, 40, 40], np.float32) * 0.22 * k, 0, 255).astype(np.uint8)

def eq_chip(icon, text, fill):
    """formula tile: 3D icon on top, word below"""
    f = F("pop_xb", 44); w = max(250, int(f.getlength(text)) + 60); h = 290
    im = rounded((w, h), 36, fill + (255,), outline=INK + (255,), width=5)
    im.alpha_composite(icon.resize((170, 170), Image.LANCZOS), ((w - 170) // 2, 18))
    ImageDraw.Draw(im).text((w / 2, 236), text, font=f, fill=INK, anchor="mm")
    return with_shadow(im, blur=12, off=(0, 8), op=130, pad=22)[0]

def sym(ch, col=INK, size=120):
    f = F("pop_xb", size); im = Image.new("RGBA", (size, int(size * 1.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((size / 2, size * 0.65), ch, font=f, fill=col, anchor="mm", stroke_width=6, stroke_fill=WHITE)
    return im


def main():
    global SFX
    words = word_times()
    caps = chunk_captions(words)
    json.dump([(round(a, 2), round(b, 2), "".join(t for t, _ in s)) for a, b, s in caps],
              open(os.path.join(HERE, "captions_timing.json"), "w"), indent=1, ensure_ascii=False)
    cap_spr = [build_ref_caption(s) for _, _, s in caps]
    N = o2n
    fw = lambda tok, after=0.0: N(find(words, tok, after))
    END0 = OUT_DUR - 1.7

    BR = [
        (fw("bachcha") - 0.1, fw("bina", 2.0) - 0.05, "dekhta"),
        (fw("bina", 2.0) - 0.05, N(6.22), "galti"),
        (fw("agar", 10.6) - 0.1, N(14.78), "biscuit"),
        (fw("ishaara", 15.2) - 0.1, N(19.80), "formula"),
        (fw("vocabulary", 21.4) - 0.2, END0 - 0.05, "vocab"),
    ]
    T_GALTI = fw("ye", 4.4); T_B1 = fw("biscuit", 12.9); T_B2 = fw("ye", 13.9)
    T_F_WORD, T_F_SAMAJH = fw("word", 15.5), fw("samajh", 17.0)
    T_ISH, T_KHUD, T_NAAM = fw("ishaare", 6.3), fw("khud", 8.5), fw("naam", 20.0)
    ZOOMS = [(T_ISH - 0.05, 0.3, N(8.3), 0.25), (T_KHUD - 0.15, 0.25, BR[2][0] - 0.1, 0.25), (N(19.9), 0.3, BR[4][0] - 0.1, 0.25)]
    ANCHOR = (540, 860)

    title = build_title()
    BGS = {k: playroom_bg(40 + i, *([((255, 226, 200), (255, 240, 226))] if k in ("galti", "formula") else []))
           for i, k in enumerate(["dekhta", "galti", "biscuit", "formula", "vocab"])}
    LB = {"dekhta": bi_label("Biscuit chahiye!", "बच्चा देखता है… इशारा करता है"),
          "galti_a": bi_label("Bina bole de diya", "बिना बोले दे दिया"), "galti": bi_label("Sabse Badi Galti!", "सबसे बड़ी गलती!", CORAL),
          "biscuit_a": bi_label("Ishaara kiya? Naam bolo!", "इशारा = बोलने का मौका"), "biscuit": bi_label("“Biscuit!”", "बिस्किट!"),
          "biscuit2": bi_label("“Ye lo biscuit.”", "ये लो बिस्किट"),
          "formula": bi_label("Ishaara + Word", "इशारा + शब्द = समझ"), "vocab": bi_label("Vocabulary Badhti Hai", "शब्द भंडार बढ़ता है")}
    KID, MOM = big("ms_child_3d", 400), big("ms_woman_3d", 390)
    JAR = jar_with_cookies(330); COOKIE = a3d("a_cookie", 190); COOKIE_S = a3d("a_cookie", 150)
    A_PT_UP, A_PT_R, A_ZIP, A_CROSS = a3d("a_point_up_b", 200), a3d("a_point_right", 190), a3d("a_zipper", 190), a3d("a_cross", 170)
    A_SPEAK, A_THINK, A_STAR, A_CLAP = a3d("a_speaking_head2", 210), a3d("a_think", 190), a3d("a_star", 200), a3d("a_clap", 190)
    A_SPARK, A_BOOKS, A_BULB, A_CHILD, A_PHONE = a3d("a_sparkles", 170), a3d("a_books", 240), a3d("a_bulb", 170), a3d("a_child", 300), a3d("a_phone", 150)
    A_GRIN = a3d("a_grin", 180); A_CROSS_B = at(a3d("a_cross", 240), 0, 0)
    CH_B = word_chip("BISCUIT!", YELLOW, size=76)
    EQ = [eq_chip(at(a3d("a_point_up", 256), 0, 0), "Ishaara", (255, 236, 200)), eq_chip(big("ms_speaking_3d", 256), "Word", (205, 235, 255)),
          eq_chip(at(a3d("a_bulb", 256), 0, 0), "Samajh!", (200, 240, 210))]
    PLUS, EQS = sym("+"), sym("=")
    S_PT, S_SPEAK, S_COOKIE, S_BULB, S_HEART, S_THINK = (a3d("a_point_up", 170, 8), a3d("a_speaking_head2", 180, 8), a3d("a_cookie", 170, 8),
                                                         a3d("a_bulb", 170, 8), a3d("a_hearts_face", 170, 8), a3d("a_think", 170, 8))
    CUR = cursor_icon()

    lib, gain = sfx_library()
    events = [(s, "whoosh") for s, _, _ in BR] + [(s + 0.14, "pop") for s, _, _ in BR]
    events += [(s - 0.12, "swish") for s, _, _, _ in ZOOMS]
    events += [(T_GALTI, "boop"), (T_GALTI + 0.05, "thunk"), (T_B1, "ding"), (T_B2, "pop"), (T_B2 + 0.25, "clap"),
               (BR[3][0] + 0.1, "pop"), (T_F_WORD, "pop"), (T_F_SAMAJH, "sparkle"), (BR[4][0] + 0.2, "chime"),
               (T_ISH, "pop"), (T_KHUD, "pop"), (END0 + 0.9, "tick"), (END0 + 0.95, "ding")]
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
              f"crop=1080:{1920 - SHIFT}:0:0,pad=1080:1920:0:{SHIFT}:color=0x060606,"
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

    HY = 690
    def popin(t, d0, dur=0.3): return max(0.01, 0.55 + 0.45 * ease_out_back((t - d0) / dur))
    def scene(kind, t, t0, t1):
        u = (t - t0) / max(0.1, t1 - t0)
        img = kb(BGS[kind], u).copy()
        pin = lambda d=0.0, dur=0.32: popin(t, t0 + d, dur)
        bob = 6 * math.sin(t * 5)
        lab, lt = kind, t0 + 0.12
        if kind == "dekhta":
            blit(img, KID, 40, HY + 10 + bob, 1, pin(0.0))
            blit(img, JAR, 650, HY + 60, 1, pin(0.15))
            blit(img, at(A_PT_UP, t, t0), 420, HY + 120, 1, pin(0.3))
            blit(img, at(A_THINK, t, t0), 300, HY - 190, 1, pin(0.45))
        elif kind == "galti":
            k = min(1.0, max(0.0, (t - T_GALTI) / 0.2)) * (0.6 + 0.4 * math.sin((t - T_GALTI) * 9) ** 2 if t >= T_GALTI else 0)
            blit(img, MOM, 20, HY + 20, 1, pin(0.0))
            blit(img, KID, 650, HY + 90 + bob, 1, pin(0.1) * 0.85)
            blit(img, at(A_ZIP, t, t0), 250, HY - 170, 1, pin(0.2))
            p = ease(min(1, (t - t0 - 0.3) / 0.8)) if t > t0 + 0.3 else 0
            blit(img, at(COOKIE_S, t, t0), 330 + 330 * p, HY + 250 - 150 * math.sin(math.pi * p), 1, pin(0.3))
            if t >= T_GALTI:
                lab, lt = "galti", T_GALTI
                img = tint_red(img, 0.6 * min(1, (t - T_GALTI) / 0.15))
                blit(img, A_CROSS_B, 420, HY - 210, 1, popin(t, T_GALTI))
            else:
                lab = "galti_a"
        elif kind == "biscuit":
            blit(img, KID, 20, HY + 20 + bob, 1, pin(0.0))
            blit(img, JAR, 680, HY + 60, 1, pin(0.1))
            if t < T_B1:
                lab = "biscuit_a"
                blit(img, at(A_PT_R, t, t0), 440, HY + 150, 1, pin(0.3))
            else:
                lab, lt = ("biscuit", T_B1) if t < T_B2 else ("biscuit2", T_B2)
                blit(img, at(A_SPEAK, t, T_B1), 400, HY - 200, 1, popin(t, T_B1))
                blit(img, CH_B, 380, HY + 60, 1, popin(t, T_B1 + 0.05))
                if t >= T_B2:
                    p = ease(min(1, (t - T_B2) / 0.45))
                    blit(img, at(COOKIE, t, T_B2), 720 - 380 * p, HY + 120 + 190 * p - 200 * math.sin(math.pi * p), 1, 1)
                    if p >= 1: blit(img, at(A_STAR, t, T_B2 + 0.45), 700, HY + 200, 1, popin(t, T_B2 + 0.45))
        elif kind == "formula":
            xs = [40, 400, 760]
            blit(img, EQ[0], xs[0] - 22, HY + 80, 1, pin(0.1))
            if t >= T_F_WORD:
                blit(img, PLUS, 318, HY + 170, 1, popin(t, T_F_WORD)); blit(img, EQ[1], xs[1] - 22, HY + 80, 1, popin(t, T_F_WORD + 0.05))
            if t >= T_F_SAMAJH:
                blit(img, EQS, 678, HY + 170, 1, popin(t, T_F_SAMAJH)); blit(img, EQ[2], xs[2] - 22, HY + 80, 1, popin(t, T_F_SAMAJH + 0.05))
                blit(img, at(A_SPARK, t, T_F_SAMAJH), 860, HY - 30, 1, popin(t, T_F_SAMAJH + 0.15))
        elif kind == "vocab":
            blit(img, at(A_CHILD, t, t0), 80, HY + 90 + bob, 1, pin(0.0))
            blit(img, at(A_BOOKS, t, t0), 560, HY + 60, 1, pin(0.15))
            blit(img, at(A_STAR, t, t0), 760, HY + 280, 1, pin(0.3))
        k = LB[lab]
        if t >= lt: blit(img, k, W / 2 - k.width / 2, 1110, 1, popin(t, lt, 0.3))
        return img

    def overlays(frame, t):
        # stickers stay right of her face (face x ~400-700)
        if 0 <= t < BR[0][0]:
            blit(frame, at(S_COOKIE, t, 0), 820, 640, 1, popin(t, 0.1))
        if BR[1][1] <= t < BR[2][0]:
            if t >= T_ISH: blit(frame, at(S_PT, t, T_ISH), 830, 620, 1, popin(t, T_ISH))
            if t >= T_KHUD: blit(frame, at(S_SPEAK, t, T_KHUD), 820, 830, 1, popin(t, T_KHUD))
        if BR[3][1] <= t < BR[4][0]:
            blit(frame, at(S_BULB, t, BR[3][1]), 830, 640, 1, popin(t, BR[3][1]))
            if t >= T_NAAM: blit(frame, at(S_COOKIE, t, T_NAAM), 820, 840, 1, popin(t, T_NAAM))
        if BR[4][1] <= t < END0:
            blit(frame, at(S_HEART, t, BR[4][1]), 830, 640, 1, popin(t, BR[4][1]))

    for fi in range(NFRAMES):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        if only and fi not in only: continue
        t = fi / FPS
        src = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        row = cv2.GaussianBlur(src[SHIFT + 2:SHIFT + 10].astype(np.float32).mean(0)[None], (0, 0), 25)[0]
        src[:SHIFT + 2] = row.astype(np.uint8)[None]
        fe = np.linspace(0, 1, 40, dtype=np.float32)[:, None, None]
        src[SHIFT + 2:SHIFT + 42] = (row[None] * (1 - fe) + src[SHIFT + 2:SHIFT + 42] * fe).astype(np.uint8)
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
