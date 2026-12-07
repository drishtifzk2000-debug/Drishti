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
slides.append(save(img, 0, "cover_hinglish"))   # earlier cover, kept as an alternative

# ---------------------------------------------------------------- 2 challenge intro
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import illus
img = light_base(); chrome(img, 1); d = ImageDraw.Draw(img)
d.text((LM, 190), "Aaj se shuru:", font=F("kalam", 60), fill=TEAL)
y = draw_rich(img, (LM, 260), "*100 din* ka Parent Talk Challenge", F("baloo", 88), INK, TW, lh=0.82)
y = draw_rich(img, (LM, y + 20), "Har din *ek chhoti si aadat*, jisse aapka bachcha *zyada bolega*.",
              F("pop_sb", 44), (70, 60, 52), TW, lh=1.08)
kid = illus.high_chair_kid(hold="none", mouth="open")
kid = kid.resize((int(kid.width * .78), int(kid.height * .78)), Image.LANCZOS)
img.alpha_composite(kid, (LM - 20, H - 120 - kid.height))
# progress: day 1 of 100
px0, py0 = LM + kid.width + 10, y + 120
d.text((px0, py0), "Din", font=F("pop_sb", 40), fill=(110, 98, 88))
d.text((px0, py0 + 50), "1", font=F("pop_xb", 170), fill=INK)
d.text((px0 + F("pop_xb", 170).getlength("1") + 14, py0 + 150), "/ 100", font=F("pop_xb", 56), fill=(170, 150, 125))
bw_ = W - LM - px0
d.rounded_rectangle([px0, py0 + 290, px0 + bw_, py0 + 318], 14, fill=(236, 222, 200))
d.rounded_rectangle([px0, py0 + 290, px0 + max(28, bw_ // 100), py0 + 318], 14, fill=YELLOW)
d.text((px0, py0 + 344), "Roz ek naya", font=F("kalam", 46), fill=TEAL)
d.text((px0, py0 + 400), "tareeka", font=F("kalam", 46), fill=TEAL)
slides.append(save(img, 1, "challenge"))

# ---------------------------------------------------------------- 3 Din 1 idea (mom + kid at the table)
img = light_base(); chrome(img, 2); d = ImageDraw.Draw(img)
tagd = pill("DIN 1", F("pop_xb", 40), YELLOW, INK, padx=34, h=76)
img.alpha_composite(tagd, (LM, 180))
d.text((LM + tagd.width + 24, 180 + 38), "Khana khate waqt", font=F("baloo", 74), fill=INK, anchor="lm")
y = draw_rich(img, (LM, 300), "Bachche ko *batao* ki wo *kya kha raha hai*.", F("baloo", 70), INK, TW, lh=1.0)
mm = illus.mom(pointing=True)
mm = mm.resize((int(mm.width * .82), int(mm.height * .82)), Image.LANCZOS)
kd = illus.high_chair_kid(hold="roti", mouth="o")
kd = kd.resize((int(kd.width * .78), int(kd.height * .78)), Image.LANCZOS)
base_y = H - 118
img.alpha_composite(mm, (10, base_y - mm.height))
img.alpha_composite(kd, (W - kd.width - 10, base_y - kd.height))
sb = speech_bubble("Roti garam hai!", F("baloo", 50), WHITE, INK, tail="left", padx=34, pady=16)
paste_sh(img, sb, (150, base_y - mm.height - sb.height + 10), blur=12, op=80)
slides.append(save(img, 2, "din1_idea"))

# ---------------------------------------------------------------- 4 the 3 lines (with food pictures)
img = light_base(); chrome(img, 3); d = ImageDraw.Draw(img)
y = draw_rich(img, (LM, 180), "Bas *3 line* bolo", F("baloo", 96), INK, TW, lh=0.85)
d.text((LM, y + 4), "jaise:", font=F("kalam", 52), fill=TEAL)
fb = F("baloo", 70)
items = [("Roti garam hai.", WHITE, "roti"), ("Dal yellow hai.", YELLOW, "dal"), ("Aur chahiye?", (200, 238, 230), "spoon")]
by = y + 100
for i, (t, col, ic) in enumerate(items):
    b = speech_bubble(f"“{t}”", fb, col, INK, "left" if i % 2 == 0 else "right")
    icon = illus.food_icon(ic, 230)
    if i % 2 == 0:
        bx, ix = LM + 40, W - LM - 230 + 20
    else:
        bx, ix = W - LM - b.width, LM - 20
    img.alpha_composite(icon, (ix, by - 50))
    paste_sh(img, b, (bx, by), blur=14, op=90, off=(0, 8))
    num = Image.new("RGBA", (84, 84), (0, 0, 0, 0)); nd = ImageDraw.Draw(num)
    nd.ellipse([0, 0, 83, 83], fill=INK + (255,)); nd.text((42, 43), str(i + 1), font=F("pop_xb", 44), fill=YELLOW, anchor="mm")
    img.alpha_composite(num, (bx - 42, by - 30))
    by += b.height + 75
slides.append(save(img, 3, "3_lines"))

# ---------------------------------------------------------------- 5 rules (+ listening kid)
img = light_base(); chrome(img, 4); d = ImageDraw.Draw(img)
d.text((LM, 180), "Yaad rakhein", font=F("baloo", 96), fill=INK)
rows = [(cross(80), "Sawaal nahi", "“Bolo, ye kya hai?” test mat lo"),
        (cross(80), "Pressure nahi", "Bachche se bulwane ki zid nahi"),
        (tick(80), "Bas bolte raho", "Aap simple line bolo, roz")]
ry = 330
for ic, h1, h2 in rows:
    card = Image.new("RGBA", (TW, 140), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, TW - 1, 139], 30, fill=WHITE + (255,))
    card.alpha_composite(ic, (30, 30))
    cd.text((136, 44), h1, font=F("baloo", 54), fill=INK, anchor="lm")
    cd.text((138, 100), h2, font=F("pop_sb", 30), fill=(110, 98, 88), anchor="lm")
    paste_sh(img, card, (LM, ry), blur=14, op=70, off=(0, 8))
    ry += 162
lk = illus.high_chair_kid(hold="none", mouth="smile", eyes="closed", hand_ear=True)
lk = lk.crop((0, 0, lk.width, 545))
lk = lk.resize((int(lk.width * .62), int(lk.height * .62)), Image.LANCZOS)
img.alpha_composite(lk, (W - lk.width - 30, H - 118 - lk.height))
qw = W - LM - lk.width - 10
q = Image.new("RGBA", (qw, 250), (0, 0, 0, 0)); qd = ImageDraw.Draw(q)
qd.rounded_rectangle([0, 0, qw - 1, 249], 34, fill=INK + (255,))
qd.text((40, 44), "Bachche ko pehle", font=F("pop_sb", 38), fill=WHITE, anchor="lm")
qd.text((40, 118), "sunna hi", font=F("baloo", 70), fill=YELLOW, anchor="lm")
qd.text((40, 192), "seekhna hai.", font=F("baloo", 70), fill=YELLOW, anchor="lm")
paste_sh(img, q, (LM, H - 118 - 40 - 250 - 20), blur=16, op=110)
slides.append(save(img, 4, "rules"))

# ---------------------------------------------------------------- 6 today's task (save) with food pictures
img = light_base(); chrome(img, 5); d = ImageDraw.Draw(img)
d.text((LM, 180), "Aaj ka task", font=F("baloo", 96), fill=INK)
draw_rich(img, (LM, 300), "Har meal pe *3 line* bolo. Tick karte jao:", F("pop_sb", 42), (70, 60, 52), TW, lh=1.3)
meals = [("Nashta", "“Doodh thanda hai.”", "milk"), ("Lunch", "“Roti garam hai.”", "roti"),
         ("Dinner", "“Dal yellow hai.”", "dal")]
cy = 420
for mname, ex, ic in meals:
    card = Image.new("RGBA", (TW, 160), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, TW - 1, 159], 30, fill=WHITE + (255,))
    card.alpha_composite(checkbox(66), (34, 47))
    cd.text((134, 56), mname, font=F("baloo", 56), fill=INK, anchor="lm")
    cd.text((136, 114), "Jaise " + ex, font=F("pop_sb", 30), fill=(120, 108, 96), anchor="lm")
    paste_sh(img, card, (LM, cy), blur=14, op=70, off=(0, 8))
    icon = illus.food_icon(ic, 190)
    img.alpha_composite(icon, (W - LM - 190 + 6, cy - 22))
    cy += 186
sv = pill("Save karo, taaki aaj yaad rahe", F("pop_xb", 38), TEAL, WHITE, padx=44, h=84)
paste_sh(img, sv, ((W - sv.width) // 2, cy + 30), blur=12, op=100)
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

# ---------------------------------------------------------------- 1 cover (English, bold thumbnail style)
def person_layer(face_h, face_cx, face_top):
    s_ = face_h / FACE[3]
    pw, ph = int(src.width * s_), int(src.height * s_)
    p = np.asarray(src.resize((pw, ph), Image.LANCZOS)).astype(np.float32)
    p = 255 * (np.clip(p * np.array([1.04, 1.0, 0.95]), 0, 255) / 255) ** 0.93
    mk = cv2.resize(MASK, (pw, ph))
    mk = cv2.erode(np.clip((mk - 0.35) / 0.65, 0, 1), np.ones((5, 5), np.uint8))   # no dark fringe
    ramp = np.clip(np.arange(pw) / 70, 0, 1) ** 1.5                                  # photo's own left edge
    mk *= ramp[None, :]
    ox = int(face_cx - (FACE[0] + FACE[2] / 2) * s_); oy = int(face_top - FACE[1] * s_)
    fp = np.zeros((H, W, 3), np.float32); fm = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + pw, W), min(oy + ph, H)
    fp[y0:y1, x0:x1] = p[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    fm[y0:y1, x0:x1] = mk[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    return fp, cv2.GaussianBlur(fm, (0, 0), 1.5)[..., None]

def italic(layer, k=0.2):
    w_, h_ = layer.size
    ext = int(h_ * k)
    return layer.transform((w_ + ext, h_), Image.AFFINE, (1, k, -ext, 0, 1, 0), resample=Image.BICUBIC)

def text_layer(txt, font, fill, stroke=0, stroke_fill=INK, pad_=20):
    l_, t_, r_, b_ = font.getbbox(txt, stroke_width=stroke)
    im_ = Image.new("RGBA", (r_ - l_ + 2 * pad_, b_ - t_ + 2 * pad_), (0, 0, 0, 0))
    ImageDraw.Draw(im_).text((pad_ - l_, pad_ - t_), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im_

def fit_font(name, txt, maxw, start):
    sz = start
    while F(name, sz).getlength(txt) > maxw: sz -= 2
    return F(name, sz)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32)
t_ = yy / H
bg += (np.array([12, 46, 42]) * (1 - t_)[..., None] + np.array([6, 20, 22]) * t_[..., None])
r = np.sqrt(((xx - 760) / 520) ** 2 + ((yy - 560) / 560) ** 2)
bg += (np.clip(1 - r, 0, 1) ** 2)[..., None] * np.array([40, 120, 105]) * 0.6
# light flare top-right
r2 = np.sqrt(((xx - 1000) / 260) ** 2 + ((yy - 40) / 200) ** 2)
bg += (np.clip(1 - r2, 0, 1) ** 2.2)[..., None] * np.array([255, 235, 190]) * 0.55
# stars
rng = np.random.default_rng(11)
for _ in range(170):
    sx, sy = int(rng.uniform(0, W)), int(rng.uniform(0, H))
    rad, br = rng.uniform(0.8, 2.4), rng.uniform(80, 230)
    cv2.circle(bg, (sx, sy), int(round(rad)), (br, br * .95, br * .8), -1, lineType=cv2.LINE_AA)
COVER_PHOTO = False   # user asked for the cover without her photo
if COVER_PHOTO:
    fp, fm = person_layer(face_h=300, face_cx=790, face_top=420)
    rim = cv2.GaussianBlur(fm[..., 0], (0, 0), 20)[..., None] * (1 - fm)
    bg += rim * np.array([120, 230, 210]) * 0.35
    comp = bg * (1 - fm) + fp * fm
else:
    comp = bg
img = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)).convert("RGBA")
d = ImageDraw.Draw(img)
# a few 4-point sparkles
for (sx, sy, sz) in ((1040, 330, 16), (520, 250, 12), (30, 1012, 10), (600, 700, 10), (1010, 1040, 22)):
    d.polygon([(sx, sy - sz), (sx + sz * .22, sy - sz * .22), (sx + sz, sy), (sx + sz * .22, sy + sz * .22),
               (sx, sy + sz), (sx - sz * .22, sy + sz * .22), (sx - sz, sy), (sx - sz * .22, sy - sz * .22)],
              fill=(255, 245, 215))

# DAY 1 sticker (white slanted tab, yellow outlined italic text)
tab = Image.new("RGBA", (470, 170), (0, 0, 0, 0))
ImageDraw.Draw(tab).polygon([(0, 0), (470, 0), (430, 170), (0, 170)], fill=WHITE + (255,))
dl = italic(text_layer("DAY 1", F("pop_xb", 130), YELLOW, stroke=6), 0.22)
tab.alpha_composite(dl, (24, (170 - dl.height) // 2 + 4))
paste_sh(img, tab, (0, 30), blur=12, op=160)

# series pill
pf = F("pop_xb", 32)
ptxt = "100-DAY PARENT TALK CHALLENGE"
pw_ = int(pf.getlength(ptxt)) + 120
pl = Image.new("RGBA", (pw_, 70), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
pd.rounded_rectangle([0, 0, pw_ - 1, 69], 35, fill=YELLOW + (255,), outline=(255, 240, 180, 255), width=3)
pd.rounded_rectangle([28, 18, 66, 46], 8, fill=INK)
pd.polygon([(34, 44), (46, 44), (32, 56)], fill=INK)
for k_ in range(3): pd.ellipse([36 + k_ * 10, 29, 42 + k_ * 10, 35], fill=YELLOW)
pd.text((84, 35), ptxt, font=pf, fill=INK, anchor="lm")
paste_sh(img, pl, ((W - pw_) // 2, 236), blur=10, op=150)

# headline (left column, two-tone)
hl = [("How do I get", YELLOW), ("my child to", YELLOW), ("TALK", WHITE), ("at home?", WHITE)]
y_ = 330
for i_, (t, col) in enumerate(hl):
    f_ = F("pop_xb", 132) if t == "TALK" else F("pop_xb", 70)
    tl = text_layer(("“" if i_ == 0 else "") + t + ("”" if i_ == 3 else ""), f_, col, stroke=0)
    paste_sh(img, tl, (36, y_), blur=10, op=200, off=(0, 6))
    y_ += tl.height - (20 if t != "TALK" else 34)
# Day 1 tip tag
tg = pill("Day 1: talk at mealtime", F("pop_xb", 34), (64, 196, 180), INK, padx=30, h=64)
paste_sh(img, tg, (50, y_ + 14), blur=10, op=160)
tip_bottom = y_ + 14 + 64

# illustration: mom feeding the child
mmi = illus.mom(spoon_out=True, mouth="talk")
kdi = illus.high_chair_kid(hold="none", mouth="open")
scn = Image.new("RGBA", (980, 700), (0, 0, 0, 0))
scn.alpha_composite(mmi, (0, 60)); scn.alpha_composite(kdi, (360, 0))
if COVER_PHOTO:
    scn = scn.resize((int(scn.width * .34), int(scn.height * .34)), Image.LANCZOS)
    scx = 60
else:
    scn = scn.resize((int(scn.width * .6), int(scn.height * .6)), Image.LANCZOS)
    scx = W - scn.width - 10
paste_sh(img, scn, (scx, 1036 - scn.height), blur=16, op=150)
if not COVER_PHOTO:
    d = ImageDraw.Draw(img)
    d.text((54, 850), "Swipe for", font=F("kalam", 56), fill=(150, 235, 222))
    d.text((54, 916), "3 easy lines", font=F("kalam", 56), fill=(150, 235, 222))
    img.alpha_composite(arrow_right(70, YELLOW), (54 + int(F("kalam", 56).getlength("3 easy lines")) + 14, 924))

# bottom band: SPEECH THERAPIST / DRISHTI
band_y = 1040
band = np.asarray(img).astype(np.float32)
g = np.clip((np.arange(H) - band_y + 30) / 60, 0, 1)[:, None, None]
band[..., :3] = band[..., :3] * (1 - 0.82 * g)
img = Image.fromarray(band.astype(np.uint8))
d = ImageDraw.Draw(img)
for k_, yl in enumerate((band_y, band_y + 6)):
    d.line([(0, yl), (W, yl - 30)], fill=(230, 185, 80) if k_ == 0 else (120, 95, 40), width=3 - k_)
st = italic(text_layer("SPEECH THERAPIST", fit_font("pop_xb", "SPEECH THERAPIST", 900, 110), YELLOW), 0.2)
paste_sh(img, st, ((W - st.width) // 2, band_y + 10), blur=10, op=200)
dr = italic(text_layer("DRISHTI", F("pop_xb", 172), WHITE), 0.2)
paste_sh(img, dr, ((W - dr.width) // 2, band_y + 10 + st.height - 50), blur=12, op=220)
print("cover v2: tip bottom", tip_bottom, "illus top", 1036 - scn.height, "DRISHTI bottom", band_y + 10 + st.height - 50 + dr.height)
slides[0] = save(img, 0, "cover")

# contact sheet for checking
sheet = Image.new("RGB", (4 * 270 + 50, 2 * 338 + 30), (240, 240, 240))
for i, p in enumerate(slides):
    t = Image.open(p).resize((270, 338))
    sheet.paste(t, (10 + (i % 4) * 280, 10 + (i // 4) * 348))
sheet.save(os.path.join(OUT, "_preview_sheet.jpg"))
print("ok", len(slides))
