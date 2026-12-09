"""Day 34 of 100 — Playtime: body parts game ("Naak kahan hai?").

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
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_d34")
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

# ------------------------------------------------------------------ main
SX, SY = 760, 1030          # sticker area: right of the face, above captions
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
        q=(0.0, N(2.70)),
        st1=(N(2.78), N(4.82)), st2=(N(4.86), N(10.58)), st3=(N(10.62), N(15.88)), st4=(N(15.92), N(18.15)),
        save=(N(18.18), N(20.40)),
        comment=(N(20.42), OUT_DUR),
        naak1=fw("naak"), meri=fw("meri"), uski=fw("uski"), tum1=fw("tumhaari"),
        ruko=fw("ruko"), eyes=fw("eyes"), ish=fw("ishaara"), bole=fw("bole"),
        khush=fw("khush"), rep=fw("repeat"), haan=fw("haan"), five=fw("5"), kal=fw("kal", 20.4),
    )
    ZMAX = 1.085
    ZOOMS = [(T["naak1"] - 0.08, 0.3, T["naak1"] + 0.9, 0.4),
             (T["ruko"] - 0.08, 0.3, T["ruko"] + 0.75, 0.4),
             (T["haan"] - 0.06, 0.25, N(18.15), 0.4),
             (T["kal"] - 0.08, 0.3, T["kal"] + 1.0, 0.4)]
    ANCHOR = (470, 1150)

    def zoom_at(t):
        z = 1.0 + 0.04 * ease(t / 2.6) * (1 - ease((t - 2.6) / 0.5))   # slow digital push-in on the hook
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1 + (ZMAX - 1) * v)
        return z

    pill, bar, hook, hpad = build_hook()
    behind = build_behind_title()
    steps = {
        "st1": build_step(1, "Poocho: *“Naak kahan hai?”*", "Ek body part se game shuru"),
        "st2": build_step(2, "*Apni* naak, phir *uski* naak", "“Ye meri naak… *ye tumhaari naak*”"),
        "st3": build_step(3, "*Ruko*… phir poocho", "“Aapki *eyes* kahan hain?”"),
        "st4": build_step(4, "*Khush ho jao* + repeat", "“Haan! Ye tumhaari *eyes* hain.”"),
    }
    save_base, save_rows = build_save()
    comment = build_comment()

    # downloaded animated emoji (Noto) + 3D emoji (Fluent)
    A = lambda c, s=250: load_anim(c, s)
    NOSE, POINTUP, POINTR, HOUR, EYES = A("1f443"), A("261d_fe0f", 220), A("1f449", 210), A("23f3", 220), A("1f440", 250)
    STAR, CLAP, PARTY, ALARM, WARN, SPARK = A("1f929", 210), A("1f44f", 200), A("1f389", 230), A("23f0", 220), A("26a0_fe0f", 200), A("2728", 150)
    TEDDY, CHILD = load_png("f_teddy_bear", 210), load_png("f_child", 190)
    TALK = load_png("f_speech_balloon", 120, 0)
    B_NAAK = bubble("Naak kahan hai?", size=42)
    B_EYES = bubble("Eyes kahan hain?", size=42)
    B_RUKO = bubble("ruko… 3-2-1", fill=YELLOW, size=40)
    C_ISH = chip("Ishaara", TEAL, icon=icon_tick(80, GREEN)); C_BOL = chip("Bole", (75, 115, 175), icon=icon_tick(80, GREEN))
    C_FIVE = chip("5 min roz", CORAL, size=40)
    C_MEri = chip("meri naak", INK, YELLOW, 34); C_TUM = chip("tumhaari naak", INK, YELLOW, 34)

    lib, gain = sfx_library()
    events = [(T[k][0], "pop") for k in ("st1", "st2", "st3", "st4", "save")]
    events += [(T["comment"][0], "swish"), (0.35, "sparkle"),
               (T["naak1"] - 0.25, "boop"), (T["meri"], "pop"), (T["uski"], "swish"), (T["tum1"], "pop"),
               (T["ruko"] + 0.1, "tick"), (T["ruko"] + 0.45, "tick"), (T["ruko"] + 0.8, "tick"),
               (T["eyes"], "chime"), (T["ish"], "pop"), (T["bole"], "pop"),
               (T["khush"], "clap"), (T["haan"], "sparkle"), (T["haan"] + 0.05, "chime"),
               (T["five"], "ring"), (T["kal"] + 0.3, "boop")]
    events += [(T["save"][0] + 0.3 + 0.22 * i, "ding") for i in range(4)]
    events += [(s - 0.14, "whoosh") for s, _, _, _ in ZOOMS]
    SFX = (lib, gain)
    audio = build_audio(events)
    person_mask = make_segmenter()

    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR)
    segs = [(a, c) for a, c in zip(b[0::2], b[1::2]) if c - a > 1e-3]
    fc = [f"[0:v]trim={a}:{c},setpts=PTS-STARTPTS[v{i}]" for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,scale=1080:1920:flags=lanczos,"
              "unsharp=5:5:0.45,colorbalance=rs=0.025:gs=0.008:bs=-0.025:rm=0.02:bm=-0.02,eq=contrast=1.04:saturation=1.05:gamma=1.03,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264",
                            "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "17",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    only = [int(float(x) * FPS) for x in os.environ.get("ONLY", "").split(",") if x]
    cx = lambda spr: (W - spr.width) / 2
    pop_in = lambda t, t0, d=0.35: max(0.01, 0.6 + 0.4 * ease_out_back((t - t0) / d))
    def on(t, t0, t1, fin=0.2, fout=0.2): return env(t, t0, t1, fin, fout)
    def sb(frame, spr, x, y, a=1.0, sc=1.0):
        x = max(690, min(x, W + 26 - spr.width))      # visible art stays x<=~1050 and right of the face
        blit(frame, spr, x, y, a, sc)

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

        # ---- hook (visible from frame 1): DAY 34 behind the head + headline box
        q0, q1 = T["q"]
        a = env(t, q0, q1, fin=0, fout=0.25)
        if a > 0:
            m = person_mask(frame)
            layer = np.zeros((H, W, 4), np.uint8)
            arr = np.asarray(behind); tx, ty = min(W - behind.width, 590), 560
            layer[ty:ty + arr.shape[0], tx:tx + arr.shape[1]] = arr
            al = layer[..., 3:4].astype(np.float32) / 255 * a * (1 - m[..., None])
            frame = (frame * (1 - al) + layer[..., :3] * al).astype(np.uint8)
            blit(frame, pill, cx(pill), TOP + 2, a)
            blit(frame, bar, cx(bar), TOP + 70, a)
            blit(frame, hook, cx(hook), TOP + 92 - hpad, a)
            sb(frame, TEDDY, SX + 60, SY + 150 + 8 * math.sin(t * 5), a, pop_in(t, 0.15))
            sb(frame, CHILD, SX - 10, SY + 10 + 8 * math.sin(t * 5 + 1.5), a, pop_in(t, 0.35))
            sb(frame, anim_at(SPARK, t, 0), SX + 170, SY - 40, a * min(1, t / 0.3))

        for key, spr in steps.items():
            t0, t1 = T[key]
            a = env(t, t0, t1, fin=0.25, fout=0.2)
            if a <= 0: continue
            k = ease_out_back((t - t0) / 0.4)
            blit(frame, spr, cx(spr) - 60 * (1 - min(1, k)), TOP - 30, a, 0.94 + 0.06 * min(1, k))

        t0, t1 = T["save"]; a = env(t, t0, t1, 0.25, 0.2)
        if a > 0:
            by = TOP - 34
            blit(frame, save_base, cx(save_base), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for i, (row, rx, ry) in enumerate(save_rows):
                rt = t0 + 0.3 + 0.22 * i
                ra = env(t, rt, t1, fin=0.2, fout=0.2) * a
                blit(frame, row, cx(save_base) + rx + 22 * (1 - ease((t - rt) / 0.3)), by + ry, ra)

        t0, t1 = T["comment"]; a = env(t, t0, t1 + 1, 0.3, 0)
        if a > 0:
            blit(frame, comment, cx(comment), TOP - 40, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.4))

        # ---- animated stickers (right of the face)
        t0, t1 = T["st1"]; a = on(t, t0 - 0.1, t1)
        if a > 0:
            sb(frame, anim_at(NOSE, t, t0), SX + 20, SY + 40, a, pop_in(t, t0))
            if t >= T["naak1"] - 0.3: sb(frame, B_NAAK, SX - 80, SY - 80, a, pop_in(t, T["naak1"] - 0.3, 0.3))
        t0, t1 = T["st2"]; a = on(t, t0, t1)
        if a > 0:
            if t < T["uski"]:
                sb(frame, anim_at(POINTUP, t, t0), SX + 50, SY + 40, a, pop_in(t, t0))
                if t >= T["meri"]: sb(frame, C_MEri, SX + 20, SY - 20, a, pop_in(t, T["meri"], 0.3))
            else:
                sb(frame, anim_at(POINTR, t, T["uski"]), SX - 10, SY + 70, a, pop_in(t, T["uski"]))
                sb(frame, anim_at(NOSE, t, T["uski"]), SX + 170, SY + 110, a, pop_in(t, T["uski"] + 0.15), )
                if t >= T["tum1"]: sb(frame, C_TUM, SX - 60, SY - 20, a, pop_in(t, T["tum1"], 0.3))
        t0, t1 = T["st3"]; a = on(t, t0, t1)
        if a > 0:
            if t < T["eyes"] - 0.5:
                sb(frame, rot(anim_at(HOUR, t, t0), 0), SX + 50, SY + 60, a, pop_in(t, T["ruko"] - 0.1))
                if t >= T["ruko"]: sb(frame, B_RUKO, SX + 20, SY - 50, a, pop_in(t, T["ruko"], 0.3))
            elif t < T["ish"]:
                sb(frame, anim_at(EYES, t, T["eyes"] - 0.5), SX + 30, SY + 50, a, pop_in(t, T["eyes"] - 0.5))
                sb(frame, B_EYES, SX - 70, SY - 70, a, pop_in(t, T["eyes"] - 0.4, 0.3))
            else:
                sb(frame, anim_at(POINTR, t, T["ish"]), SX + 30, SY + 10, a, pop_in(t, T["ish"]))
                sb(frame, C_ISH, SX + 10, SY + 250, a, pop_in(t, T["ish"], 0.3))
                if t >= T["bole"]:
                    sb(frame, TALK, SX + 190, SY + 40 + 5 * math.sin(t * 6), a, pop_in(t, T["bole"], 0.3))
                    sb(frame, C_BOL, SX + 60, SY + 340, a, pop_in(t, T["bole"], 0.3))
        t0, t1 = T["st4"]; a = on(t, t0, t1 + 0.4)
        if a > 0:
            if t < T["haan"]:
                sb(frame, anim_at(STAR, t, t0), SX + 70, SY + 20, a, pop_in(t, t0))
                if t >= T["rep"] - 0.4: sb(frame, anim_at(CLAP, t, T["rep"]), SX + 20, SY + 230, a, pop_in(t, T["rep"] - 0.4))
            else:
                sb(frame, anim_at(PARTY, t, T["haan"]), SX + 40, SY + 90, a, pop_in(t, T["haan"]))
        # confetti burst on "Haan!" (right side only, never over the face)
        for x, y, col, ang, al in confetti(t, T["haan"]):
            if y < 1560 and al > 0:
                p = Image.new("RGBA", (22, 12), col + (255,))
                blit(frame, p.rotate(ang, expand=True), x, y, al)
        t0 = T["save"][0]; a = on(t, t0, T["save"][1])
        if a > 0:
            sb(frame, anim_at(EYES, t, t0), SX + 40, SY + 60, a, pop_in(t, t0))
        t0 = T["comment"][0]; a = env(t, t0, OUT_DUR + 1, 0.25, 0)
        if a > 0:
            if t < T["kal"]:
                sb(frame, anim_at(ALARM, t, t0), SX + 40, SY + 40, a, pop_in(t, t0))
                sb(frame, C_FIVE, SX + 10, SY + 270, a, pop_in(t, T["five"] - 0.1, 0.3))
            else:
                sb(frame, anim_at(WARN, t, T["kal"]), SX + 60, SY + 50, a, pop_in(t, T["kal"]))

        # ---- captions on a dark pill, on the chest below the chin
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                k = ease_out_back((t - c0) / 0.16)
                al = 1.0 if c0 <= 0.01 else min(1, (t - c0) / 0.08 + 0.25)
                blit(frame, spr, 540 - spr.width / 2, 1490 - spr.height / 2, al, 1.0 if c0 <= 0.01 else 0.92 + 0.08 * k)
                break

        if only:
            Image.fromarray(frame).save(f"{OUT}_{fi / FPS:.2f}.png")
            if fi >= max(only): break
            continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s")

if __name__ == "__main__":
    main()
