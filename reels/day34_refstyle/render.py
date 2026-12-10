"""Day 34 of 100 — body parts game, re-edited in a letterbox + B-roll style (reference-style edit).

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
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_d34r")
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
CUTS = [(0.0, 0.16), (2.24, 2.74), (6.16, 6.48), (9.30, 10.60), (11.98, 12.52), (13.72, 14.08), (15.62, 15.90),
        (17.93, 18.17)]
SRC_DUR = 23.05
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
    (0.22, 2.22, "Aaj playtime mein bachche ke saath body parts ka game khelo."),
    (2.78, 4.80, "Ek toy lo… “Naak kahan hai?”"),
    (4.86, 6.14, "Aur phir apni naak ko touch karo:"),
    (6.50, 9.28, "“Ye meri naak.” Aur phir uski naak ko touch karke bolo: “Ye tumhaari naak hai.”"),
    (10.62, 13.70, "Uske baad ruko aur bachche se poocho: “Aapki eyes kahan hain?”"),
    (14.10, 15.60, "Bachcha ishaara kare ya bachcha bole,"),
    (15.92, 17.25, "khush ho jao aur usko repeat karo:"),
    (17.42, 20.42, "“Haan! Ye tumhaari eyes hain.”"),
    (20.42, 23.05, "Aise 5 minute try karo, aur kal milte hain Day 35 mein ek common mistake ke saath."),
]
KEYWORDS = {"playtime", "body", "parts", "naak", "touch", "meri", "tumhaari", "ruko", "eyes", "ishaara", "bole",
            "khush", "repeat", "haan", "5", "minute", "35", "mistake"}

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
BAND_Y, BAND_H = 380, 900          # letterboxed video band (title above, end card below)
FACE_C = (456, 930)                # face centre in the 1080x1920 source scale
TITLE_Y = 318

def band_of(frame, z=1.0):
    """speaker crop for the band (face-centred), optional digital zoom"""
    cy = 905
    h = BAND_H / z; w = W / z
    x0 = FACE_C[0] - w * (FACE_C[0] / W); y0 = cy - h / 2
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(frame, M, (W, BAND_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

def build_title():
    f = F("pop_sb", 60)
    a, b = "Day 34: Body Parts ", "Game"
    w = int(f.getlength(a + b)) + 20
    im = Image.new("RGBA", (w, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((10, 45), a, font=f, fill=WHITE, anchor="lm")
    d.text((10 + f.getlength(a), 45), b, font=f, fill=YELLOW, anchor="lm")
    return im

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
    bw, bh = 1240, 1040
    rng = np.random.default_rng(seed)
    a = np.ones((bh, bw, 3), np.float32) * np.array(base, np.float32)
    a += rng.normal(0, 6, (bh, bw, 1)).astype(np.float32)
    a += cv2.GaussianBlur(rng.normal(0, 18, (bh, bw)).astype(np.float32), (0, 0), 40)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    for k in range(22):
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
    bw, bh = 1240, 1040
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    r = np.sqrt((xx - bw / 2) ** 2 + (yy - bh / 2) ** 2) / (bw * .7)
    a = np.array(c1, np.float32) * (1 - r[..., None]) + np.array(c2, np.float32) * r[..., None]
    a += np.random.default_rng(seed).normal(0, 4, (bh, bw, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed + 1)
    for _ in range(26):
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

# ------------------------------------------------------------------ main
def main():
    global SFX
    words = word_times()
    caps = chunk_captions(words)
    json.dump([(round(a, 2), round(b, 2), "".join(t for t, _ in s)) for a, b, s in caps],
              open(os.path.join(TMP, "captions.json"), "w"), indent=1, ensure_ascii=False)
    cap_spr = [build_ref_caption(s) for _, _, s in caps]
    N = o2n
    fw = lambda tok, after=0.0: N(find(words, tok, after))

    # B-roll scenes (output times): (start, end, kind)
    BR = [
        (fw("body") - 0.05, fw("khelo") + 0.35, "body"),
        (fw("toy") - 0.05, fw("naak") - 0.06, "toy"),
        (fw("naak") - 0.06, fw("aur") + 0.05, "nose"),
        (fw("ruko") - 0.05, fw("poocho", 10.6) - 0.04, "ruko"),
        (fw("poocho", 10.6) - 0.04, fw("bachcha", 13.0) - 0.04, "eyes"),
        (fw("bachcha", 13.0) - 0.04, fw("khush") - 0.04, "ishaara"),
        (fw("khush") - 0.04, fw("repeat") - 0.05, "khush"),
        (fw("5") - 0.08, fw("kal") - 0.04, "five"),
        (fw("35") - 0.35, OUT_DUR, "day35"),
    ]
    HAAN = fw("haan")
    ZOOMS = [(fw("apni") - 0.1, 0.3, fw("tumhaari") + 0.6, 0.4), (HAAN - 0.08, 0.25, HAAN + 1.2, 0.4)]
    END0 = OUT_DUR - 2.2

    title = build_title()
    BG = {"body": paper_bg(1), "toy": paper_bg(2), "nose": paper_bg(3), "ruko": flat_bg(4, (36, 120, 112), (12, 52, 50)),
          "eyes": paper_bg(5), "ishaara": paper_bg(6), "khush": flat_bg(7, (255, 205, 70), (230, 130, 40)),
          "five": flat_bg(8, (238, 104, 90), (150, 40, 40)), "day35": flat_bg(9, (52, 48, 70), (14, 12, 22))}
    CARD = {k: torn_card(560, 520, i) for i, k in enumerate(["body", "toy", "nose", "eyes"])}
    KW = {"body": keyword("BODY PARTS"), "toy": keyword("EK TOY LO"), "nose": keyword("NAAK KAHAN?"),
          "ruko": keyword("RUKO…", 140), "eyes": keyword("EYES KAHAN?"), "ishaara": keyword("ISHAARA YA BOLE", 100),
          "khush": keyword("KHUSH HO JAO!", 110, WHITE), "five": keyword("5 MINUTE", 140), "day35": keyword("DAY 35", 140)}
    SUB35 = keyword("ek common mistake", 64, WHITE)
    HERO = {"body": big("f_child", 380), "toy": big("f_teddy_bear", 420)}
    A_NOSE, A_EYES, A_HOUR = big_anim("1f443", 400), big_anim("1f440", 420), big_anim("23f3", 380)
    A_ALARM, A_WARN, A_STAR, A_PARTY = big_anim("23f0", 380), big_anim("26a0_fe0f", 320), big_anim("1f929", 360), big_anim("1f389", 240)
    A_POINT, A_CLAP = big_anim("1f449", 300), big_anim("1f44f", 220)
    BALLOON = big("f_speech_balloon", 300)
    CHIPS = [label_chip("naak", TEAL), label_chip("aankh", (75, 115, 175)), label_chip("kaan", CORAL)]
    CUR = cursor_icon()

    lib, gain = sfx_library()
    events = [(s, "whoosh") for s, _, _ in BR] + [(s + 0.18, "pop") for s, _, _ in BR]
    events += [(s - 0.12, "swish") for s, _, _, _ in ZOOMS] + [(HAAN, "sparkle"), (END0 + 0.9, "tick"), (END0 + 0.95, "ding")]
    events += [(BR[3][0] + 0.1 + 0.3 * i, "tick") for i in range(3)] + [(BR[6][0] + 0.05, "clap"), (BR[7][0] + 0.1, "ring")]
    SFX = (lib, gain)
    audio = build_audio(events)
    # music bed under the voice
    with wave.open(audio) as wf:
        mix = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    mix = np.clip(mix + music_bed(len(mix) / SR)[:len(mix)] * 0.055, -0.98, 0.98)
    with wave.open(audio, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())

    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR)
    segs = [(a, c) for a, c in zip(b[0::2], b[1::2]) if c - a > 1e-3]
    fc = [f"[0:v]trim={a}:{c},setpts=PTS-STARTPTS[v{i}]" for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,scale=1080:1920:flags=lanczos,"
              "unsharp=5:5:0.45,colorbalance=rs=0.025:gs=0.008:bs=-0.025:rm=0.02:bm=-0.02,eq=contrast=1.05:saturation=1.05:gamma=1.03,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264",
                            "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "17",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    only = [int(float(x) * FPS) for x in os.environ.get("ONLY", "").split(",") if x]
    avatar = None

    def zoom_at(t):
        z = 1.0 + 0.05 * (t / OUT_DUR)                       # slow continuous push-in
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1.06 + 0.06 * v)
        return z

    def kb(bg, u):            # Ken Burns crop of a 1240x1040 backdrop into the band
        z = 1.0 + 0.06 * u
        cw, ch = 1240 / z, 1040 / z
        x0, y0 = (1240 - cw) / 2 + 20 * u, (1040 - ch) / 2
        M = np.float32([[W / cw, 0, -x0 * W / cw], [0, BAND_H / ch, -y0 * BAND_H / ch]])
        return cv2.warpAffine(bg, M, (W, BAND_H), flags=cv2.INTER_LINEAR)

    def ab(img, spr, x, y, a=1.0, sc=1.0):   # blit into a band-sized array
        if a <= 0.003: return
        if abs(sc - 1) > 1e-3:
            nw, nh = max(1, int(spr.width * sc)), max(1, int(spr.height * sc)); x += (spr.width - nw) / 2; y += (spr.height - nh) / 2
            spr = spr.resize((nw, nh), Image.BILINEAR)
        s = np.asarray(spr); x, y = int(round(x)), int(round(y))
        x0, y0, x1, y1 = max(0, x), max(0, y), min(img.shape[1], x + s.shape[1]), min(img.shape[0], y + s.shape[0])
        if x1 <= x0 or y1 <= y0: return
        p = s[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32); al = p[..., 3:4] / 255 * a
        img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - al) + p[..., :3] * al).astype(np.uint8)

    def scene(kind, t, t0, t1):
        u = (t - t0) / max(0.1, t1 - t0)
        img = kb(BG[kind], u).copy()
        pin = lambda d=0.0, dur=0.32: max(0.01, 0.55 + 0.45 * ease_out_back((t - t0 - d) / dur))
        cxb = W / 2; bob = 6 * math.sin(t * 5)
        if kind in CARD:
            c = CARD[kind]; ab(img, c.rotate(-3 + 2 * (kind == "toy"), resample=Image.BICUBIC, expand=True), cxb - 330, 90, 1, pin())
        if kind == "body":
            ab(img, HERO["body"], cxb - 190, 170 + bob, 1, pin(0.05))
            for i, ch in enumerate(CHIPS):
                if t >= t0 + 0.25 + 0.2 * i:
                    ab(img, ch, [130, 760, 150][i], [170, 260, 470][i], 1, pin(0.25 + 0.2 * i, 0.25))
        elif kind == "toy":
            ab(img, HERO["toy"], cxb - 210, 140 + bob, 1, pin(0.05))
        elif kind == "nose":
            ab(img, anim_at(A_NOSE, t, t0), cxb - 200, 130, 1, pin(0.05))
        elif kind == "ruko":
            ab(img, anim_at(A_HOUR, t, t0), cxb - 190, 120, 1, pin(0.05))
        elif kind == "eyes":
            ab(img, anim_at(A_EYES, t, t0), cxb - 210, 120, 1, pin(0.05))
        elif kind == "ishaara":
            ab(img, anim_at(A_POINT, t, t0), 150, 190 + bob, 1, pin(0.0))
            ab(img, BALLOON, 500, 250 - bob, 1, pin(0.3))
        elif kind == "khush":
            ab(img, anim_at(A_STAR, t, t0), cxb - 180, 110, 1, pin(0.0))
            ab(img, anim_at(A_PARTY, t, t0), 80, 300, 1, pin(0.15))
            ab(img, anim_at(A_CLAP, t, t0), 780, 330, 1, pin(0.25))
        elif kind == "five":
            ab(img, anim_at(A_ALARM, t, t0), cxb - 190, 120 + 4 * math.sin(t * 30) * (u < 0.5), 1, pin(0.0))
        elif kind == "day35":
            ab(img, anim_at(A_WARN, t, t0), cxb - 160, 110, 1, pin(0.0))
            if t >= t0 + 0.6: ab(img, SUB35, cxb - SUB35.width / 2, 610, 1, pin(0.6))
        k = KW[kind]; ky = 560 if kind != "day35" else 430
        if t >= t0 + 0.12: ab(img, k, cxb - k.width / 2, ky, 1, pin(0.12, 0.3))
        return img

    for fi in range(NFRAMES):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        if only and fi not in only: continue
        t = fi / FPS
        src = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if avatar is None:
            cx_, cy_ = FACE_C; avatar = Image.fromarray(np.ascontiguousarray(src[cy_ - 300:cy_ + 180, cx_ - 240:cx_ + 240]))
        frame = np.zeros((H, W, 3), np.uint8); frame[:] = (6, 6, 6)
        cur = next(((s, e, k) for s, e, k in BR if s <= t < e), None)
        if cur:
            band = scene(cur[2], t, cur[0], cur[1])
            ab(band, pip_of(src), W - 300, 14, 1)
        else:
            band = band_of(src, zoom_at(t))
        frame[BAND_Y:BAND_Y + BAND_H] = band
        blit(frame, title, (W - title.width) / 2, TITLE_Y - title.height / 2)
        # captions: small, white, bottom of the band
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                blit(frame, spr, (W - spr.width) / 2, BAND_Y + BAND_H - 135, 1.0, 1.0 if c0 <= 0.01 else 0.93 + 0.07 * ease_out_back((t - c0) / 0.14))
                break
        # end: follow card under the band (speaker stays visible above)
        if t >= END0:
            u = t - END0; st = 1 if u >= 0.95 else 0
            card = follow_card(avatar, st)
            blit(frame, card, (W - card.width) / 2, BAND_Y + BAND_H + 6 + 30 * (1 - ease(u / 0.35)), min(1, u / 0.3), 0.9 + 0.1 * ease_out_back(u / 0.4))
            if 0.4 <= u <= 1.6:
                p = ease((u - 0.4) / 0.5); cxp = W / 2 + 160 - 140 * p; cyp = BAND_Y + BAND_H + 300 - 70 * p
                blit(frame, CUR, cxp, cyp, 1.0, 0.85 if 0.9 <= u <= 1.0 else 1.0)
        if only:
            Image.fromarray(frame).save(f"{OUT}_{fi / FPS:.2f}.png")
            if fi >= max(only): break
            continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s", "broll", [(round(s, 2), round(e, 2), k) for s, e, k in BR])

if __name__ == "__main__":
    main()
