"""Parents ke Sawaal — "Mahino se therapy, par progress nahi?" — 4 checks before stopping therapy.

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
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_tp")
os.makedirs(TMP, exist_ok=True)
DY = 250                    # speaker shift down (face then sits ~y 630-1240)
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
CUTS = [(1.48, 1.78), (6.22, 6.53), (30.25, 30.43), (48.15, 48.37), (52.73, 52.94), (57.89, 58.09),
        (70.21, 70.45), (72.25, 72.55)]
SRC_DUR = 75.07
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
    (0.00, 1.45, "Ye message mujhe bhi kaafi aata hai:"),
    (1.80, 6.20, "Mahino se therapy chal rahi hai, lekin mere bachche mein progress mujhe nazar nahi aa rahi hai."),
    (6.55, 12.00, "Main ye samajhti hoon ki aap paisa, effort, time itna kuch lagane ke baad bhi jab humein results nahi milte, toh we also get frustrated."),
    (12.00, 16.30, "Lekin, lekin phir bhi therapy ko band karne se pehle in chaar cheezon ko zaroor dekhein."),
    (16.30, 19.34, "Kya aapko pata hai ki is mahine ka therapy goal kya hai?"),
    (19.34, 23.54, "Apne therapist se poocho ki is mahine ka therapy goal kya hai aur is mahine mera bachcha kya seekhega?"),
    (23.54, 26.00, "Jab aapke paas goal clear hoga, toh aapko pata chalega"),
    (26.26, 28.74, "ki mere bachche ki progress ho rahi hai ya nahi ho rahi. Doosra:"),
    (28.74, 30.22, "Ghar pe practice kitni ho rahi hai?"),
    (30.45, 34.00, "Ab aap therapist se daily poocho, kyunki speech therapy mein bachcha ek ghanta jaata hai daily,"),
    (34.00, 38.80, "lekin baaki ka time, zyaadatar time practical world mein hota hai,"),
    (38.80, 42.08, "toh wahan parents kaam karte hain. Toh aap ye cheez therapist se zaroor poocho"),
    (42.08, 46.02, "ki aaj therapy mein bachcha kya seekh ke aaya hai, main ghar mein daily basis pe usse kya karwaun?"),
    (46.02, 48.12, "Teesra: bachche ka hearing test hua kabhi?"),
    (48.40, 52.70, "Kyunki ye ek underlying reason ho sakta hai, jiski wajah se bachche ki progress slow ho sakti hai."),
    (52.96, 54.42, "Chautha: progress ko likho."),
    (54.42, 57.86, "Aap bhi ghar pe notebook lagao. Therapist ke paas bhi cheezein hoti hain jo wo aapko batate hain,"),
    (58.12, 62.12, "toh aap bhi ghar pe notebook lagao ki kya bachcha mera pehle nahi karta tha aur kya ab mera bachcha kar raha hai."),
    (62.12, 66.40, "Kyunki kabhi kabhi chhote chhote changes hote hain jo aapke therapist ko pata hote hain, toh unse daily consult kijiye."),
    (66.40, 70.18, "Agar ye sab ke baad bhi aapko progress nahi dikh rahi, phir bhi doubt hai,"),
    (70.48, 72.22, "toh aap second opinion le sakte hain."),
    (72.58, 75.07, "Ye reel kisi aise parent ko zaroor bhejo jinko iski zaroorat hai."),
]
KEYWORDS = {"mahino", "therapy", "progress", "results", "frustrated", "band", "chaar", "goal", "seekhega", "clear",
            "practice", "daily", "ghanta", "parents", "hearing", "test", "underlying", "slow", "likho", "notebook",
            "pehle", "ab", "changes", "consult", "doubt", "second", "opinion", "bhejo", "zaroor"}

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

def build_question():
    cw = 980
    pf = F("pop", 30); lab = "PARENTS KE SAWAAL"
    pw = int(pf.getlength(lab)) + 100
    pill = rounded((pw, 58), 29, (255, 255, 255, 240))
    pill.alpha_composite(chat_icon(34), (22, 12))
    ImageDraw.Draw(pill).text((66, 29), lab, font=pf, fill=INK, anchor="lm")
    l1, l2 = "“Mahino se therapy chal rahi hai…", "par progress nahi dikh rahi?”"
    qf = fit("baloo", [l1, l2], cw - 70, 68)
    sub = "Band karne se pehle ye 4 cheezein dekho"
    sf = fit("pop_sb", [sub], cw - 160, 34)
    box_h = 30 + 74 * 2 + 12 + 52 + 26
    box = rounded((cw, box_h), 34, YELLOW + (255,)); d = ImageDraw.Draw(box)
    d.text((cw // 2, 30 + 37), l1, font=qf, fill=INK, anchor="mm")
    d.text((cw // 2, 30 + 74 + 37), l2, font=qf, fill=INK, anchor="mm")
    sw = sf.getlength(sub) + 60
    d.rounded_rectangle([cw / 2 - sw / 2, 30 + 148 + 12, cw / 2 + sw / 2, 30 + 148 + 64], 26, fill=INK)
    d.text((cw // 2, 30 + 148 + 38), sub, font=sf, fill=YELLOW, anchor="mm")
    tail = Image.new("RGBA", (cw, box_h + 40), (0, 0, 0, 0)); tail.alpha_composite(box)
    ImageDraw.Draw(tail).polygon([(120, box_h - 2), (190, box_h - 2), (110, box_h + 36)], fill=YELLOW + (255,))
    boxs, bpad = with_shadow(tail, op=120)
    return pill, boxs, bpad

def build_behind_title():
    f = F("pop_xb", 165); txt = "PROGRESS?"
    w = int(f.getlength(txt)) + 40
    im = Image.new("RGBA", (w, 250), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w // 2, 125), txt, font=f, fill=(255, 210, 63, 95), anchor="mm")
    if im.width > W - 20: im = im.resize((W - 20, int(250 * (W - 20) / im.width)), Image.LANCZOS)
    return im

def build_sticky():
    w, h = 700, 210
    note = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(note)
    d.rectangle([0, 0, w - 1, h - 1], fill=(255, 236, 150, 255))
    d.polygon([(w - 50, h), (w, h - 50), (w, h)], fill=(236, 210, 110, 255))
    f = F("kalam", 64)
    d.text((40, 30), "Band karne se pehle…", font=f, fill=INK)
    d.text((42, 124), "ye 4 cheezein zaroor check karo", font=F("kalam", 40), fill=(120, 80, 40))
    note.alpha_composite(heart(46), (w - 90, 124))
    note.alpha_composite(Image.new("RGBA", (180, 44), (255, 255, 255, 150)), ((w - 180) // 2, 0))
    note, _ = with_shadow(note, op=130, off=(6, 14))
    return note.rotate(-3, resample=Image.BICUBIC, expand=True)

POINT_COL = [TEAL, (75, 115, 175), CORAL, GREEN]
def build_point(n, title, sub):
    cw = 980; col = POINT_COL[n - 1]
    tf = F("baloo", 60); sf = F("pop_sb", 35)
    while rwidth(parse(title), tf) > cw - 200: tf = F("baloo", tf.size - 2)
    while rwidth(parse(sub), sf) > cw - 200: sf = F("pop_sb", sf.size - 2)
    ch = 216
    card = rounded((cw, ch), 36, CREAM + (250,)); d = ImageDraw.Draw(card)
    d.ellipse([30, 34, 150, 154], fill=col)
    d.text((90, 96), str(n), font=F("pop_xb", 76), fill=WHITE, anchor="mm")
    d.text((90, 182), f"of 4", font=F("pop", 26), fill=(130, 115, 105), anchor="mm")
    rich(d, 176, 30, parse(title), tf, INK, col)
    rich(d, 178, 120, parse(sub), sf, (80, 68, 60), col)
    for k in range(4):
        x = cw - 40 - (3 - k) * 30
        d.ellipse([x - 9, 170 - 9 + 12, x + 9, 170 + 9 + 12], fill=col if k < n else (225, 214, 200))
    return with_shadow(card, op=120)

def build_save():
    cw, row_h = 980, 58
    items = ["Is mahine ka *goal* poocho", "*Ghar pe practice*: daily poocho kya karwaun",
             "*Hearing test* hua hai? Check karo", "*Notebook*: pehle vs ab likho"]
    ch = 26 + 56 + 10 + row_h * 4 + 16
    card = rounded((cw, ch), 34, (255, 255, 255, 250)); d = ImageDraw.Draw(card)
    s = 4; bm = Image.new("RGBA", (34 * s, 46 * s), (0, 0, 0, 0))
    ImageDraw.Draw(bm).polygon([(0, 0), (34 * s, 0), (34 * s, 46 * s), (17 * s, 33 * s), (0, 46 * s)], fill=TEAL + (255,))
    card.alpha_composite(bm.resize((34, 46), Image.LANCZOS), (40, 31))
    d.text((92, 26 + 28), "SAVE THIS", font=F("pop_xb", 44), fill=TEAL, anchor="lm")
    d.text((cw - 40, 26 + 28), "therapy band karne se pehle", font=F("kalam", 32), fill=(120, 100, 95), anchor="rm")
    base, pad = with_shadow(card, op=120)
    rows = []
    nf, f = F("pop_xb", 28), F("pop_sb", 35)
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0)); rd = ImageDraw.Draw(r)
        rd.ellipse([0, 7, 44, 51], fill=POINT_COL[i]); rd.text((22, 29), str(i + 1), font=nf, fill=WHITE, anchor="mm")
        rich(rd, 64, 6, parse(it), f, INK, POINT_COL[i])
        rows.append((r, pad + 40, pad + 26 + 56 + 10 + i * row_h))
    return base, rows

def build_comment():
    cw, ch = 980, 320
    card = rounded((cw, ch), 38, YELLOW + (255,)); d = ImageDraw.Draw(card)
    f1, fk = F("baloo", 64), F("pop_xb", 58)
    a, kw = "Comment ", "PROGRESS"
    kw_w = fk.getlength(kw) + 48
    x = (cw - (f1.getlength(a) + kw_w)) / 2; y = 30
    d.text((x, y + 2), a, font=f1, fill=INK); x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 82], 22, fill=INK)
    d.text((x + kw_w / 2, y + 39), kw, font=fk, fill=YELLOW, anchor="mm")
    d.text((cw // 2, 152), "aur main progress notebook ka format DM karungi", font=fit("pop_sb", ["aur main progress notebook ka format DM karungi"], cw - 80, 35), fill=(70, 55, 15), anchor="mm")
    sf = F("pop", 36); st = "Share karo kisi aise parent ko"
    pw = int(sf.getlength(st)) + 120
    d.rounded_rectangle([(cw - pw) // 2, 212, (cw + pw) // 2, 282], 35, fill=WHITE)
    d.text(((cw - pw) // 2 + 38, 247), st, font=sf, fill=INK, anchor="lm")
    card.alpha_composite(heart(40), (int((cw + pw) // 2 - 66), 227))
    return with_shadow(card, op=130)

# ------------------------------------------------------------------ animated stickers (lower right, right of the face)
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

def SS(w, h):
    k = 3; im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), k
def down(im, k): return im.resize((im.width // k, im.height // k), Image.LANCZOS)

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN"]
def calendar(m):
    im, d, k = SS(220, 240)
    d.rounded_rectangle([0, 14 * k, 219 * k, 239 * k], 18 * k, fill=WHITE, outline=(220, 210, 200), width=3 * k)
    d.rounded_rectangle([0, 14 * k, 219 * k, 90 * k], 18 * k, fill=CORAL); d.rectangle([0, 70 * k, 219 * k, 90 * k], fill=CORAL)
    d.text((110 * k, 54 * k), MONTHS[m], font=F("pop_xb", 44 * k), fill=WHITE, anchor="mm")
    for r in range(4):
        for c in range(5):
            x, y = (22 + c * 37) * k, (110 + r * 30) * k
            d.rounded_rectangle([x, y, x + 26 * k, y + 20 * k], 4 * k, fill=(232, 224, 212))
    for x in (70, 150): d.ellipse([(x - 9) * k, 0, (x + 9) * k, 26 * k], fill=(120, 120, 125))
    return sticker(down(im, k))

def coin():
    im, d, k = SS(120, 120)
    d.ellipse([0, 0, 119 * k, 119 * k], fill=(240, 180, 40)); d.ellipse([10 * k, 10 * k, 109 * k, 109 * k], fill=YELLOW)
    d.text((60 * k, 62 * k), "₹", font=F("pop_xb", 64 * k), fill=(170, 110, 20), anchor="mm")
    return sticker(down(im, k), 8)

def clock_icon():
    im, d, k = SS(120, 120)
    d.ellipse([0, 0, 119 * k, 119 * k], fill=WHITE, outline=INK, width=7 * k)
    d.line([(60 * k, 60 * k), (60 * k, 24 * k)], fill=INK, width=7 * k); d.line([(60 * k, 60 * k), (88 * k, 70 * k)], fill=CORAL, width=7 * k)
    d.ellipse([53 * k, 53 * k, 67 * k, 67 * k], fill=INK)
    return sticker(down(im, k), 8)

def effort_icon():
    """dumbbell = effort"""
    im, d, k = SS(140, 90)
    d.rounded_rectangle([20 * k, 38 * k, 120 * k, 52 * k], 7 * k, fill=(120, 120, 130))
    for x in (8, 26, 96, 114):
        d.rounded_rectangle([x * k, 14 * k, (x + 18) * k, 76 * k], 6 * k, fill=(75, 115, 175))
    return sticker(down(im, k), 8)

def target(arrow_in=1.0):
    im, d, k = SS(260, 260)
    for i, col in enumerate([CORAL, WHITE, CORAL, WHITE, CORAL]):
        r = (110 - i * 22) * k
        d.ellipse([130 * k - r, 130 * k - r, 130 * k + r, 130 * k + r], fill=col)
    if arrow_in > 0:
        off = (1 - arrow_in) * 160
        tx, ty = 130 + off, 130 - off
        d.line([(tx * k, ty * k), ((tx + 90) * k, (ty - 90) * k)], fill=INK, width=9 * k)
        d.polygon([((tx + 80) * k, (ty - 100) * k), ((tx + 108) * k, (ty - 108) * k), ((tx + 100) * k, (ty - 80) * k)], fill=TEAL)
        d.polygon([((tx + 70) * k, (ty - 92) * k), ((tx + 98) * k, (ty - 120) * k), ((tx + 90) * k, (ty - 70) * k)], fill=TEAL)
    return sticker(down(im, k))

def day_clock(frac):
    """1 hour therapy vs the rest of the day at home"""
    im, d, k = SS(300, 330)
    c, r = 150, 120
    d.ellipse([(c - r) * k, 10 * k, (c + r) * k, (10 + 2 * r) * k], fill=(240, 232, 220))
    if frac > 0:
        d.pieslice([(c - r) * k, 10 * k, (c + r) * k, (10 + 2 * r) * k], -90 + 15, -90 + 15 + 345 * frac, fill=CORAL)
    d.pieslice([(c - r) * k, 10 * k, (c + r) * k, (10 + 2 * r) * k], -90, -90 + 15, fill=TEAL)
    d.ellipse([(c - 46) * k, (130 - 46) * k, (c + 46) * k, (130 + 46) * k], fill=WHITE)
    d.text((c * k, 130 * k), "24h", font=F("pop_xb", 34 * k), fill=INK, anchor="mm")
    d.rounded_rectangle([10 * k, 262 * k, 140 * k, 300 * k], 19 * k, fill=TEAL)
    d.text((75 * k, 281 * k), "1h therapy", font=F("pop_xb", 20 * k), fill=WHITE, anchor="mm")
    d.rounded_rectangle([150 * k, 262 * k, 292 * k, 300 * k], 19 * k, fill=CORAL)
    d.text((221 * k, 281 * k), "baaki: ghar", font=F("pop_xb", 20 * k), fill=WHITE, anchor="mm")
    return sticker(down(im, k))

def ear(waves):
    im, d, k = SS(280, 260)
    sk = (232, 180, 140)
    d.ellipse([20 * k, 20 * k, 150 * k, 230 * k], fill=sk)
    d.ellipse([50 * k, 50 * k, 125 * k, 190 * k], fill=(214, 156, 116))
    d.ellipse([66 * k, 80 * k, 110 * k, 160 * k], fill=sk)
    d.ellipse([76 * k, 110 * k, 98 * k, 140 * k], fill=(160, 100, 70))
    for i in range(3):
        a = max(0.0, min(1.0, waves * 3 - i))
        if a <= 0: continue
        col = (64, 196, 180, int(255 * a))
        r = 40 + i * 32
        d.arc([(150 - r) * k, (125 - r) * k, (150 + r) * k, (125 + r) * k], -50, 50, fill=col, width=10 * k)
    return sticker(down(im, k))

def notebook(progress):
    """rows write in: Pehle (cross) / Ab (tick)"""
    im, d, k = SS(300, 300)
    d.rounded_rectangle([0, 0, 299 * k, 299 * k], 20 * k, fill=WHITE, outline=(205, 195, 180), width=3 * k)
    d.rectangle([0, 0, 34 * k, 299 * k], fill=(64, 196, 180))
    for y in range(14, 300, 26): d.ellipse([10 * k, y * k, 24 * k, (y + 12) * k], fill=WHITE)
    for y in range(80, 300, 50): d.line([(50 * k, y * k), (285 * k, y * k)], fill=(205, 225, 240), width=2 * k)
    d.text((60 * k, 22 * k), "Progress", font=F("kalam", 40 * k), fill=INK)
    rows = [("Pehle:", "nahi karta", CORAL, False), ("Ab:", "kar raha!", GREEN, True)]
    for i, (a, b, col, ok) in enumerate(rows):
        p = max(0.0, min(1.0, progress * 2 - i))
        if p <= 0: continue
        y = 100 + i * 90
        txt = a + " " + b
        nchar = int(len(txt) * p)
        d.text((52 * k, y * k), txt[:nchar], font=F("kalam", 36 * k), fill=INK)
        if p >= 1:
            ic = (icon_tick if ok else icon_cross)(46 * k // 1)
            im.alpha_composite(ic.resize((46 * k, 46 * k)), (236 * k, (y + 4) * k))
    return sticker(down(im, k))

def trend(p):
    im, d, k = SS(300, 220)
    d.rounded_rectangle([0, 0, 299 * k, 219 * k], 22 * k, fill=WHITE)
    pts = [(30, 180), (80, 165), (125, 150), (170, 120), (215, 100), (265, 50)]
    n = max(2, int(1 + (len(pts) - 1) * p + 0.999))
    seg = pts[:n]
    d.line([(x * k, y * k) for x, y in seg], fill=GREEN, width=10 * k, joint="curve")
    for x, y in seg: d.ellipse([(x - 9) * k, (y - 9) * k, (x + 9) * k, (y + 9) * k], fill=GREEN)
    d.text((24 * k, 18 * k), "chhote changes", font=F("pop_xb", 26 * k), fill=INK)
    return sticker(down(im, k))

def second_opinion():
    im, d, k = SS(280, 200)
    for i, (x, col) in enumerate(((20, TEAL), (120, (75, 115, 175)))):
        d.rounded_rectangle([x * k, (30 + i * 20) * k, (x + 140) * k, (130 + i * 20) * k], 30 * k, fill=col)
        d.polygon([((x + 30) * k, (128 + i * 20) * k), ((x + 60) * k, (128 + i * 20) * k), ((x + 22) * k, (160 + i * 20) * k)], fill=col)
    d.text((190 * k, 102 * k), "2nd", font=F("pop_xb", 44 * k), fill=WHITE, anchor="mm")
    d.text((90 * k, 80 * k), "?", font=F("pop_xb", 56 * k), fill=WHITE, anchor="mm")
    d.rounded_rectangle([30 * k, 168 * k, 250 * k, 198 * k], 15 * k, fill=INK)
    d.text((140 * k, 183 * k), "second opinion", font=F("pop_xb", 20 * k), fill=YELLOW, anchor="mm")
    return sticker(down(im, k))

def plane():
    im, d, k = SS(220, 160)
    d.polygon([(0, 70 * k), (215 * k, 0), (90 * k, 150 * k)], fill=WHITE, outline=(170, 190, 210))
    d.polygon([(0, 70 * k), (215 * k, 0), (70 * k, 95 * k)], fill=(225, 238, 250))
    d.polygon([(70 * k, 95 * k), (215 * k, 0), (90 * k, 150 * k)], fill=(200, 220, 240))
    return sticker(down(im, k))

def bubble(text, fill=WHITE, ink=INK, size=40):
    f = F("baloo", size); lines = text.split("\n"); lh = int(size * 1.05)
    w = int(max(f.getlength(l) for l in lines)) + 50; h = lh * len(lines) + 28
    b = Image.new("RGBA", (w, h + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], min(h // 2, 36), fill=fill + (255,))
    d.polygon([(w * 0.5, h - 2), (w * 0.5 + 30, h - 2), (w * 0.48, h + 24)], fill=fill + (255,))
    for i, l in enumerate(lines): d.text((w / 2, 14 + lh * i + lh / 2 + 2), l, font=f, fill=ink, anchor="mm")
    return with_shadow(b, blur=10, off=(0, 6), op=110, pad=24)[0]

SX, SY = 750, 1070            # sticker blit origin (content starts ~40px in: x>=790, right of the face)
def rot(im, deg): return im.rotate(deg, resample=Image.BICUBIC, expand=True)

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
        q=(0.0, N(6.2)),
        glass1=(N(6.55), N(11.95)),
        sticky=(N(12.0), N(16.25)),
        p1=(N(16.3), N(28.7)), p2=(N(28.74), N(46.0)), p3=(N(46.02), N(52.7)), p4=(N(52.96), N(62.1)),
        save=(N(62.12), N(70.4)),
        g2=(N(70.48), OUT_DUR - 3.05),
        comment=(OUT_DUR - 3.0, OUT_DUR),
        # stickers
        s_cal=(N(1.8), N(6.2)),
        s_cost=(N(6.6), N(11.95)), c1=fw("paisa"), c2=fw("effort"), c3=fw("time", 7.0),
        s_goal=(N(16.4), N(28.7)), arrow=fw("goal", 16.3),
        s_clock=(N(30.5), N(42.05)), sweep=fw("baaki"),
        s_mom=(N(42.1), N(46.0)),
        s_ear=(N(46.1), N(52.7)),
        s_note=(N(52.96), N(62.1)), write=fw("pehle", 58.0),
        s_trend=(N(62.15), N(66.35)),
        s_second=(N(70.48), N(72.25)),
        s_share=(N(72.58), OUT_DUR),
    )
    ZMAX = 1.09
    ZOOMS = [(fw("chaar") - 0.1, 0.35, N(16.2), 0.45),
             (fw("practice") - 0.1, 0.35, N(30.1), 0.45),
             (fw("hearing") - 0.1, 0.35, N(48.05), 0.45),
             (fw("second") - 0.1, 0.35, N(72.15), 0.45)]
    ANCHOR = (540, 1250)

    def zoom_at(t):
        z = 1.0 + 0.035 * ease(t / 6.0) * (1 - ease((t - 6.0) / 0.8))   # slow digital push-in on the hook
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if ri and t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1 + (ZMAX - 1) * v)
        return z

    pill, qbox, qpad = build_question()
    behind = build_behind_title()
    g1, g1m = build_glass([("Paisa · effort · time…", F("baloo", 66), INK, CORAL, 80),
                           ("phir bhi results nahi? *Frustration normal hai*", F("pop", 36), INK, CORAL, 56)], 180)
    g2, g2m = build_glass([("Sab ke baad bhi *doubt*?", F("baloo", 64), INK, TEAL, 78),
                           ("toh *second opinion* le sakte hain", F("pop", 40), INK, TEAL, 56)], 180)
    sticky = build_sticky()
    points = {
        "p1": build_point(1, "Is mahine ka *therapy goal*?", "Poocho: is mahine bachcha *kya seekhega*?")[0],
        "p2": build_point(2, "Ghar pe *practice* kitni?", "Poocho: *ghar pe kya karwaun* daily?")[0],
        "p3": build_point(3, "*Hearing test* hua kabhi?", "Ye *underlying reason* ho sakta hai")[0],
        "p4": build_point(4, "*Progress likho*", "Ghar pe notebook: *pehle* vs *ab*")[0],
    }
    save_base, save_rows = build_save()
    comment, _ = build_comment()
    CAL = [calendar(i) for i in range(6)]
    COIN, CLOCK, EFF = coin(), clock_icon(), effort_icon()
    TGT = [target(i / 10) for i in range(11)]
    DCL = [day_clock(i / 20) for i in range(21)]
    EAR = [ear(i / 12) for i in range(13)]
    NOTE = [notebook(i / 24) for i in range(25)]
    TRD = [trend(i / 10) for i in range(11)]
    SEC, PLANE = second_opinion(), plane()
    MOM = illus.mom(pointing=True); MOM = sticker(MOM.resize((int(MOM.width * .42), int(MOM.height * .42)), Image.LANCZOS))
    B_MOM = bubble("Ghar pe\nkya karwaun?")

    lib, gain = _sfx_lib()
    events = [(T[k][0], "pop") for k in ("glass1", "sticky", "p1", "p2", "p3", "p4", "save", "g2", "comment")]
    events += [(T["s_cal"][0] + 0.25 + 0.55 * i, "flip") for i in range(1, 6)]
    events += [(T["c1"], "clink"), (T["c2"], "tick"), (T["c3"], "tick"), (T["arrow"] + 0.3, "thunk"),
               (T["sweep"], "swish"), (T["s_mom"][0], "pop"), (T["s_ear"][0] + 0.2, "chime"),
               (T["write"], "scribble"), (T["write"] + 1.0, "scribble"), (T["s_trend"][0] + 0.2, "ding"),
               (T["s_second"][0], "pop"), (T["s_share"][0], "swish")]
    events += [(T["save"][0] + 0.3 + 0.28 * i, "ding") for i in range(4)]
    events += [(s - (0.12 if ri else 0.18), "whoosh") for s, ri, _, _ in ZOOMS]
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
    pop_in = lambda t, t0, d=0.4: max(0.01, 0.6 + 0.4 * ease_out_back((t - t0) / d))

    def glass(frame, t, key, spr, msk, y):
        t0, t1 = T[key]
        a = env(t, t0, t1, fin=0.4)
        if a <= 0: return
        gx, gy = (W - GLASS_W) // 2, int(y + 18 * (1 - ease((t - t0) / 0.4)))
        gh = msk.shape[0]
        reg = frame[gy:gy + gh, gx:gx + GLASS_W].astype(np.float32)
        frost = cv2.GaussianBlur(reg, (0, 0), 20) * 0.12 + 255 * 0.86
        mm = msk[..., None] * a
        frame[gy:gy + gh, gx:gx + GLASS_W] = (reg * (1 - mm) + frost * mm).astype(np.uint8)
        blit(frame, spr, gx, gy, a)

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

        # ---- hook: H2 behind head + H1/H3 question (frame 1)
        q0, q1 = T["q"]
        a = env(t, q0, q1, fin=0, fout=0.35)
        if a > 0:
            m = person_mask(frame)
            layer = np.zeros((H, W, 4), np.uint8)
            arr = np.asarray(behind); tx, ty = int(cx(behind)), 600
            layer[ty:ty + arr.shape[0], tx:tx + arr.shape[1]] = arr
            al = layer[..., 3:4].astype(np.float32) / 255 * a * (1 - m[..., None])
            frame = (frame * (1 - al) + layer[..., :3] * al).astype(np.uint8)
            blit(frame, pill, cx(pill), TOP + 2, a)
            blit(frame, qbox, cx(qbox), TOP + 66 - qpad - 12 * (1 - a), a)

        glass(frame, t, "glass1", g1, g1m, TOP + 40)
        glass(frame, t, "g2", g2, g2m, TOP + 40)

        t0, t1 = T["sticky"]
        a = env(t, t0, t1)
        if a > 0:
            blit(frame, sticky, cx(sticky), TOP + 4 - 20 * (1 - ease_out_back((t - t0) / 0.45)), a,
                 0.85 + 0.15 * ease_out_back((t - t0) / 0.45))

        for key, spr in points.items():
            t0, t1 = T[key]
            a = env(t, t0, t1, fin=0.3, fout=0.3)
            if a <= 0: continue
            k = ease_out_back((t - t0) / 0.45)
            blit(frame, spr, cx(spr) - 60 * (1 - min(1, k)), TOP - 30, a, 0.94 + 0.06 * min(1, k))

        t0, t1 = T["save"]
        a = env(t, t0, t1)
        if a > 0:
            by = TOP - 34
            blit(frame, save_base, cx(save_base), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for i, (row, rx, ry) in enumerate(save_rows):
                rt = t0 + 0.3 + 0.28 * i
                ra = env(t, rt, t1, fin=0.25) * a
                blit(frame, row, cx(save_base) + rx + 22 * (1 - ease((t - rt) / 0.3)), by + ry, ra)

        t0, t1 = T["comment"]
        a = env(t, t0, t1 + 1, fout=0)
        if a > 0:
            blit(frame, comment, cx(comment), TOP - 40, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.4))

        # ---- animated stickers
        t0, t1 = T["s_cal"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            m_ = min(5, int(max(0, t - t0 - 0.25) / 0.55))
            blit(frame, rot(CAL[m_], 4 * math.sin(t * 2)), SX, SY, a, pop_in(t, t0))
        t0, t1 = T["s_cost"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            for i, (spr, tt) in enumerate(((COIN, T["c1"]), (EFF, T["c2"]), (CLOCK, T["c3"]))):
                if t >= tt:
                    blit(frame, rot(spr, 6 * math.sin(t * 3 + i)), SX + (i % 2) * 70, SY + i * 120, a, pop_in(t, tt, 0.3))
        t0, t1 = T["s_goal"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            p = min(1.0, max(0.0, (t - T["arrow"]) / 0.35))
            spr = TGT[int(round(p * 10))] if t >= T["arrow"] else TGT[0]
            blit(frame, spr, SX - 10, SY, a, pop_in(t, t0))
        t0, t1 = T["s_clock"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            p = min(1.0, max(0.0, (t - T["sweep"]) / 1.2))
            blit(frame, DCL[int(round(ease(p) * 20))], SX - 20, SY - 10, a, pop_in(t, t0))
        t0, t1 = T["s_mom"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            blit(frame, MOM, SX - 20, SY + 40 + 4 * math.sin(t * 4), a, pop_in(t, t0))
            if t >= t0 + 0.5:
                blit(frame, B_MOM, SX + 20, SY - 90, a, pop_in(t, t0 + 0.5, 0.3))
        t0, t1 = T["s_ear"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            w_ = ((t - t0) % 1.4) / 1.4
            blit(frame, EAR[int(w_ * 12)], SX - 10, SY + 10, a, pop_in(t, t0))
        t0, t1 = T["s_note"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            p = min(1.0, max(0.0, (t - T["write"]) / 2.2))
            blit(frame, rot(NOTE[int(p * 24)], -3), SX - 20, SY, a, pop_in(t, t0))
        t0, t1 = T["s_trend"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            p = min(1.0, max(0.0, (t - t0 - 0.2) / 1.6))
            blit(frame, TRD[int(p * 10)], SX - 20, SY + 30, a, pop_in(t, t0))
        t0, t1 = T["s_second"]; a = env(t, t0, t1, 0.25, 0.25)
        if a > 0:
            blit(frame, SEC, SX - 10, SY + 40 + 5 * math.sin(t * 4), a, pop_in(t, t0))
        t0, t1 = T["s_share"]; a = env(t, t0, t1 + 1, 0.25, 0)
        if a > 0:
            u = min(1.0, (t - t0) / 0.8)
            blit(frame, rot(PLANE, 8 * math.sin(t * 3)), SX + 300 * (1 - ease(u)), SY + 80 - 60 * ease(u) + 8 * math.sin(t * 4), a)

        # ---- captions on a dark band, below the chin
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                k = ease_out_back((t - c0) / 0.16)
                al = 1.0 if c0 == 0 else min(1, (t - c0) / 0.08 + 0.25)
                blit(frame, spr, 520 - spr.width / 2, 1500 - spr.height / 2, al, 1.0 if c0 == 0 else 0.92 + 0.08 * k)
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
