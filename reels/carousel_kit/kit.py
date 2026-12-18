"""Shared kit for the 100 Din carousels (look of the creator's reference cover art: cream paper, bubbly multicolour
words with a black outline, stars + music notes, Microsoft Fluent Emoji 3D icons (MIT) in ./assets)."""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1350
FD = os.path.join(HERE, "..", "din_regression", "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {"baloo": "Baloo2-ExtraBold.ttf", "baloo_sb": "Baloo2-SemiBold.ttf",
        "pop": "Poppins-Bold.ttf", "pop_xb": "Poppins-ExtraBold.ttf", "pop_sb": "Poppins-SemiBold.ttf",
        "kalam": "Kalam-Bold.ttf"}[name]), size)

CREAM = (255, 247, 228); INK = (28, 22, 20); WHITE = (255, 255, 255)
PINK = (241, 84, 150); YEL = (255, 202, 40); ORANGE = (250, 140, 60); CORAL = (240, 92, 82)
TEAL = (38, 196, 150); PURPLE = (150, 100, 222); BLUE = (70, 140, 235)
RAINBOW = [PINK, YEL, ORANGE, CORAL, TEAL, PURPLE]
N = 7
DIN = "9"            # set by each carousel: kit.DIN = "11"

def icon(name, size):
    return Image.open(os.path.join(HERE, "assets", name + "_3d.png")).convert("RGBA").resize((size, size), Image.LANCZOS)

def shadow(layer, blur=12, op=90, off=(0, 8)):
    p = 40
    big = Image.new("RGBA", (layer.width + 2 * p, layer.height + 2 * p), (0, 0, 0, 0)); big.alpha_composite(layer, (p, p))
    a = big.split()[3].point(lambda v: v * op // 255)
    sh = Image.new("RGBA", big.size, (0, 0, 0, 0)); sh.paste((70, 45, 20, 255), off, a)
    out = sh.filter(ImageFilter.GaussianBlur(blur)); out.alpha_composite(big)
    return out, p

def put(img, layer, x, y, **kw):
    s, p = shadow(layer, **kw); img.alpha_composite(s, (int(x) - p, int(y) - p))

# ---------------------------------------------------------------- doodles (stars + music notes, like the cover art)
def star(d, cx, cy, r, col, w=4):
    pts = [(cx + r * (1 if i % 2 == 0 else .45) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + r * (1 if i % 2 == 0 else .45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=col, outline=INK, width=w)

def sparkle(d, cx, cy, r, col, w=3):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * .28
        a = -math.pi / 2 + i * math.pi / 4
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col, outline=INK, width=w)

def note(d, x, y, s, col, double=False):
    w = max(3, s // 12)
    heads = [(x, y + s)] + ([(x + s * .8, y + s * .85)] if double else [])
    for hx, hy in heads:
        d.ellipse([hx - s * .28, hy - s * .2, hx + s * .28, hy + s * .2], fill=col, outline=INK, width=w)
        d.line([(hx + s * .26, hy), (hx + s * .26, hy - s * .95)], fill=INK, width=w + 2)
        d.line([(hx + s * .26, hy), (hx + s * .26, hy - s * .95)], fill=col, width=w - 1)
    if double:
        a, b = (x + s * .26, y + s * .05), (x + s * 1.06, y - s * .1)
        d.line([a, b], fill=INK, width=w * 3 + 2); d.line([a, b], fill=col, width=w * 3 - 3)
    else:
        d.line([(x + s * .26, y + s * .05), (x + s * .6, y + s * .35)], fill=INK, width=w + 2)

def doodles(img, seed, spots):
    d = ImageDraw.Draw(img); rng = random.Random(seed)
    for k, (x, y) in enumerate(spots):
        kind = k % 4; col = RAINBOW[rng.randrange(6)] if k % 3 else YEL
        if kind == 0: star(d, x, y, rng.randint(22, 34), col)
        elif kind == 1: sparkle(d, x, y, rng.randint(16, 24), col)
        elif kind == 2: note(d, x, y, rng.randint(40, 52), col, double=bool(rng.random() < .5))
        else: star(d, x, y, rng.randint(16, 24), BLUE if k % 2 else col)

# ---------------------------------------------------------------- bubbly multicolour headline
def bubbly(lines, size, cols=None, maxw=960, stroke=None, lh=1.02):
    """lines: list of list of words. Each word gets its own colour with a thick black outline."""
    f = F("baloo", size)
    while max(f.getlength(" ".join(l)) for l in lines) > maxw: f = F("baloo", f.size - 4)
    sw = stroke or max(5, f.size // 11)
    sp = f.getlength(" ")
    lw = [sum(f.getlength(w) for w in l) + sp * (len(l) - 1) for l in lines]
    w = int(max(lw)) + 2 * sw + 20; hh = int(f.size * lh)
    im = Image.new("RGBA", (w, hh * len(lines) + 2 * sw + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = 0
    for i, l in enumerate(lines):
        x = (w - lw[i]) / 2; y = sw + 10 + i * hh + hh * 0.5
        for word in l:
            c = (cols[k] if cols else RAINBOW[k % 6]); k += 1
            d.text((x, y), word, font=f, fill=c, anchor="lm", stroke_width=sw, stroke_fill=INK)
            # glossy highlight: thin light line across the top of the letters
            x += f.getlength(word) + sp
    return im

def text(d, xy, s, font, fill=INK, anchor="la", **kw): d.text(xy, s, font=font, fill=fill, anchor=anchor, **kw)

def wrap(s, font, maxw):
    out, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if cur and font.getlength(t) > maxw: out.append(cur); cur = w
        else: cur = t
    return out + [cur]

def card(w, h, fill=WHITE, r=36, outline=INK, width=5):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=fill, outline=outline, width=width)
    return im

def pill(s, font, fill, ink=WHITE, padx=30, h=66, outline=INK):
    w = int(font.getlength(s)) + 2 * padx
    im = card(w, h, fill, r=h // 2, outline=outline, width=4)
    ImageDraw.Draw(im).text((w / 2, h / 2 + 2), s, font=font, fill=ink, anchor="mm")
    return im

# ---------------------------------------------------------------- page chrome
def base(seed, spots):
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    # soft paper blobs
    bl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(bl)
    bd.ellipse([-180, -200, 260, 220], fill=(255, 226, 170, 255)); bd.ellipse([W - 260, H - 300, W + 200, H + 160], fill=(205, 238, 226, 255))
    img.alpha_composite(bl.filter(ImageFilter.GaussianBlur(2)))
    doodles(img, seed, spots)
    return img

def chrome(img, idx, swipe=True):
    d = ImageDraw.Draw(img)
    p = pill(f"DIN {DIN} / 100", F("pop_xb", 26), INK, YEL, padx=22, h=50, outline=INK)
    img.alpha_composite(p, (44, 40))
    text(d, (W - 44, 65), "Parent Talk Challenge", F("pop_sb", 26), TEAL, anchor="rm")
    text(d, (48, H - 62), "with Drishti", F("kalam", 34), TEAL, anchor="lm")
    for i in range(N):
        cx = W / 2 - (N - 1) * 13 + i * 26
        r = 8 if i == idx else 6
        d.ellipse([cx - r, H - 62 - r, cx + r, H - 62 + r], fill=PINK if i == idx else (205, 190, 170))
    if swipe:
        text(d, (W - 100, H - 62), "swipe", F("pop_xb", 28), INK, anchor="rm")
        x0 = W - 88; d.line([(x0, H - 62), (x0 + 36, H - 62)], fill=INK, width=5)
        d.polygon([(x0 + 44, H - 62), (x0 + 28, H - 73), (x0 + 28, H - 51)], fill=INK)

def save(img, out, i, name):
    p = os.path.join(out, f"{i:02d}_{name}.jpg"); img.convert("RGB").save(p, quality=94); return p

def contact_sheet(paths, out):
    sheet = Image.new("RGB", (4 * 280 + 5 * 10, 2 * 350 + 3 * 10), (240, 240, 240))
    for i, p in enumerate(paths):
        sheet.paste(Image.open(p).resize((280, 350), Image.LANCZOS), (10 + (i % 4) * 290, 10 + (i // 4) * 360))
    sheet.save(os.path.join(out, "_preview_sheet.jpg"), quality=90)

def bubble(text, font, fill=WHITE, ink=INK, tail="left", padx=40, h=None):
    """speech bubble with tail"""
    w = int(font.getlength(text)) + 2 * padx; h = h or int(font.size * 1.9)
    im = Image.new("RGBA", (w, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tx = 60 if tail == "left" else w - 60
    d.polygon([(tx - 26, h - 6), (tx + 26, h - 6), (tx + (-30 if tail == "left" else 30), h + 36)], fill=fill, outline=INK, width=5)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2 if h < 140 else 40, fill=fill, outline=INK, width=5)
    d.rectangle([tx - 22, h - 12, tx + 22, h - 2], fill=fill)
    d.text((w / 2, h / 2 + 3), text, font=font, fill=ink, anchor="mm")
    return im

def icon_cover(din, tag, lines, cols, icons, seed, sub="Swipe karo, 30 sec ka tip"):
    """cover without a photo: bubbly headline over a 3D icon cluster"""
    global DIN; DIN = din
    img = base(seed, [(80, 250), (1000, 240), (90, 560), (990, 600), (130, 1080), (960, 1060), (540, 1180)])
    p = pill(f"DIN {din} of 100 · {tag}", F("pop_xb", 32), INK, YEL, padx=30, h=62)
    img.alpha_composite(p, ((W - p.width) // 2, 60))
    hl = bubbly(lines, 150, cols=cols, maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 150))
    for name, x, y, s in icons:
        put(img, icon(name, s), x, y, op=110, blur=16, off=(0, 14))
    sp = pill(sub, F("pop_xb", 32), WHITE, INK, padx=34, h=70)
    put(img, sp, (W - sp.width) / 2, H - 150, op=120)
    d = ImageDraw.Draw(img)
    text(d, (48, H - 50), "with Drishti", F("kalam", 34), TEAL, anchor="lm")
    return img

def task_slide(din, idx, title_lines, title_cols, hero, big_lines, big_cols, steps, seed, cta="SAVE karo, taaki yaad rahe"):
    img = base(seed, [(990, 220), (90, 240), (1000, 1120), (80, 1010)])
    hl = bubbly(title_lines, 140, cols=title_cols, maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    put(img, icon(hero, 230), 90, 330, op=110)
    t5 = bubbly(big_lines, 92, cols=big_cols, maxw=600)
    img.alpha_composite(t5, (360, 330))
    y = 640
    for s_ in steps:
        c = card(880, 96, WHITE, r=28); cd = ImageDraw.Draw(c)
        cd.rounded_rectangle([28, 22, 80, 74], 10, outline=INK, width=5)
        cd.line([(38, 48), (52, 62), (74, 32)], fill=TEAL, width=8)
        f = F("pop_xb", 36)
        while f.getlength(s_) > 740: f = F("pop_xb", f.size - 2)
        cd.text((108, 49), s_, font=f, fill=INK, anchor="lm")
        put(img, c, (W - 880) / 2, y, op=70, blur=8, off=(0, 5)); y += 114
    c = pill(cta, F("pop_xb", 34), TEAL, WHITE, padx=36, h=78)
    put(img, c, (W - c.width) / 2, 1110)
    chrome(img, idx); return img

def next_slide(nxt, line, hero, idx, seed, follow=None):
    img = base(seed, [(980, 230), (100, 250), (990, 820), (90, 860)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Kal:", "Din", nxt]], 150, cols=[WHITE, PINK, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 140))
    put(img, icon(hero, 210), (W - 210) / 2, 380, op=110)
    fb = F("pop_xb", 50); y = 620
    for ln in wrap(line, fb, 860):
        text(d, (W / 2, y), ln, fb, INK, anchor="ma"); y += 66
    fol = pill(follow or f"FOLLOW karo, Din {nxt} miss na ho!", F("pop_xb", 40), PINK, WHITE, padx=44, h=96)
    put(img, fol, (W - fol.width) / 2, max(800, y + 40), op=130)
    c = card(860, 170, WHITE); cd = ImageDraw.Draw(c)
    cd.text((430, 58), "Kisi parent ko bhejo", font=F("pop_xb", 42), fill=INK, anchor="mm")
    cd.text((430, 118), "jinke bachche ko bolna sikhana hai", font=F("pop_sb", 32), fill=(90, 75, 60), anchor="mm")
    put(img, c, (W - 860) / 2, max(950, y + 190))
    chrome(img, idx, swipe=False); return img


# ---------------------------------------------------------------- shared pieces for "child says -> you say" slides
def exchange(img, y, kid, you, ic=None, you_col=YEL, mark=None):
    """two rows in a card: child's word (small grey bubble), then your reply (big coloured bubble) + optional 3D icon"""
    c = card(940, 300, WHITE); cd = ImageDraw.Draw(c)
    cd.text((36, 44), "Bachcha:", font=F("pop_xb", 30), fill=(120, 100, 85), anchor="lm")
    kb = bubble(kid, F("baloo", 50), (230, 230, 240), INK, tail="left", padx=30, h=84)
    c.alpha_composite(kb, (200, 6))
    cd.text((36, 196), "Aap:", font=F("pop_xb", 30), fill=(120, 100, 85), anchor="lm")
    fsz = 62; f = F("baloo", fsz)
    while f.getlength(you) + 80 > 940 - 140 - (170 if ic else 30): fsz -= 2; f = F("baloo", fsz)
    yb = bubble(you, f, you_col, INK, tail="left", padx=36, h=110)
    c.alpha_composite(yb, (130, 140))
    if ic: c.alpha_composite(icon(ic, 140), (940 - 160, 130))
    if mark: c.alpha_composite(icon(mark, 80), (940 - 100, 16))
    put(img, c, (W - 940) / 2, y)

def two_tone(img, y, black, pink, size=44, gap=16):
    d = ImageDraw.Draw(img); fb = F("pop_xb", size)
    for ln in black: text(d, (W / 2, y), ln, fb, INK, anchor="ma"); y += int(size * 1.36)
    y += gap
    for ln in pink: text(d, (W / 2, y), ln, fb, PINK, anchor="ma"); y += int(size * 1.36)
    return y
