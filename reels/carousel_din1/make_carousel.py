"""Carousel: 100 Din Parent Talk Challenge — Din 1: Khana khate waqt.
7 slides, 1080x1350 (Instagram 4:5).

Usage: python3 make_carousel.py <photo.jpg> <selfie_segmenter.tflite> <out_dir>
"""
import math, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PHOTO, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1350
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "din_regression", "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {
        "baloo": "Baloo2-ExtraBold.ttf", "baloo_sb": "Baloo2-SemiBold.ttf", "kalam": "Kalam-Bold.ttf",
        "pop": "Poppins-Bold.ttf", "pop_xb": "Poppins-ExtraBold.ttf", "pop_sb": "Poppins-SemiBold.ttf",
        "fred": "Fredoka-plain.ttf"}[name]), size)

YELLOW = (255, 210, 63); INK = (30, 22, 18); TEAL = (40, 170, 155); WHITE = (255, 255, 255)
CREAM = (255, 247, 232); CORAL = (236, 98, 80); GREEN = (60, 170, 100); SOFT = (255, 233, 186)
N_SLIDES = 7

# ---------------------------------------------------------------- helpers
def shadowed(layer, blur=14, op=120, off=(0, 8)):
    a = layer.split()[3].point(lambda v: v * op // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", layer.size, (60, 40, 20, 255)), off, a)
    out = sh.filter(ImageFilter.GaussianBlur(blur)); out.alpha_composite(layer)
    return out

def pad(layer, p=40):
    o = Image.new("RGBA", (layer.width + 2 * p, layer.height + 2 * p), (0, 0, 0, 0))
    o.alpha_composite(layer, (p, p)); return o

def paste_sh(img, layer, xy, **kw):
    p = 40
    img.alpha_composite(shadowed(pad(layer, p), **kw), (int(xy[0]) - p, int(xy[1]) - p))

def rich_lines(text, font, maxw):
    """split '*marked*' text into wrapped lines of (word, highlighted) tokens"""
    toks, hl = [], False
    for part in text.split("*"):
        for w in part.split():
            toks.append((w, hl))
        hl = not hl
    lines, cur = [], []
    for t in toks:
        trial = " ".join(w for w, _ in cur + [t])
        if cur and font.getlength(trial) > maxw:
            lines.append(cur); cur = [t]
        else:
            cur.append(t)
    if cur: lines.append(cur)
    return lines

def draw_rich(img, xy, text, font, ink, maxw, hl=YELLOW, hl_ink=None, lh=1.18, align="left"):
    """draws text with marker-style highlights; returns bottom y"""
    d = ImageDraw.Draw(img)
    x0, y = xy
    sp = font.getlength(" ")
    asc, desc = font.getmetrics()
    for line in rich_lines(text, font, maxw):
        lw = sum(font.getlength(w) for w, _ in line) + sp * (len(line) - 1)
        x = x0 if align == "left" else x0 + (maxw - lw) / 2
        # merge consecutive highlighted words into one marker stroke
        i = 0
        while i < len(line):
            if line[i][1]:
                j = i; xs = x + sum(font.getlength(w) + sp for w, _ in line[:i])
                while j + 1 < len(line) and line[j + 1][1]: j += 1
                xe = x + sum(font.getlength(w) + sp for w, _ in line[:j + 1]) - sp
                top = y + asc * 0.30; bot = y + asc * 1.05
                d.rounded_rectangle([xs - 10, top, xe + 10, bot], 12, fill=hl + (255,))
                i = j + 1
            else:
                i += 1
        for w, h in line:
            d.text((x, y), w, font=font, fill=(hl_ink or ink) if h else ink)
            x += font.getlength(w) + sp
        y += int((asc + desc) * lh)
    return y

def pill(text, font, fill, ink, padx=30, h=64):
    w = int(font.getlength(text)) + 2 * padx
    p = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=fill + (255,))
    d.text((w // 2, h // 2 + 1), text, font=font, fill=ink, anchor="mm")
    return p

def tick(size, col=GREEN):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=col + (255,))
    d.line([(n * .27, n * .52), (n * .44, n * .69), (n * .74, n * .34)], fill=WHITE, width=int(n * .11), joint="curve")
    return im.resize((size, size), Image.LANCZOS)

def cross(size, col=CORAL):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=col + (255,))
    w = int(n * .11)
    d.line([(n * .32, n * .32), (n * .68, n * .68)], fill=WHITE, width=w)
    d.line([(n * .68, n * .32), (n * .32, n * .68)], fill=WHITE, width=w)
    return im.resize((size, size), Image.LANCZOS)

def checkbox(size):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, n - 5, n - 5], int(n * .2), outline=INK + (255,), width=int(n * .08), fill=WHITE + (255,))
    return im.resize((size, size), Image.LANCZOS)

def arrow_right(size, col):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = int(n * .12)
    d.line([(n * .12, n * .5), (n * .82, n * .5)], fill=col + (255,), width=w)
    d.line([(n * .55, n * .22), (n * .85, n * .5), (n * .55, n * .78)], fill=col + (255,), width=w, joint="curve")
    return im.resize((size, size), Image.LANCZOS)

def speech_bubble(text, font, fill, ink, tail="left", padx=46, pady=26):
    tw = int(font.getlength(text)); asc, desc = font.getmetrics()
    w, h = tw + 2 * padx, asc + desc + 2 * pady
    b = Image.new("RGBA", (w, h + 34), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill=fill + (255,))
    if tail == "left":
        d.polygon([(50, h - 2), (110, h - 2), (40, h + 32)], fill=fill + (255,))
    else:
        d.polygon([(w - 110, h - 2), (w - 50, h - 2), (w - 40, h + 32)], fill=fill + (255,))
    d.text((padx, pady - 2), text, font=font, fill=ink)
    return b

# ---------------------------------------------------------------- illustrations
def plate_illustration(size=520):
    k = 2; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse([n * .04, n * .04, n * .96, n * .96], fill=(255, 255, 255, 255), outline=(225, 210, 190, 255), width=int(n * .012))
    d.ellipse([n * .14, n * .14, n * .86, n * .86], outline=(235, 222, 205, 255), width=int(n * .008))
    # roti
    rx, ry, rr = n * .38, n * .55, n * .22
    d.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=(236, 190, 120, 255), outline=(205, 150, 85, 255), width=int(n * .008))
    rng = np.random.default_rng(3)
    for _ in range(16):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, rr * .8); s = rng.uniform(n * .01, n * .025)
        px, py = rx + r * math.cos(a), ry + r * math.sin(a)
        d.ellipse([px - s, py - s * .7, px + s, py + s * .7], fill=(175, 110, 55, 200))
    # steam over roti ("garam")
    for i, ox in enumerate((-.07, 0, .07)):
        pts = [(rx + n * ox + n * .02 * math.sin(t / 6 * math.pi * 2), ry - rr - n * .03 - t * n * .022) for t in range(7)]
        d.line(pts, fill=(200, 200, 200, 220), width=int(n * .012), joint="curve")
    # dal bowl
    bx, by, br = n * .68, n * .40, n * .17
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 255, 255, 255), outline=(200, 180, 160, 255), width=int(n * .01))
    d.ellipse([bx - br * .8, by - br * .8, bx + br * .8, by + br * .8], fill=(250, 196, 40, 255))
    for (dx, dy) in ((-.3, -.2), (.25, .1), (-.05, .35), (.3, -.3)):
        d.ellipse([bx + dx * br - 7, by + dy * br - 7, bx + dx * br + 7, by + dy * br + 7], fill=(225, 150, 20, 255))
    # spoon
    d.line([(n * .80, n * .62), (n * .93, n * .80)], fill=(180, 180, 185, 255), width=int(n * .025))
    d.ellipse([n * .74, n * .55, n * .83, n * .66], fill=(190, 190, 195, 255))
    return im.resize((size, size), Image.LANCZOS)

def hundred_grid(cell=58, gap=14):
    n = 10 * cell + 9 * gap
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = F("pop_xb", 28)
    for i in range(100):
        r, c = divmod(i, 10)
        x, y = c * (cell + gap), r * (cell + gap)
        if i == 0:
            d.ellipse([x - 6, y - 6, x + cell + 6, y + cell + 6], fill=YELLOW + (255,), outline=INK + (255,), width=4)
            d.text((x + cell / 2, y + cell / 2 + 1), "1", font=f, fill=INK, anchor="mm")
        else:
            d.ellipse([x, y, x + cell, y + cell], outline=(220, 200, 170, 255), width=4)
    return im

# ---------------------------------------------------------------- photo (cut-out for the dark slides)
src = Image.open(PHOTO).convert("RGB")
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
sm = src.resize((src.width * 960 // src.height, 960))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(sm)))).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
MASK = cv2.resize(np.clip((m - 0.3) / 0.4, 0, 1), src.size, interpolation=cv2.INTER_CUBIC)
gray = cv2.cvtColor(np.asarray(sm), cv2.COLOR_RGB2GRAY)
cc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
fx, fy, fw, fh = max(cc.detectMultiScale(gray, 1.1, 6, minSize=(60, 60)), key=lambda r: r[2] * r[3])
k = src.height / 960
FACE = (fx * k, fy * k, fw * k, fh * k)
print("face (src px):", [int(v) for v in FACE])

def person_on_dark(face_h, face_cx, face_top, glow=(255, 190, 60)):
    """dark warm slide with the person placed so the face is face_h tall at (face_cx, face_top)"""
    s = face_h / FACE[3]
    pw, ph = int(src.width * s), int(src.height * s)
    p = np.asarray(src.resize((pw, ph), Image.LANCZOS)).astype(np.float32)
    p = 255 * (np.clip(p * np.array([1.04, 1.0, 0.95]), 0, 255) / 255) ** 0.95
    mk = cv2.resize(MASK, (pw, ph))
    ox = int(face_cx - (FACE[0] + FACE[2] / 2) * s); oy = int(face_top - FACE[1] * s)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = np.zeros((H, W, 3), np.float32) + np.array([16, 12, 10], np.float32)
    r = np.sqrt(((xx - face_cx) / 560) ** 2 + ((yy - (face_top + face_h * .9)) / 620) ** 2)
    bg += (np.clip(1 - r, 0, 1) ** 1.8)[..., None] * np.array(glow, np.float32) * 0.42
    fp = np.zeros_like(bg); fm = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + pw, W), min(oy + ph, H)
    fp[y0:y1, x0:x1] = p[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    fm[y0:y1, x0:x1] = mk[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    fm = cv2.GaussianBlur(fm, (0, 0), 1.5)[..., None]
    rim = cv2.GaussianBlur(fm[..., 0], (0, 0), 16)[..., None] * (1 - fm)
    bg += rim * np.array([255, 200, 110]) * 0.3
    out = bg * (1 - fm) + fp * fm
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA"), oy + (FACE[1] + FACE[3]) * s

# ---------------------------------------------------------------- shared chrome
def light_base():
    img = Image.new("RGBA", (W, H), CREAM + (255,))
    # soft paper blobs
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([-220, -260, 420, 300], fill=SOFT + (255,))
    d.ellipse([W - 300, H - 330, W + 260, H + 200], fill=(215, 240, 235, 255))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))
    return img

def chrome(img, idx, dark=False):
    d = ImageDraw.Draw(img)
    tag = pill("DIN 1 / 100", F("pop_xb", 30), INK if not dark else YELLOW, YELLOW if not dark else INK)
    img.alpha_composite(tag, (60, 56))
    d.text((W - 60, 88), "Parent Talk Challenge", font=F("pop_sb", 28),
           fill=TEAL if not dark else (150, 225, 215), anchor="rm")
    # progress dots
    n = N_SLIDES; gap = 26; x = W // 2 - (n - 1) * gap // 2
    for i in range(n):
        col = (INK if not dark else YELLOW) if i == idx else ((210, 195, 170) if not dark else (95, 85, 75))
        r = 8 if i == idx else 6
        d.ellipse([x + i * gap - r, H - 62 - r, x + i * gap + r, H - 62 + r], fill=col)
    d.text((60, H - 62), "with Drishti", font=F("kalam", 36), fill=TEAL if not dark else (150, 225, 215), anchor="lm")
    if idx < n - 1:
        d.text((W - 118, H - 62), "swipe", font=F("pop_sb", 28), fill=INK if not dark else WHITE, anchor="rm")
        img.alpha_composite(arrow_right(44, INK if not dark else WHITE), (W - 106, H - 84))

def save(img, i, name):
    p = os.path.join(OUT, f"{i + 1:02d}_{name}.jpg")
    img.convert("RGB").save(p, quality=95)
    return p

slides = []
LM = 80; TW = W - 2 * LM

# ---------------------------------------------------------------- 1 cover
img, chin = person_on_dark(face_h=300, face_cx=540, face_top=520)
d = ImageDraw.Draw(img)
tag = pill("100 DIN KA PARENT TALK CHALLENGE", F("pop_xb", 30), YELLOW, INK, padx=34, h=66)
img.alpha_composite(tag, ((W - tag.width) // 2, 70))
fd, fs = F("pop_xb", 170), F("pop_xb", 84)
t1, t2 = "DIN 1", " /100"
tw = fd.getlength(t1) + fs.getlength(t2)
x = (W - tw) / 2
title = Image.new("RGBA", (W, 240), (0, 0, 0, 0)); td = ImageDraw.Draw(title)
td.text((x, 200), t1, font=fd, fill=YELLOW, anchor="ls")
td.text((x + fd.getlength(t1), 200), t2, font=fs, fill=WHITE, anchor="ls")
paste_sh(img, title, (0, 140), blur=14, op=180)
sub = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
ImageDraw.Draw(sub).text((W // 2, 45), "Khana khate waqt", font=F("kalam", 72), fill=(150, 235, 222), anchor="mm")
paste_sh(img, sub, (0, 370), blur=12, op=200)
# bottom question box (over her shoulders, below the chin)
box_y = max(int(chin) + 70, 1000)
fq = F("baloo", 60)
lines = ["Bachche ko ghar pe", "bolna kaise sikhayein?"]
bw = int(max(fq.getlength(l) for l in lines)) + 100; bh = 2 * 66 + 50
box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
bd.rounded_rectangle([0, 0, bw - 1, bh - 1], 36, fill=YELLOW + (255,))
for i, l in enumerate(lines):
    bd.text((bw // 2, 25 + 66 * i + 33), l, font=fq, fill=INK, anchor="mm")
paste_sh(img, box, ((W - bw) // 2, box_y), blur=16, op=200, off=(0, 10))
print("cover chin y", int(chin), "box y", box_y, "-", box_y + bh)
chrome_cover = True
d = ImageDraw.Draw(img)
n = N_SLIDES; gap = 26; x0 = W // 2 - (n - 1) * gap // 2
for i in range(n):
    r = 8 if i == 0 else 6
    d.ellipse([x0 + i * gap - r, H - 62 - r, x0 + i * gap + r, H - 62 + r], fill=YELLOW if i == 0 else (95, 85, 75))
d.text((W - 118, H - 62), "swipe", font=F("pop_sb", 28), fill=WHITE, anchor="rm")
img.alpha_composite(arrow_right(44, WHITE), (W - 106, H - 84))
d.text((60, H - 62), "with Drishti", font=F("kalam", 36), fill=(150, 235, 222), anchor="lm")
slides.append(save(img, 0, "cover"))

# ---------------------------------------------------------------- 2 challenge intro
img = light_base(); chrome(img, 1); d = ImageDraw.Draw(img)
d.text((LM, 190), "Aaj se shuru:", font=F("kalam", 60), fill=TEAL)
y = draw_rich(img, (LM, 260), "*100 din* ka Parent Talk Challenge", F("baloo", 88), INK, TW, lh=0.82)
y = draw_rich(img, (LM, y + 20), "Har din *ek chhoti si aadat*, jisse aapka bachcha *zyada bolega*.",
              F("pop_sb", 44), (70, 60, 52), TW, lh=1.08)
g = hundred_grid(cell=36, gap=10)
gx, gy = (W - g.width) // 2, y + 70
print('grid bottom', gy + g.height)
img.alpha_composite(g, (gx, gy))
d.text((gx, gy - 22), "Aaj yahan se shuru", font=F("kalam", 40), fill=CORAL, anchor="ls")
d.line([(gx + 30, gy - 16), (gx + 25, gy - 8)], fill=CORAL, width=5)
slides.append(save(img, 1, "challenge"))

# ---------------------------------------------------------------- 3 Din 1 idea
img = light_base(); chrome(img, 2); d = ImageDraw.Draw(img)
tagd = pill("DIN 1", F("pop_xb", 40), YELLOW, INK, padx=34, h=76)
img.alpha_composite(tagd, (LM, 180))
d.text((LM + tagd.width + 24, 180 + 38), "Khana khate waqt", font=F("baloo", 74), fill=INK, anchor="lm")
y = draw_rich(img, (LM, 300), "Bachche ko *batao* ki wo *kya kha raha hai*.", F("baloo", 70), INK, TW, lh=1.05)
pl = plate_illustration(560)
paste_sh(img, pl, ((W - pl.width) // 2, y + 40), blur=22, op=90, off=(0, 16))
d.text((W // 2, y + 40 + pl.height + 34), "Aap bolo, bachcha sune.", font=F("kalam", 52), fill=TEAL, anchor="ma")
slides.append(save(img, 2, "din1_idea"))

# ---------------------------------------------------------------- 4 the 3 lines
img = light_base(); chrome(img, 3); d = ImageDraw.Draw(img)
y = draw_rich(img, (LM, 180), "Bas *3 line* bolo", F("baloo", 96), INK, TW, lh=1.0)
d.text((LM, y + 4), "jaise:", font=F("kalam", 52), fill=TEAL)
fb = F("baloo", 74)
items = [("Roti garam hai.", WHITE, "left"), ("Dal yellow hai.", YELLOW, "right"), ("Aur chahiye?", (200, 238, 230), "left")]
by = y + 110
for i, (t, col, tail) in enumerate(items):
    b = speech_bubble(f"“{t}”", fb, col, INK, tail)
    bx = LM + 70 if tail == "left" else W - LM - b.width
    paste_sh(img, b, (bx, by), blur=14, op=90, off=(0, 8))
    num = Image.new("RGBA", (84, 84), (0, 0, 0, 0)); nd = ImageDraw.Draw(num)
    nd.ellipse([0, 0, 83, 83], fill=INK + (255,)); nd.text((42, 43), str(i + 1), font=F("pop_xb", 44), fill=YELLOW, anchor="mm")
    img.alpha_composite(num, (bx - 42, by - 30))
    by += b.height + 60
slides.append(save(img, 3, "3_lines"))

# ---------------------------------------------------------------- 5 rules
img = light_base(); chrome(img, 4); d = ImageDraw.Draw(img)
d.text((LM, 180), "Yaad rakhein", font=F("baloo", 96), fill=INK)
rows = [(cross(92), "Sawaal nahi", "“Bolo, ye kya hai?” test mat lo"),
        (cross(92), "Pressure nahi", "Bachche se bulwane ki zid nahi"),
        (tick(92), "Bas bolte raho", "Aap simple line bolo, roz")]
ry = 340
for ic, h1, h2 in rows:
    card = Image.new("RGBA", (TW, 170), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, TW - 1, 169], 34, fill=WHITE + (255,))
    card.alpha_composite(ic, (34, 39))
    cd.text((156, 52), h1, font=F("baloo", 60), fill=INK, anchor="lm")
    cd.text((158, 116), h2, font=F("pop_sb", 32), fill=(110, 98, 88), anchor="lm")
    paste_sh(img, card, (LM, ry), blur=14, op=70, off=(0, 8))
    ry += 200
q = Image.new("RGBA", (TW, 190), (0, 0, 0, 0)); qd = ImageDraw.Draw(q)
qd.rounded_rectangle([0, 0, TW - 1, 189], 34, fill=INK + (255,))
qd.text((TW // 2, 62), "Bachche ko pehle", font=F("pop_sb", 40), fill=WHITE, anchor="mm")
qd.text((TW // 2, 128), "sunna hi seekhna hai.", font=F("baloo", 66), fill=YELLOW, anchor="mm")
paste_sh(img, q, (LM, ry + 20), blur=16, op=110)
slides.append(save(img, 4, "rules"))

# ---------------------------------------------------------------- 6 today's task (save)
img = light_base(); chrome(img, 5); d = ImageDraw.Draw(img)
d.text((LM, 180), "Aaj ka task", font=F("baloo", 96), fill=INK)
draw_rich(img, (LM, 300), "Har meal pe *3 line* bolo. Tick karte jao:", F("pop_sb", 42), (70, 60, 52), TW, lh=1.3)
meals = [("Nashta", "“Doodh thanda hai.”"), ("Lunch", "“Roti garam hai.”"), ("Dinner", "“Dal yellow hai.”")]
cy = 430
for mname, ex in meals:
    card = Image.new("RGBA", (TW, 150), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, TW - 1, 149], 30, fill=WHITE + (255,))
    card.alpha_composite(checkbox(70), (36, 40))
    cd.text((140, 50), mname, font=F("baloo", 56), fill=INK, anchor="lm")
    cd.text((142, 108), "Jaise " + ex, font=F("pop_sb", 30), fill=(120, 108, 96), anchor="lm")
    d3 = "3 line"
    pw_ = int(F("pop_xb", 28).getlength(d3)) + 40
    cd.rounded_rectangle([TW - pw_ - 30, 52, TW - 30, 100], 24, fill=SOFT + (255,))
    cd.text((TW - 30 - pw_ // 2, 77), d3, font=F("pop_xb", 28), fill=INK, anchor="mm")
    paste_sh(img, card, (LM, cy), blur=14, op=70, off=(0, 8))
    cy += 180
sv = pill("Save karo, taaki aaj yaad rahe", F("pop_xb", 38), TEAL, WHITE, padx=44, h=84)
paste_sh(img, sv, ((W - sv.width) // 2, cy + 40), blur=12, op=100)
slides.append(save(img, 5, "aaj_ka_task"))

# ---------------------------------------------------------------- 7 next + follow + share (photo)
img, chin = person_on_dark(face_h=250, face_cx=540, face_top=780, glow=(80, 200, 185))
d = ImageDraw.Draw(img)
chrome(img, 6, dark=True)
d.text((W // 2, 190), "Kal: DIN 2", font=F("pop_xb", 110), fill=YELLOW, anchor="mt")
d.text((W // 2, 330), "Playtime mein kya bolna hai?", font=F("baloo", 64), fill=WHITE, anchor="mt")
fol = pill("FOLLOW karo, Din 2 miss na ho", F("pop_xb", 40), YELLOW, INK, padx=46, h=92)
paste_sh(img, fol, ((W - fol.width) // 2, 450), blur=14, op=160)
shr = Image.new("RGBA", (TW, 150), (0, 0, 0, 0)); sd = ImageDraw.Draw(shr)
sd.rounded_rectangle([0, 0, TW - 1, 149], 34, fill=(255, 255, 255, 235))
sd.text((TW // 2, 48), "Kisi parent ko bhejo", font=F("baloo", 54), fill=INK, anchor="mm")
sd.text((TW // 2, 104), "jo bachche ke saath talk badhana chahta hai", font=F("pop_sb", 30), fill=(90, 80, 70), anchor="mm")
paste_sh(img, shr, (LM, 590), blur=14, op=160)
print("last slide: share card ends 740, face top 780")
slides.append(save(img, 6, "follow_share"))

# contact sheet for checking
sheet = Image.new("RGB", (4 * 270 + 50, 2 * 338 + 30), (240, 240, 240))
for i, p in enumerate(slides):
    t = Image.open(p).resize((270, 338))
    sheet.paste(t, (10 + (i % 4) * 280, 10 + (i // 4) * 348))
sheet.save(os.path.join(OUT, "_preview_sheet.jpg"))
print("ok", len(slides))
