"""Render the Day 22 lunchtime-tip reel.

Usage: python3 render.py <source.mp4> <out.mp4> <selfie_segmenter.tflite> [--preview]

Pipeline: trim dead air -> warm grade -> 1080x1920 -> punch-in zooms ->
title-behind-head intro -> cards -> captions -> soft SFX -> loudness-normalised mix.
All times in this file are ORIGINAL video times; they are mapped onto the
trimmed output timeline automatically.
"""
import json, math, os, re, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT, SEG_MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
PREVIEW = "--preview" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp")
os.makedirs(TMP, exist_ok=True)

# ---------------------------------------------------------------- palette
CREAM = (255, 248, 238)
MAROON = (128, 28, 44)
INK = (43, 26, 23)
YELLOW = (255, 210, 63)
GREEN = (46, 158, 91)
WHITE = (255, 255, 255)
CAP_HL = (255, 214, 64)  # caption keyword colour

FD = "/usr/share/fonts/opentype/inter/"
def F(weight, size):
    return ImageFont.truetype(FD + {"black": "Inter-Black.otf", "xb": "Inter-ExtraBold.otf",
                                    "b": "Inter-Bold.otf", "sb": "Inter-SemiBold.otf",
                                    "m": "Inter-Medium.otf", "dblack": "InterDisplay-Black.otf"}[weight], size)

# ---------------------------------------------------------------- cuts (dead air)
# frame-aligned silent gaps found with an energy scan (only real pauses, no words)
CUTS = [(339 / 30, 346 / 30), (917 / 30, 922 / 30), (1010 / 30, 1015 / 30)]
SRC_DUR = 1138 / 30

def o2n(t):
    """original time -> output time"""
    s = 0.0
    for a, b in CUTS:
        if t >= b: s += b - a
        elif t > a: return a - s
    return t - s

OUT_DUR = o2n(SRC_DUR)
NFRAMES = int(round(OUT_DUR * FPS))

# ---------------------------------------------------------------- captions
SEGMENTS = [
    (0.0, 5.5, ["Today, on *Day* *22*,", "let your child *feel*", "their food with", "their *hands*", "during *lunchtime*."]),
    (5.5, 11.0, ["If the *roti* is *warm*,", "let them touch it", "and say,", "\"Beta, this is *hot*.\"",
                 "If the *water* is *cold*,", "let them touch", "and *feel* it—"]),
    (11.0, 15.5, ["\"The water is *cold*,", "the *curd* is *cold*.\"", "When a child", "*touches* something"]),
    (15.5, 20.0, ["and feels both", "*hot* and *cold* textures,", "they understand", "those words", "*much* *faster*."]),
    (20.0, 25.0, ["So whatever", "you try today,", "let your child *feel* it.", "Try this with",
                  "at least *one* *item*", "at lunch today."]),
    (25.0, 31.5, ["And if you want", "exciting *lunchtime* *ideas*", "on how to develop", "your child's *speech*,",
                  "*comment* below—", "I'll DM you", "the *checklist*."]),
    (31.5, SRC_DUR, ["And *follow* me", "for tomorrow's", "*Day* *23*", "exciting *dinner* *tip*!"]),
]

def load_audio_db():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    w = 320
    n = len(a) // w
    r = np.sqrt((a[: n * w].reshape(n, w) ** 2).mean(1))
    return 20 * np.log10(r + 1e-9)  # 20 ms bins

def syllables(word):
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    if w.isdigit(): return 2
    return max(1, len(re.findall(r"[aeiouy]+", w)))

def caption_timeline():
    """Spread each SRT segment's words over its *voiced* time, weighted by syllables."""
    db = load_audio_db()
    out = []
    for s, e, chunks in SEGMENTS:
        i0, i1 = int(s / 0.02), min(len(db), int(e / 0.02))
        voiced = (db[i0:i1] > -36).astype(float) + 0.05
        cum = np.concatenate([[0], np.cumsum(voiced)])
        cum /= cum[-1]
        words = [(ci, wd) for ci, c in enumerate(chunks) for wd in c.split()]
        wts = np.array([syllables(wd) + (0.6 if re.search(r"[,.!—]$", wd) else 0) for _, wd in words], float)
        wc = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()
        starts = [s + np.searchsorted(cum, x) * 0.02 for x in wc[:-1]]
        first = {}
        for (ci, _), st in zip(words, starts):
            first.setdefault(ci, st)
        for ci, c in enumerate(chunks):
            st = first[ci]
            en = first.get(ci + 1, e)
            out.append((o2n(st), o2n(en), c))
    return out

# ---------------------------------------------------------------- drawing helpers
def parse_marked(text):
    """'*word*' -> highlighted segments"""
    segs = []
    for tok in re.split(r"(\*[^*]+\*)", text):
        if not tok: continue
        segs.append((tok[1:-1], True) if tok.startswith("*") else (tok, False))
    return segs

def rich_width(segs, font):
    return sum(font.getlength(t) for t, _ in segs)

def draw_rich(d, x, y, segs, font, base, hl, **kw):
    for t, h in segs:
        d.text((x, y), t, font=font, fill=hl if h else base, **kw)
        x += font.getlength(t)

def rounded(size, r, fill):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill)
    return im

def with_shadow(card, blur=22, off=(0, 10), op=70, pad=40):
    w, h = card.size
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = card.split()[3].point(lambda v: v * op // 255)
    sh.paste(Image.new("RGBA", card.size, (40, 20, 10, 255)), (pad + off[0], pad + off[1]), a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(sh)
    out.alpha_composite(card, (pad, pad))
    return out, pad

def tick_icon(size=56):
    s = 4
    im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size * s - 1, size * s - 1], fill=GREEN + (255,))
    pts = [(0.27, 0.53), (0.44, 0.69), (0.74, 0.35)]
    d.line([(x * size * s, y * size * s) for x, y in pts], fill=WHITE + (255,), width=int(size * s * 0.11), joint="curve")
    return im.resize((size, size), Image.LANCZOS)

def bookmark_icon(h=46):
    s = 4
    w = int(h * 0.72)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(0, 0), (w * s, 0), (w * s, h * s), (w * s / 2, h * s * 0.72), (0, h * s)], fill=MAROON + (255,))
    return im.resize((w, h), Image.LANCZOS)

# ---------------------------------------------------------------- sprites
def np_rgba(im):
    return np.asarray(im, dtype=np.uint8)

def build_headline():
    """H1: full hook sentence, fully visible from frame 1."""
    font = F("black", 62)
    lines = [[("Let your child ", False), ("FEEL", True), (" their", False)],
             [("food with their ", False), ("hands", True)],
             [("during lunchtime", False)]]
    pill_font = F("xb", 32)
    pill_txt = "LUNCHTIME SPEECH TIP"
    cw = 960
    lh = 74
    ch = 40 + 60 + 18 + lh * len(lines) + 34
    card = rounded((cw, ch), 40, CREAM + (240,))
    d = ImageDraw.Draw(card)
    pw = int(pill_font.getlength(pill_txt)) + 48
    d.rounded_rectangle([(cw - pw) // 2, 34, (cw + pw) // 2, 34 + 56], 28, fill=MAROON + (255,))
    d.text((cw // 2, 34 + 28), pill_txt, font=pill_font, fill=WHITE, anchor="mm")
    y = 34 + 56 + 22
    for ln in lines:
        x = (cw - rich_width(ln, font)) / 2
        draw_rich(d, x, y, ln, font, INK, MAROON)
        y += lh
    return with_shadow(card)

def build_behind_title():
    """H2: 'DAY 22' title that sits behind the speaker's head (intro only)."""
    font = F("dblack", 250)
    txt = "DAY 22"
    w = int(font.getlength(txt)) + 40
    im = Image.new("RGBA", (w, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((w // 2, 150), txt, font=font, fill=MAROON + (235,), anchor="mm")
    return im

def build_ticklist():
    cw = 960
    head_font = F("xb", 42)
    item_font = F("sb", 42)
    items = [
        [("Warm roti → ", False), ("“This is hot”", True)],
        [("Cold water → ", False), ("“This is cold”", True)],
        [("Curd → ", False), ("“The curd is cold”", True)],
    ]
    row_h = 82
    ch = 30 + 56 + 14 + row_h * 3 + 18
    card = rounded((cw, ch), 40, CREAM + (240,))
    d = ImageDraw.Draw(card)
    d.text((44, 30), "Let them touch it + say the word", font=head_font, fill=MAROON)
    base, pad = with_shadow(card)
    rows = []
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 88, row_h), (0, 0, 0, 0))
        draw_rich(ImageDraw.Draw(r), 78, (row_h - 52) // 2, it, item_font, INK, MAROON)
        rows.append((r, pad + 44, pad + 30 + 56 + 14 + i * row_h))
    return base, rows, tick_icon(56)

def build_question():
    font = F("xb", 46)
    txt = "Why does touching help?"
    w = int(font.getlength(txt)) + 72
    box = rounded((w, 92), 26, YELLOW + (255,))
    ImageDraw.Draw(box).text((w // 2, 46), txt, font=font, fill=INK, anchor="mm")
    return with_shadow(box, op=60)

GLASS_W, GLASS_H = 960, 236
def build_glass_content():
    im = Image.new("RGBA", (GLASS_W, GLASS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, GLASS_W - 2, GLASS_H - 2], 40, outline=(255, 255, 255, 230), width=3)
    f1, f2 = F("black", 50), F("sb", 40)
    l1 = [("Touch it ", False), ("+", True), (" feel it", False)]
    draw_rich(d, (GLASS_W - rich_width(l1, f1)) / 2, 34, l1, f1, INK, MAROON)
    l2 = [("they understand ", False), ("hot", True), (" & ", False), ("cold", True)]
    draw_rich(d, (GLASS_W - rich_width(l2, f2)) / 2, 108, l2, f2, INK, MAROON)
    l3 = [("much faster", True)]
    draw_rich(d, (GLASS_W - rich_width(l3, f2)) / 2, 162, l3, f2, INK, MAROON)
    mask = np.zeros((GLASS_H, GLASS_W), np.uint8)
    mi = Image.fromarray(mask)
    ImageDraw.Draw(mi).rounded_rectangle([0, 0, GLASS_W - 1, GLASS_H - 1], 40, fill=255)
    shadow, pad = with_shadow(rounded((GLASS_W, GLASS_H), 40, (0, 0, 0, 255)), op=45)
    # keep only the shadow outside the card so the glass stays see-through
    sa = np.asarray(shadow).copy()
    inner = np.zeros(sa.shape[:2], bool)
    inner[pad:pad + GLASS_H, pad:pad + GLASS_W] = np.asarray(mi) > 0
    sa[inner, 3] = 0
    return im, np.asarray(mi).astype(np.float32) / 255, Image.fromarray(sa), pad

def build_sticky():
    w, h = 720, 300
    note = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(note)
    d.rectangle([0, 0, w - 1, h - 1], fill=(255, 236, 140, 255))
    d.polygon([(w - 56, h), (w, h - 56), (w, h)], fill=(240, 214, 110, 255))  # curled corner
    d.text((48, 48), "TODAY'S TRY", font=F("black", 34), fill=MAROON)
    f = F("xb", 50)
    draw_rich(d, 48, 104, [("Let them ", False), ("feel", True), (" at least", False)], f, INK, MAROON)
    draw_rich(d, 48, 170, [("ONE item", True), (" at lunch", False)], f, INK, MAROON)
    tape = Image.new("RGBA", (200, 52), (255, 255, 255, 150))
    note.alpha_composite(tape, ((w - 200) // 2, 0))
    note, pad = with_shadow(note, op=80, off=(6, 14))
    return note.rotate(-2.5, resample=Image.BICUBIC, expand=True)

def build_save():
    cw = 960
    items = [
        [("Let them ", False), ("touch", True), (" their food", False)],
        [("Name it: ", False), ("“hot” / “cold”", True)],
        [("Try ", False), ("1 item", True), (" at lunch today", False)],
    ]
    row_h = 74
    ch = 32 + 56 + 16 + row_h * 3 + 20
    card = rounded((cw, ch), 40, (255, 255, 255, 245))
    d = ImageDraw.Draw(card)
    bm = bookmark_icon(48)
    card.alpha_composite(bm, (44, 34))
    d.text((44 + bm.width + 18, 30), "SAVE THIS", font=F("black", 46), fill=MAROON)
    d.text((cw - 44, 54), "for lunch today", font=F("m", 32), fill=(120, 100, 95), anchor="rm")
    base, pad = with_shadow(card)
    rows = []
    nf, f = F("black", 34), F("sb", 40)
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 88, row_h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(r)
        rd.ellipse([0, 10, 50, 60], fill=MAROON)
        rd.text((25, 35), str(i + 1), font=nf, fill=WHITE, anchor="mm")
        draw_rich(rd, 72, 12, it, f, INK, MAROON)
        rows.append((r, pad + 44, pad + 32 + 56 + 16 + i * row_h))
    return base, rows

def build_follow_pill():
    f = F("xb", 38)
    segs = [("Tomorrow: ", False), ("Day 23", True), (" dinner tip", False)]
    w = int(rich_width(segs, f)) + 80
    p = rounded((w, 84), 42, MAROON + (245,))
    draw_rich(ImageDraw.Draw(p), 40, 18, segs, f, WHITE, YELLOW)
    return with_shadow(p, op=60)

def build_comment():
    """E2: last 3 seconds."""
    cw = 960
    ch = 300
    card = rounded((cw, ch), 40, YELLOW + (255,))
    d = ImageDraw.Draw(card)
    f1, fk = F("xb", 48), F("black", 54)
    kw = "LUNCH"
    a, b = "Comment ", " and I'll DM"
    kw_w = fk.getlength(kw) + 44
    total = f1.getlength(a) + kw_w + f1.getlength(b)
    x = (cw - total) / 2
    y = 40
    d.text((x, y + 8), a, font=f1, fill=INK)
    x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 72], 20, fill=MAROON)
    d.text((x + kw_w / 2, y + 34), kw, font=fk, fill=WHITE, anchor="mm")
    x += kw_w
    d.text((x, y + 8), b, font=f1, fill=INK)
    d.text((cw // 2, 160), "you the checklist", font=f1, fill=INK, anchor="mm")
    d.line([(120, 214), (cw - 120, 214)], fill=(43, 26, 23, 60), width=2)
    d.text((cw // 2, 256), "Follow for Day 23 · dinner tip", font=F("sb", 36), fill=MAROON, anchor="mm")
    return with_shadow(card, op=70)

def build_caption(text):
    segs = parse_marked(text)
    size = 68
    while size > 50:
        font = F("black", size)
        if rich_width(segs, font) <= 840: break
        size -= 2
    font = F("black", size)
    stroke = max(6, size // 10)
    w = int(rich_width(segs, font)) + 2 * stroke + 30
    h = size + 2 * stroke + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_rich(ImageDraw.Draw(sh), stroke + 15, 20 + 6, segs, font, (0, 0, 0, 160), (0, 0, 0, 160),
              stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    draw_rich(ImageDraw.Draw(im), stroke + 15, 20, segs, font, WHITE, CAP_HL, stroke_width=stroke, stroke_fill=(20, 12, 10))
    return im

# ---------------------------------------------------------------- compositing
def blit(frame, spr, x, y, alpha=1.0, scale=1.0, cx=None, cy=None):
    """Alpha-blend an RGBA PIL sprite onto frame (uint8 HxWx3). If scale!=1, scale about (cx,cy)."""
    if alpha <= 0.003: return
    if abs(scale - 1) > 1e-3:
        cx = x + spr.width / 2 if cx is None else cx
        cy = y + spr.height / 2 if cy is None else cy
        nw, nh = max(1, int(spr.width * scale)), max(1, int(spr.height * scale))
        x = cx - (cx - x) * scale
        y = cy - (cy - y) * scale
        spr = spr.resize((nw, nh), Image.BILINEAR)
    a = np_rgba(spr)
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + a.shape[1]), min(H, y + a.shape[0])
    if x1 <= x0 or y1 <= y0: return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255 * alpha
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (reg * (1 - al) + s[..., :3] * al).astype(np.uint8)

def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

def ease_out_back(x):
    x = min(1.0, max(0.0, x))
    c = 1.4
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def env(t, t0, t1, fin=0.3, fout=0.3):
    """fade envelope (0..1) for an element living in [t0, t1]"""
    if t < t0 or t > t1: return 0.0
    a = 1.0 if fin == 0 else ease((t - t0) / fin)
    return a * (1 - ease((t - (t1 - fout)) / fout)) if fout else a

# ---------------------------------------------------------------- schedule (original times -> output)
N = o2n
T = dict(
    h1=(0.0, N(5.45)),
    tick_card=(N(7.75), N(15.55)),
    ticks=[N(8.25), N(11.75), N(13.05)],
    question=(N(15.6), N(20.15)),
    glass=(N(15.95), N(20.15)),
    sticky=(N(20.3), N(25.0)),
    save=(N(25.15), N(33.05)),
    follow=(N(33.1), N(34.85)),
    comment=(OUT_DUR - 3.0, OUT_DUR),
)
# punch-ins: (start, ramp-in, hold-until, ramp-out) in output time; ramp 0 = hard punch on a jump cut
ZMAX = 1.10
ZOOMS = [
    (N(7.95), 0.35, N(9.55), 0.45),
    (N(11.5334), 0.0, N(13.85), 0.45),   # hard punch hides the first jump cut
    (N(18.25), 0.35, N(19.9), 0.45),
    (N(22.7), 0.35, N(24.4), 0.45),
    (N(30.7334), 0.0, N(33.6667), 0.0),  # punch in on cut 2, back out on cut 3
]
ZOOM_ANCHOR = (530, 1330)  # around the chin line, so the face never drops into the caption band

def zoom_at(t):
    z = 1.0
    for s, ri, h, ro in ZOOMS:
        if t < s or t > h + ro: continue
        if ri and t < s + ri: v = ease((t - s) / ri)
        elif t <= h: v = 1.0
        else: v = 1 - ease((t - h) / ro) if ro else 0.0
        z = max(z, 1 + (ZMAX - 1) * v)
    return z

# ---------------------------------------------------------------- audio
SR = 48000
def sfx_pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 380
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * 0.9

def sfx_ding():
    n = int(0.55 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(1318.5, 1.0), (2637, 0.25), (3955, 0.08)])
    return s * np.exp(-t * 8) * np.minimum(1, t / 0.004) * 0.55

def sfx_whoosh(dur=0.42):
    n = int(dur * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(3)
    noise = rng.standard_normal(n)
    # sweeping one-pole low-pass
    out = np.zeros(n); y = 0.0
    fc = 300 + 2600 * np.sin(np.pi * t / dur) ** 2
    al = 1 - np.exp(-2 * np.pi * fc / SR)
    for i in range(n):
        y += al[i] * (noise[i] - y); out[i] = y
    return out * np.sin(np.pi * t / dur) ** 2 * 0.6

def build_audio(events):
    voice = os.path.join(TMP, "voice.wav")
    parts = []
    bounds = [0.0]
    for a, b in CUTS: bounds += [a, b]
    bounds.append(SRC_DUR + 1)
    segs = list(zip(bounds[0::2], bounds[1::2]))
    fc = []
    for i, (a, b) in enumerate(segs):
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,"
                  f"areverse,afade=t=in:d=0.012,areverse[a{i}]")
    fc.append("".join(f"[a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1,"
              "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                    "-ar", str(SR), "-ac", "1", voice], check=True)
    with wave.open(voice) as wf:
        v = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    mix = np.zeros(int(OUT_DUR * SR) + SR, np.float32)
    mix[:len(v)] += v
    lib = {"pop": sfx_pop(), "ding": sfx_ding(), "whoosh": sfx_whoosh()}
    gain = {"pop": 0.16, "ding": 0.10, "whoosh": 0.09}  # subtle, well under the voice
    for t, kind in events:
        s = lib[kind] * gain[kind]
        i = int(max(0, t) * SR)
        mix[i:i + len(s)] += s[: len(mix) - i]
    mix = mix[: int(OUT_DUR * SR)]
    mix = np.clip(mix, -0.98, 0.98)
    path = os.path.join(TMP, "mix.wav")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    return path

# ---------------------------------------------------------------- segmentation (title behind head)
def make_segmenter():
    import mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpp.BaseOptions(model_asset_path=SEG_MODEL), output_confidence_masks=True))
    def person_mask(frame):
        small = np.ascontiguousarray(cv2.resize(frame, (540, 960), interpolation=cv2.INTER_AREA))
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small))
        m = r.confidence_masks[0].numpy_view()
        m = m[..., 0] if m.ndim == 3 else m
        m = cv2.GaussianBlur(np.clip((m.astype(np.float32) - 0.25) / 0.5, 0, 1), (0, 0), 2)
        return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    return person_mask

# ---------------------------------------------------------------- main render
def main():
    caps = caption_timeline()
    json.dump([(round(a, 3), round(b, 3), c) for a, b, c in caps], open(os.path.join(TMP, "captions.json"), "w"), indent=1)
    cap_sprites = [build_caption(c) for _, _, c in caps]

    h1, h1pad = build_headline()
    h2 = build_behind_title()
    tick_base, tick_rows, tick_img = build_ticklist()
    q_spr, _ = build_question()
    glass_content, glass_mask, glass_shadow, gpad = build_glass_content()
    sticky = build_sticky()
    save_base, save_rows = build_save()
    follow, _ = build_follow_pill()
    comment, _ = build_comment()

    TOP = 250  # safe-zone top
    def cx(spr): return (W - spr.width) / 2

    # sfx events (output time)
    events = [(T["tick_card"][0], "pop"), (T["question"][0], "pop"), (T["glass"][0], "pop"),
              (T["sticky"][0], "pop"), (T["save"][0], "pop"), (T["follow"][0], "pop"), (T["comment"][0], "pop")]
    events += [(t, "ding") for t in T["ticks"]]
    events += [(s - (0.12 if ri else 0.18), "whoosh") for s, ri, _, _ in ZOOMS]
    audio = build_audio(events)

    person_mask = make_segmenter()

    # decode: trim + warm natural grade + upscale
    bounds = [0.0]
    for a, b in CUTS: bounds += [a, b]
    bounds.append(SRC_DUR + 1)
    segs = list(zip(bounds[0::2], bounds[1::2]))
    fc = [f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]" for i, (a, b) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,"
              "scale=1080:1920:flags=lanczos,"
              "colorbalance=rs=0.025:gs=0.005:bs=-0.03:rm=0.02:bm=-0.025,"
              "eq=contrast=1.03:saturation=1.06:gamma=1.01,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc_args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                "-r", str(FPS), "-i", "-", "-i", audio,
                "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "17",
                "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest", OUT]
    enc = subprocess.Popen(enc_args, stdin=subprocess.PIPE)

    fbytes = W * H * 3
    fi = 0
    while fi < NFRAMES:
        buf = dec.stdout.read(fbytes)
        if len(buf) < fbytes: break
        t = fi / FPS
        frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3)

        # M1 punch-in (smooth, about the chin line)
        z = zoom_at(t)
        if z > 1.0005:
            ax, ay = ZOOM_ANCHOR
            M = np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]])
            frame = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        else:
            frame = frame.copy()

        # H2 title behind the head (intro)
        a = env(t, *T["h1"], fin=0, fout=0.35)
        if a > 0:
            m = person_mask(frame)
            layer = np.zeros((H, W, 4), np.uint8)
            tx, ty = int(cx(h2)), 560
            arr = np_rgba(h2)
            layer[ty:ty + arr.shape[0], tx:tx + arr.shape[1]] = arr
            al = layer[..., 3:4].astype(np.float32) / 255 * a * (1 - m[..., None])
            frame = (frame * (1 - al) + layer[..., :3] * al).astype(np.uint8)
            # H1 headline (visible from frame 1)
            blit(frame, h1, cx(h1), TOP - h1pad + 8 - 20 * (1 - a), a)

        # B3 tick list
        t0, t1 = T["tick_card"]
        a = env(t, t0, t1)
        if a > 0:
            sc = 0.94 + 0.06 * ease_out_back((t - t0) / 0.35)
            by = TOP - 32
            blit(frame, tick_base, cx(tick_base), by, a, sc)
            for (row, rx, ry), tt in zip(tick_rows, T["ticks"]):
                ra = env(t, tt - 0.05, t1, fin=0.25) * a
                if ra <= 0: continue
                k = ease_out_back((t - tt + 0.05) / 0.3)
                blit(frame, row, cx(tick_base) + rx + 30 * (1 - min(1, k)), by + ry, ra)
                blit(frame, tick_img, cx(tick_base) + rx, by + ry + 13, ra, max(0.01, k))

        # H3 question + B7 glass card
        t0, t1 = T["question"]
        a = env(t, t0, t1)
        if a > 0:
            blit(frame, q_spr, cx(q_spr), TOP - 32 + 10 * (1 - ease((t - t0) / 0.3)), a,
                 0.92 + 0.08 * ease_out_back((t - t0) / 0.35))
        t0, t1 = T["glass"]
        a = env(t, t0, t1, fin=0.4)
        if a > 0:
            gx, gy = (W - GLASS_W) // 2, int(TOP + 120 + 18 * (1 - ease((t - t0) / 0.4)))
            blit(frame, glass_shadow, gx - gpad, gy - gpad, a)
            reg = frame[gy:gy + GLASS_H, gx:gx + GLASS_W].astype(np.float32)
            frosted = cv2.GaussianBlur(reg, (0, 0), 22) * 0.5 + 255 * 0.5
            mm = glass_mask[..., None] * a
            frame[gy:gy + GLASS_H, gx:gx + GLASS_W] = (reg * (1 - mm) + frosted * mm).astype(np.uint8)
            blit(frame, glass_content, gx, gy, a)

        # B5 sticky note
        t0, t1 = T["sticky"]
        a = env(t, t0, t1)
        if a > 0:
            blit(frame, sticky, cx(sticky), TOP - 40, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.4))

        # E1 save card
        t0, t1 = T["save"]
        a = env(t, t0, t1)
        if a > 0:
            by = TOP - 32
            blit(frame, save_base, cx(save_base), by, a, 0.94 + 0.06 * ease_out_back((t - t0) / 0.35))
            for i, (row, rx, ry) in enumerate(save_rows):
                rt = t0 + 0.35 + 0.3 * i
                ra = env(t, rt, t1, fin=0.25) * a
                blit(frame, row, cx(save_base) + rx + 24 * (1 - ease((t - rt) / 0.3)), by + ry, ra)

        # follow pill
        t0, t1 = T["follow"]
        a = env(t, t0, t1, fout=0.25)
        if a > 0:
            blit(frame, follow, cx(follow), TOP - 30, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.35))

        # E2 comment keyword card (last 3 s)
        t0, t1 = T["comment"]
        a = env(t, t0, t1 + 1, fout=0)
        if a > 0:
            blit(frame, comment, cx(comment), TOP - 36, a, 0.9 + 0.1 * ease_out_back((t - t0) / 0.4))

        # captions (lower safe band, below the chin, left of the IG button rail)
        for (c0, c1, _), spr in zip(caps, cap_sprites):
            if c0 <= t < c1:
                k = 1.0 if c0 == 0 else ease_out_back((t - c0) / 0.16)  # first frame: fully visible
                al = 1.0 if c0 == 0 else min(1, (t - c0) / 0.08 + 0.2)
                blit(frame, spr, 515 - spr.width / 2, 1505 - spr.height / 2, al, 0.9 + 0.1 * k)
                break

        enc.stdin.write(frame.tobytes())
        fi += 1
        if fi % 150 == 0: print(f"  frame {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, fi, "frames")

if __name__ == "__main__":
    main()
