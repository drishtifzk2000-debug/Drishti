"""Carousel: 100 Din Parent Talk Challenge — Din 9: Playtime ("ek toy, 3 words").
7 slides, 1080x1350 (Instagram 4:5). Look follows the creator's own cover art: cream paper, bubbly multicolour
words with a black outline, hand-drawn stars and music notes. Icons: Microsoft Fluent Emoji 3D (MIT).

Usage: python3 make_carousel.py <cover_photo.png> <out_dir>
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PHOTO, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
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
    p = pill("DIN 9 / 100", F("pop_xb", 26), INK, YEL, padx=22, h=50, outline=INK)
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

def save(img, i, name):
    p = os.path.join(OUT, f"{i:02d}_{name}.jpg"); img.convert("RGB").save(p, quality=94); return p

# ================================================================ slides
def s1_cover():
    src = Image.open(PHOTO).convert("RGB")
    sw = src.width; top = int(src.height * 0.265)
    ph_h = 880
    crop = src.crop((0, top, sw, top + int(sw * ph_h / W))).resize((W, ph_h), Image.LANCZOS)
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    img.paste(crop, (0, H - ph_h))
    d = ImageDraw.Draw(img)
    # wavy edge between paper and photo
    pts = [(x, H - ph_h - 6 + 10 * math.sin(x / 60)) for x in range(0, W + 1, 10)]
    d.polygon([(0, 0), (W, 0)] + pts[::-1], fill=CREAM)
    d.line(pts, fill=INK, width=5)
    doodles(img, 9, [(70, 150), (1010, 140), (95, 330), (990, 330), (150, 60), (930, 60), (520, 40)])
    p = pill("DIN 9 of 100 · PLAYTIME", F("pop_xb", 30), INK, YEL, padx=28, h=58)
    img.alpha_composite(p, ((W - p.width) // 2, 34))
    hl = bubbly([["Ek", "Toy,"], ["3", "Words!"]], 150, cols=[PINK, YEL, ORANGE, TEAL], maxw=860)
    img.alpha_composite(hl, ((W - hl.width) // 2, 92))
    sub = pill("Swipe: 5 min ka playtime trick", F("pop_xb", 30), WHITE, INK, padx=30, h=62)
    put(img, sub, (W - sub.width) / 2, H - 120, op=120)
    put(img, icon("soccer_ball", 170), 836, H - ph_h + 60, op=120)
    return img

def s2_one_toy():
    img = base(21, [(980, 210), (90, 1000), (1000, 760), (140, 640), (960, 1080)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Aaj", "sirf"], ["EK", "toy", "lo"]], 128, cols=[WHITE, WHITE, PINK, YEL, TEAL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 130))
    text(d, (W / 2, 530), "jaise, ek BALL", F("pop_xb", 52), INK, anchor="mm")
    ball = icon("soccer_ball", 380)
    put(img, ball, (W - 380) / 2, 600, op=110, blur=18, off=(0, 18))
    # spin lines
    c = card(820, 120, (255, 236, 200))
    ImageDraw.Draw(c).text((410, 60), "Ek toy = poora dhyaan ek cheez pe", font=F("pop_xb", 34), fill=INK, anchor="mm")
    put(img, c, (W - 820) / 2, 1060)
    chrome(img, 1); return img

def s3_three_words():
    img = base(33, [(990, 200), (80, 260), (1000, 1110), (70, 1100)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Sirf", "3", "words", "bolo"]], 110, cols=[WHITE, PINK, TEAL, YEL], maxw=960)
    img.alpha_composite(hl, ((W - hl.width) // 2, 120))
    rows = [("Ball.", "बॉल", PINK, "soccer_ball", "dikhao aur naam bolo"),
            ("Roll.", "रोल", YEL, "repeat_button", "ball ghumao, saath mein bolo"),
            ("Catch.", "कैच", TEAL, "party_popper", "pakdo aur khush ho jao!")]
    y = 330
    for i, (w_, hi, col, ic, sub) in enumerate(rows):
        c = card(900, 230, WHITE)
        cd = ImageDraw.Draw(c)
        cd.ellipse([28, 28, 92, 92], fill=INK); cd.text((60, 61), str(i + 1), font=F("pop_xb", 38), fill=YEL, anchor="mm")
        wl = bubbly([[w_]], 104, cols=[col], maxw=420)
        c.alpha_composite(wl, (108, 10))
        cd.text((126, 172), sub, font=F("pop_sb", 32), fill=(90, 75, 60), anchor="lm")
        cd.text((560, 82), hi, font=F("baloo", 58), fill=CORAL, anchor="lm")
        c.alpha_composite(icon(ic, 170), (705, 30))
        put(img, c, (W - 900) / 2, y); y += 262
    chrome(img, 2); return img

def s4_repeat():
    img = base(45, [(990, 220), (90, 230), (1000, 980), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Baar", "baar"], ["bolo!"]], 140, cols=[ORANGE, PURPLE, PINK], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    # 10x counter of "Ball!"
    f = F("baloo", 44)
    for i in range(10):
        r_, c_ = divmod(i, 5)
        x = 95 + c_ * 182; y = 520 + r_ * 120
        b = card(160, 92, RAINBOW[i % 6], r=46, width=4)
        ImageDraw.Draw(b).text((80, 48), "Ball!", font=f, fill=INK if RAINBOW[i % 6] in (YEL, TEAL) else WHITE, anchor="mm")
        put(img, b, x, y, op=70, blur=8, off=(0, 5))
    big = bubbly([["10x"]], 120, cols=[YEL])
    img.alpha_composite(big, (W - big.width - 40, 380))
    c = card(900, 300, (255, 236, 200))
    cd = ImageDraw.Draw(c); fb = F("pop_xb", 40); y = 44
    for ln in ["Bachche ko ek hi word", "10 baar sunna padta hai,"]:
        cd.text((470, y), ln, font=fb, fill=INK, anchor="ma"); y += 56
    y += 14
    for ln in ["tab wo bolne ki", "koshish karta hai."]:
        cd.text((470, y), ln, font=fb, fill=PINK, anchor="ma"); y += 56
    c.alpha_composite(icon("ear", 130), (20, 150))
    put(img, c, (W - 900) / 2, 800)
    chrome(img, 3); return img

def s5_less_toys():
    img = base(57, [(990, 230), (90, 240), (1000, 1100), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Kam", "toys,"], ["zyada", "baatein!"]], 128, cols=[TEAL, CORAL, YEL, PINK], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    # left: pile of toys (crossed)   right: one ball + speech bubbles
    L = card(440, 520, (255, 232, 226)); R = card(440, 520, (220, 245, 232))
    for ic, x, y, s in (("teddy_bear", 30, 120, 180), ("racing_car", 220, 110, 180), ("kite", 40, 290, 170),
                        ("puzzle_piece", 230, 280, 170), ("yo-yo", 160, 200, 150), ("basketball", 270, 30, 120)):
        L.alpha_composite(icon(ic, s), (x, y))
    ld = ImageDraw.Draw(L); ld.line([(60, 60), (380, 460)], fill=CORAL, width=22); ld.line([(380, 60), (60, 460)], fill=CORAL, width=22)
    ld.text((220, 490), "10 toys = confusion", font=F("pop_xb", 30), fill=INK, anchor="ms")
    R.alpha_composite(icon("soccer_ball", 210), (115, 190))
    for i, (s_, x, y) in enumerate((("Ball!", 40, 50), ("Roll!", 250, 90), ("Catch!", 150, 420 - 100))):
        b = pill(s_, F("baloo", 40), WHITE, INK, padx=24, h=70)
        R.alpha_composite(b, (x, y if i < 2 else 400 - 60))
    ImageDraw.Draw(R).text((220, 490), "1 toy = 3 words", font=F("pop_xb", 30), fill=INK, anchor="ms")
    put(img, L, 70, 470); put(img, R, 570, 470)
    c = pill("Baaki toys almari mein rakh do", F("pop_xb", 36), INK, YEL, padx=40, h=84)
    put(img, c, (W - c.width) / 2, 1060)
    chrome(img, 4); return img

def s6_task():
    img = base(69, [(990, 220), (90, 240), (1000, 1120), (80, 1010)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Aaj", "ka", "task"]], 140, cols=[PINK, YEL, TEAL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    clock = icon("alarm_clock", 230)
    put(img, clock, 90, 330, op=110)
    t5 = bubbly([["5", "minute"], ["try", "karo!"]], 96, cols=[ORANGE, ORANGE, PURPLE, PURPLE], maxw=600)
    img.alpha_composite(t5, (360, 330))
    steps = ["Ek toy lo (jaise ball)", "Sirf 3 words: Ball. Roll. Catch.", "Har word baar baar bolo", "Bachcha bole toh khush ho jao!"]
    y = 640
    for s_ in steps:
        c = card(880, 96, WHITE, r=28)
        cd = ImageDraw.Draw(c)
        cd.rounded_rectangle([28, 22, 80, 74], 10, outline=INK, width=5)
        cd.line([(38, 48), (52, 62), (74, 32)], fill=TEAL, width=8)
        cd.text((108, 49), s_, font=F("pop_xb", 36), fill=INK, anchor="lm")
        put(img, c, (W - 880) / 2, y, op=70, blur=8, off=(0, 5)); y += 114
    c = pill("SAVE karo, taaki yaad rahe", F("pop_xb", 34), TEAL, WHITE, padx=36, h=78)
    put(img, c, (W - c.width) / 2, 1110)
    chrome(img, 5); return img

def s7_next():
    img = base(81, [(980, 230), (100, 250), (990, 820), (90, 860), (540, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Kal:", "Din", "10"]], 150, cols=[WHITE, PINK, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 140))
    put(img, icon("warning", 200), (W - 200) / 2, 380, op=110)
    fb = F("pop_xb", 50); y = 610
    for ln in wrap("Wo galti jo parents karte hain", fb, 860):
        text(d, (W / 2, y), ln, fb, INK, anchor="ma"); y += 66
    fol = pill("FOLLOW karo, Din 10 miss na ho!", F("pop_xb", 40), PINK, WHITE, padx=44, h=96)
    put(img, fol, (W - fol.width) / 2, 800, op=130)
    c = card(860, 170, WHITE)
    cd = ImageDraw.Draw(c)
    cd.text((430, 58), "Kisi parent ko bhejo", font=F("pop_xb", 42), fill=INK, anchor="mm")
    cd.text((430, 118), "jinke bachche ko bolna sikhana hai", font=F("pop_sb", 32), fill=(90, 75, 60), anchor="mm")
    put(img, c, (W - 860) / 2, 950)
    chrome(img, 6, swipe=False); return img

paths = [save(s1_cover(), 1, "cover"), save(s2_one_toy(), 2, "ek_toy"), save(s3_three_words(), 3, "3_words"),
         save(s4_repeat(), 4, "baar_baar"), save(s5_less_toys(), 5, "kam_toys"), save(s6_task(), 6, "aaj_ka_task"),
         save(s7_next(), 7, "kal_din10")]
sheet = Image.new("RGB", (4 * 280 + 5 * 10, 2 * 350 + 3 * 10), (240, 240, 240))
for i, p in enumerate(paths):
    sheet.paste(Image.open(p).resize((280, 350), Image.LANCZOS), (10 + (i % 4) * 290, 10 + (i // 4) * 360))
sheet.save(os.path.join(OUT, "_preview_sheet.jpg"), quality=90)
print("\n".join(paths))
