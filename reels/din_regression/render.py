"""Parents ka Sawaal — "Bachcha pehle bolta tha… ab nahi bolta?"

Usage: python3 render.py <source.mp4> <out.mp4> <selfie_segmenter.tflite> [--preview]

Layout: the black-background shot is moved down 330px (top filled with matching black) so the question and
cards live in the top band without ever touching the speaker's face. Captions sit on a dark band below the chin.
Times in this file are ORIGINAL video times; dead-air cuts are mapped automatically.
"""
import json, math, os, re, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT, SEG_MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
PREVIEW = "--preview" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), "_tmp_din")
os.makedirs(TMP, exist_ok=True)
DY = 330                    # speaker shift down
BG = np.array([7, 7, 7], np.uint8)
TOP = 250                   # safe-zone top
SAFE_BOTTOM = 1580

# ------------------------------------------------------------------ palette & fonts
CREAM = (255, 248, 238)
INK = (36, 26, 22)
YELLOW = (255, 210, 63)
AMBER = (245, 166, 35)
TEAL = (22, 128, 120)
GREEN = (46, 158, 91)
CORAL = (226, 92, 80)
WHITE = (255, 255, 255)
PURPLE = (92, 70, 160)

FD = os.path.join(HERE, "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {
        "baloo": "Baloo2-ExtraBold.ttf", "baloo_sb": "Baloo2-SemiBold.ttf", "kalam": "Kalam-Bold.ttf",
        "pop": "Poppins-Bold.ttf", "pop_sb": "Poppins-SemiBold.ttf", "pop_xb": "Poppins-ExtraBold.ttf",
        "fredoka": "Fredoka-plain.ttf"}[name]), size)

# ------------------------------------------------------------------ dead-air cuts (pauses only; no words)
CUTS = [(522 / 30, 530 / 30), (564 / 30, 572 / 30), (618 / 30, 624 / 30), (850 / 30, 862 / 30),
        (1308 / 30, 1314 / 30), (1655 / 30, 1664 / 30)]
SRC_DUR = 60.92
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
    (0.00, 7.68, "Aap bhi usi situation mein hain ki aapka bachcha pehle bol raha tha, lekin ab bolna band kar diya hai? "
                 "Toh ye video aapke liye hai, kyunki ye 'wait karo' wali situation nahi hai."),
    (7.68, 13.34, "Jab bhi bachcha koi skill seekhe ya words bolna start kare, aur uske baad dheere dheere use khona shuru kar de, toh hum use"),
    (13.34, 17.42, "seriously lete hain. Par ghabraane ki zaroorat nahi hai, iske kai reasons ho sakte hain, jaise"),
    (17.54, 20.60, "therapy band ho gayi hai, screen time badh gaya hai ghar pe,"),
    (20.68, 25.58, "ya ghar ka environment thoda sa change hua, kaan mein koi infection ho gaya hai, jiski wajah se wo bolna band kar sakta hai. Lekin"),
    (25.58, 28.30, "agar bachche ke words ke saath saath"),
    (28.70, 32.28, "uska eye contact, naam pe response aur khelna kam hua hai,"),
    (32.28, 36.34, "toh phir aapko usko thoda sa seriously lene ki zaroorat hai. Is hafte aapko ye karna hai:"),
    (36.34, 43.60, "ek fresh speech assessment karwa lijiye, ek hearing test karwa lijiye, aur 15 minutes ke liye screen time ko kam kar dein, bachche ke saath mein baitho,"),
    (43.80, 47.90, "bachche ke saath khelo, aur jo bhi awaaz nikaale, use repeat karo aur celebrate karo."),
    (47.90, 50.66, "Kyunki jitna jaldi specific reason samajh mein aayega,"),
    (50.66, 55.15, "utna jaldi hi aapko sahi help mil payegi. Agar aapke bachche ke saath mein kuch aisa hua hai,"),
    (55.45, 60.92, "toh kindly nazdeeki ek speech therapist se mil lijiye, aur ye video us parents ko zaroor bhejiye jinko iski zaroorat hai."),
]
KEYWORDS = {"bachcha", "bol", "bolna", "band", "wait", "skill", "words", "khona", "seriously", "ghabraane", "reasons",
            "therapy", "screen", "environment", "change", "kaan", "infection", "eye", "contact", "naam", "response",
            "khelna", "hafte", "speech", "assessment", "hearing", "test", "15", "minutes", "khelo", "awaaz", "repeat",
            "celebrate", "jaldi", "reason", "help", "therapist", "zaroor", "bhejiye"}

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

# ------------------------------------------------------------------ sprites
def build_question():
    """H1 + H3: series label + yellow parent-question box (full hook, visible from frame 1)."""
    cw = 980
    pill_f = F("pop", 30)
    lab = "PARENTS KE SAWAAL  \u00b7  DAY 1"
    pw = int(pill_f.getlength(lab)) + 100
    pill = rounded((pw, 58), 29, (255, 255, 255, 240))
    pill.alpha_composite(chat_icon(34), (22, 12))
    ImageDraw.Draw(pill).text((66, 29), lab, font=pill_f, fill=INK, anchor="lm")
    qf = F("baloo", 70)
    l1, l2 = "“Bachcha pehle bolta tha…", "ab nahi bolta?”"
    sub_f = F("pop_sb", 34)
    sub = "Ye wait karne wali baat nahi hai"
    box_h = 36 + 76 * 2 + 14 + 48 + 30
    box = rounded((cw, box_h), 34, YELLOW + (255,))
    d = ImageDraw.Draw(box)
    d.text((cw // 2, 36 + 38), l1, font=qf, fill=INK, anchor="mm")
    d.text((cw // 2, 36 + 76 + 38), l2, font=qf, fill=INK, anchor="mm")
    d.rounded_rectangle([cw // 2 - 300, 36 + 152 + 10, cw // 2 + 300, 36 + 152 + 62], 26, fill=INK + (255,))
    d.text((cw // 2, 36 + 152 + 36), sub, font=sub_f, fill=YELLOW, anchor="mm")
    # speech-bubble tail pointing down-left (a parent asking)
    tail = Image.new("RGBA", (cw, box_h + 40), (0, 0, 0, 0))
    tail.alpha_composite(box)
    ImageDraw.Draw(tail).polygon([(120, box_h - 2), (190, box_h - 2), (110, box_h + 36)], fill=YELLOW + (255,))
    boxs, bpad = with_shadow(tail, op=120)
    return pill, boxs, bpad

def build_behind_title():
    f = F("pop_xb", 190)
    txt = "SAWAAL"
    w = int(f.getlength(txt)) + 40
    im = Image.new("RGBA", (w, 300), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w // 2, 150), txt, font=f, fill=(255, 210, 63, 95), anchor="mm")
    return im

def build_answer_tag():
    f = F("pop", 32)
    txt = "SPEECH THERAPIST KA JAWAB"
    w = int(f.getlength(txt)) + 110
    p = rounded((w, 62), 31, TEAL + (245,))
    p.alpha_composite(steth_icon(40), (24, 11))
    ImageDraw.Draw(p).text((78, 31), txt, font=f, fill=WHITE, anchor="lm")
    return with_shadow(p, op=90, pad=30)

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

def build_sticky():
    w, h = 640, 230
    note = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(note)
    d.rectangle([0, 0, w - 1, h - 1], fill=(255, 236, 150, 255))
    d.polygon([(w - 50, h), (w, h - 50), (w, h)], fill=(236, 210, 110, 255))
    f = F("kalam", 76)
    d.text((40, 40), "Ghabraiye mat", font=f, fill=INK)
    d.text((40, 132), "reasons kai ho sakte hain", font=F("kalam", 38), fill=(120, 80, 40))
    note.alpha_composite(heart(50), (int(40 + f.getlength("Ghabraiye mat") + 18), 66))
    note.alpha_composite(Image.new("RGBA", (180, 46), (255, 255, 255, 150)), ((w - 180) // 2, 0))
    note, _ = with_shadow(note, op=130, off=(6, 14))
    return note.rotate(-3, resample=Image.BICUBIC, expand=True)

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

def build_save():
    cw, row_h = 980, 72
    items = ["Words kam hue? *Wait mat karo*", "*Speech assessment* + *hearing test*", "Roz *15 min*: screen off, sirf baat"]
    ch = 28 + 60 + 14 + row_h * 3 + 18
    card = rounded((cw, ch), 36, (255, 255, 255, 250))
    d = ImageDraw.Draw(card)
    s = 4; bm = Image.new("RGBA", (34 * s, 46 * s), (0, 0, 0, 0))
    ImageDraw.Draw(bm).polygon([(0, 0), (34 * s, 0), (34 * s, 46 * s), (17 * s, 33 * s), (0, 46 * s)], fill=TEAL + (255,))
    card.alpha_composite(bm.resize((34, 46), Image.LANCZOS), (40, 36))
    d.text((92, 28 + 30), "SAVE THIS", font=F("pop_xb", 46), fill=TEAL, anchor="lm")
    d.text((cw - 40, 28 + 30), "baad mein kaam aayega", font=F("kalam", 34), fill=(120, 100, 95), anchor="rm")
    base, pad = with_shadow(card, op=120)
    rows = []
    nf, f = F("pop_xb", 30), F("pop_sb", 38)
    for i, it in enumerate(items):
        r = Image.new("RGBA", (cw - 80, row_h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(r)
        rd.ellipse([0, 11, 48, 59], fill=TEAL)
        rd.text((24, 35), str(i + 1), font=nf, fill=WHITE, anchor="mm")
        rich(rd, 70, 12, parse(it), f, INK, TEAL)
        rows.append((r, pad + 40, pad + 28 + 60 + 14 + i * row_h))
    return base, rows

def build_comment():
    cw, ch = 980, 330
    card = rounded((cw, ch), 38, YELLOW + (255,))
    d = ImageDraw.Draw(card)
    f1, fk = F("baloo", 64), F("pop_xb", 62)
    a, kw = "Comment ", "SESSION"
    kw_w = fk.getlength(kw) + 48
    x = (cw - (f1.getlength(a) + kw_w)) / 2; y = 34
    d.text((x, y + 2), a, font=f1, fill=INK); x += f1.getlength(a)
    d.rounded_rectangle([x, y - 4, x + kw_w, y + 82], 22, fill=INK)
    d.text((x + kw_w / 2, y + 39), kw, font=fk, fill=YELLOW, anchor="mm")
    d.text((cw // 2, 160), "main DM karke assessment mein help karungi", font=F("pop_sb", 36), fill=(70, 55, 15), anchor="mm")
    sf = F("pop", 36)
    st = "Share karo kisi aise parent ko"
    pw = int(sf.getlength(st)) + 120
    d.rounded_rectangle([(cw - pw) // 2, 222, (cw + pw) // 2, 292], 35, fill=WHITE)
    d.text(((cw - pw) // 2 + 38, 257), st, font=sf, fill=INK, anchor="lm")
    card.alpha_composite(heart(40), (int((cw + pw) // 2 - 66), 237))
    return with_shadow(card, op=130)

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
    lib = {"pop": sfx_pop(), "ding": sfx_ding(), "whoosh": sfx_whoosh()}
    gain = {"pop": 0.15, "ding": 0.10, "whoosh": 0.08}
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

# ------------------------------------------------------------------ main
def main():
    words = word_times()
    caps = chunk_captions(words)
    json.dump([(round(a, 2), round(b, 2), "".join(t for t, _ in s)) for a, b, s in caps],
              open(os.path.join(TMP, "captions.json"), "w"), indent=1, ensure_ascii=False)
    cap_spr = [build_caption(s) for _, _, s in caps]
    N = o2n
    fw = lambda tok, after=0.0: N(find(words, tok, after))

    T = dict(
        q=(0.0, N(7.55)),
        answer_tag=(N(7.75), N(13.2)),
        glass1=(N(8.0), N(13.25)),
        sticky=(N(14.2), N(17.35)),
        reasons=(N(17.5), N(25.5)),
        r_ticks=[fw("therapy") - 0.05, fw("screen") - 0.05, fw("environment") - 0.15, fw("kaan") - 0.05],
        warn=(fw("eye") - 0.55, N(34.3)),
        w_ticks=[fw("eye") - 0.05, fw("naam") - 0.05, fw("khelna") - 0.05],
        todo=(fw("fresh") - 0.55, N(47.85)),
        t_ticks=[fw("fresh") - 0.05, fw("hearing") - 0.05, fw("15") - 0.05, fw("awaaz") - 0.1],
        glass2=(N(48.0), N(52.9)),
        save=(N(53.0), OUT_DUR - 3.05),
        comment=(OUT_DUR - 3.0, OUT_DUR),
    )
    ZMAX = 1.09
    ZOOMS = [(fw("seriously") - 0.1, 0.35, N(15.2), 0.45),
             (N(28.70), 0.0, N(31.9), 0.45),               # hard punch hides the 28.3s jump cut
             (fw("jitna") - 0.05, 0.35, N(50.6), 0.45)]
    ANCHOR = (540, 1420)   # chin line after the shift -> face grows upward, never into captions

    def zoom_at(t):
        z = 1.0
        for s, ri, h, ro in ZOOMS:
            if s <= t <= h + ro:
                v = ease((t - s) / ri) if ri and t < s + ri else (1.0 if t <= h else 1 - ease((t - h) / ro))
                z = max(z, 1 + (ZMAX - 1) * v)
        return z

    pill, qbox, qpad = build_question()
    behind = build_behind_title()
    ans, _ = build_answer_tag()
    g1, g1m = build_glass([("*Bolna kam ho gaya?*", F("baloo", 64), INK, CORAL, 78),
                           ("= assessment karwao", F("pop", 50), INK, TEAL, 70),
                           ("skill seekh ke kho de, toh seriously lo", F("pop_sb", 34), (70, 60, 55), TEAL, 50)], 250)
    g2, g2m = build_glass([("Jitna *jaldi* reason pata chalega,", F("pop", 46), INK, TEAL, 64),
                           ("utna *jaldi* sahi help milegi", F("baloo", 60), INK, TEAL, 70)], 190)
    sticky = build_sticky()
    reasons = build_list("Kuch common reasons", ["*Therapy* / practice band ho gayi", "*Screen time* badh gaya",
                                                 "Ghar mein bada *change*", "*Kaan* mein infection / sunne mein dikkat"],
                         icon_tick, TEAL)
    warn = build_list("Dhyan dein agar saath-saath…", ["*Eye contact* kam hua", "*Naam* pe response nahi",
                                                             "*Khelna* / gestures bhi kam hue"],
                      icon_cross, CORAL, outline=CORAL + (255,))
    todo = build_list("Is hafte ye karo", ["Fresh *speech assessment*", "*Hearing test* karwao",
                                           "Roz *15 min*: screen kam, sirf baat", "Har awaaz: *repeat + celebrate*"],
                      icon_tick, GREEN)
    save_base, save_rows = build_save()
    comment, _ = build_comment()

    events = [(T[k][0], "pop") for k in ("answer_tag", "sticky", "reasons", "warn", "todo", "glass2", "save", "comment")]
    events += [(t, "ding") for t in T["r_ticks"] + T["t_ticks"]] + [(t, "pop") for t in T["w_ticks"]]
    events += [(s - (0.12 if ri else 0.18), "whoosh") for s, ri, _, _ in ZOOMS]
    audio = build_audio(events)
    person_mask = make_segmenter()

    b = [0.0]
    for a, c in CUTS: b += [a, c]
    b.append(SRC_DUR + 1)
    segs = list(zip(b[0::2], b[1::2]))
    fc = [f"[0:v]trim={a}:{c},setpts=PTS-STARTPTS[v{i}]" for i, (a, c) in enumerate(segs)]
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,scale=1080:1920:flags=lanczos,"
              "colorbalance=rs=0.02:gs=0.005:bs=-0.025:rm=0.015:bm=-0.02,eq=contrast=1.03:saturation=1.04:gamma=1.02,format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264",
                            "-preset", "veryfast" if PREVIEW else "slow", "-crf", "26" if PREVIEW else "17",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    cx = lambda spr: (W - spr.width) / 2
    for fi in range(NFRAMES):
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = fi / FPS
        frame = reframe(np.frombuffer(buf, np.uint8).reshape(H, W, 3))
        z = zoom_at(t)
        if z > 1.0005:
            ax, ay = ANCHOR
            frame = cv2.warpAffine(frame, np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]]), (W, H),
                                   flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

        # ---- intro: H2 behind head + H1/H3 parent question (visible from the first frame)
        q0, q1 = T["q"]
        a = env(t, q0, q1, fin=0, fout=0.35)
        if a > 0:
            m = person_mask(frame)
            layer = np.zeros((H, W, 4), np.uint8)
            arr = np.asarray(behind); tx, ty = int(cx(behind)), 575
            layer[ty:ty + arr.shape[0], tx:tx + arr.shape[1]] = arr
            al = layer[..., 3:4].astype(np.float32) / 255 * a * (1 - m[..., None])
            frame = (frame * (1 - al) + layer[..., :3] * al).astype(np.uint8)
            blit(frame, pill, cx(pill), TOP + 4, a)
            blit(frame, qbox, cx(qbox), TOP + 64 - qpad - 12 * (1 - a), a)

        # ---- answer tag + glass 1
        a = env(t, *T["answer_tag"])
        if a > 0:
            blit(frame, ans, cx(ans), TOP - 26, a, 0.9 + 0.1 * ease_out_back((t - T["answer_tag"][0]) / 0.35))
        for key, spr, msk, y in (("glass1", g1, g1m, TOP + 80), ("glass2", g2, g2m, TOP + 60)):
            t0, t1 = T[key]
            a = env(t, t0, t1, fin=0.4)
            if a <= 0: continue
            gx, gy = (W - GLASS_W) // 2, int(y + 18 * (1 - ease((t - t0) / 0.4)))
            gh = msk.shape[0]
            reg = frame[gy:gy + gh, gx:gx + GLASS_W].astype(np.float32)
            frost = cv2.GaussianBlur(reg, (0, 0), 20) * 0.12 + 255 * 0.86
            mm = msk[..., None] * a
            frame[gy:gy + gh, gx:gx + GLASS_W] = (reg * (1 - mm) + frost * mm).astype(np.uint8)
            blit(frame, spr, gx, gy, a)
            if key == "glass2":
                pass

        # ---- sticky note
        t0, t1 = T["sticky"]
        a = env(t, t0, t1)
        if a > 0:
            blit(frame, sticky, cx(sticky), TOP + 10 - 20 * (1 - ease_out_back((t - t0) / 0.45)), a,
                 0.85 + 0.15 * ease_out_back((t - t0) / 0.45))

        # ---- lists (reasons / warning / to-do)
        for key, ticks in (("reasons", "r_ticks"), ("warn", "w_ticks"), ("todo", "t_ticks")):
            base, rows, icon, _pad = {"reasons": reasons, "warn": warn, "todo": todo}[key]
            t0, t1 = T[key]
            a = env(t, t0, t1)
            if a <= 0: continue
            by = TOP - 34
            blit(frame, base, cx(base), by, a, 0.95 + 0.05 * ease_out_back((t - t0) / 0.35))
            for (row, rx, ry), tt in zip(rows, T[ticks]):
                ra = env(t, tt, t1, fin=0.22) * a
                if ra <= 0: continue
                k = ease_out_back((t - tt) / 0.3)
                blit(frame, row, cx(base) + rx + 28 * (1 - min(1, k)), by + ry, ra)
                blit(frame, icon, cx(base) + rx, by + ry + 10, ra, max(0.01, k))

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

        # ---- captions on a dark band, below the chin
        for (c0, c1, _), spr in zip(caps, cap_spr):
            if c0 <= t < c1:
                k = ease_out_back((t - c0) / 0.16)
                al = 1.0 if c0 == 0 else min(1, (t - c0) / 0.08 + 0.25)
                blit(frame, spr, 520 - spr.width / 2, 1490 - spr.height / 2, al, 1.0 if c0 == 0 else 0.92 + 0.08 * k)
                break

        enc.stdin.write(frame.tobytes())
        if fi % 300 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s")

if __name__ == "__main__":
    main()
