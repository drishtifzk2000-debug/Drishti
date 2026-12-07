"""Covers for the "Parents ke Sawaal with Drishti" series (1080x1920; key content inside the 4:5 grid crop y=285..1635).

Usage: python3 make_thumbnails.py <photo.jpg> <selfie_segmenter.tflite> <out_dir>
"""
import math, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PHOTO, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "din_regression", "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {"baloo": "Baloo2-ExtraBold.ttf", "kalam": "Kalam-Bold.ttf",
                                                "pop": "Poppins-Bold.ttf", "pop_xb": "Poppins-ExtraBold.ttf",
                                                "pop_sb": "Poppins-SemiBold.ttf"}[name]), size)
YELLOW = (255, 210, 63)
INK = (30, 22, 18)
TEAL = (64, 196, 180)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- base photo
src = Image.open(PHOTO).convert("RGB")
s = W / src.width
photo = src.resize((W, int(src.height * s)), Image.LANCZOS)
photo = photo.crop((0, 0, W, H))
arr = np.asarray(photo).astype(np.float32)
# gentle warm grade, a touch of lift in the mids
arr = arr * np.array([1.03, 1.0, 0.96])
arr = 255 * (arr / 255) ** 0.94
base = np.clip(arr, 0, 255).astype(np.uint8)

# person mask (so the glow sits *behind* her)
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
small = np.ascontiguousarray(cv2.resize(base, (540, 960), interpolation=cv2.INTER_AREA))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=small)).confidence_masks[0].numpy_view()
m = m[..., 0] if m.ndim == 3 else m
mask = cv2.resize(cv2.GaussianBlur(np.clip((m.astype(np.float32) - 0.3) / 0.4, 0, 1), (0, 0), 2), (W, H))[..., None]

def glow_layer():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - 560) / 560) ** 2 + ((yy - 1000) / 640) ** 2)
    g = np.clip(1 - r, 0, 1) ** 1.8
    col = np.array([255, 190, 60], np.float32)
    return g[..., None] * col * 0.42

def compose_bg():
    b = base.astype(np.float32)
    bg = b + glow_layer() * (1 - mask)        # warm halo only on the black backdrop
    # deepen the very top so the title reads cleanly
    fade = np.clip(1 - np.arange(H) / 900, 0, 1)[:, None, None] ** 2
    bg = bg * (1 - 0.35 * fade)
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")

# ---------------------------------------------------------------- graphics
def shadowed(layer, blur=14, op=150, off=(0, 6)):
    a = layer.split()[3].point(lambda v: v * op // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", layer.size, (0, 0, 0, 255)), off, a)
    out = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(layer)
    return out

def chat_q(size, fill, ink, tail_left=True, rot=0):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, int(n * 0.78)], int(n * 0.24), fill=fill + (255,))
    if tail_left:
        d.polygon([(n * 0.18, n * 0.7), (n * 0.44, n * 0.7), (n * 0.12, n * 0.99)], fill=fill + (255,))
    else:
        d.polygon([(n * 0.56, n * 0.7), (n * 0.82, n * 0.7), (n * 0.88, n * 0.99)], fill=fill + (255,))
    d.text((n / 2, n * 0.39), "?", font=F("pop_xb", int(n * 0.58)), fill=ink + (255,), anchor="mm")
    im = im.resize((size, size), Image.LANCZOS)
    return im.rotate(rot, resample=Image.BICUBIC, expand=True)

def heart(size, col=(240, 90, 120)):
    k = 4; n = size * k
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for i in range(160):
        th = 2 * math.pi * i / 160
        x = 16 * math.sin(th) ** 3
        y = 13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th)
        pts.append((n / 2 + x * n / 36, n / 2 - y * n / 36 + n * 0.04))
    ImageDraw.Draw(im).polygon(pts, fill=col + (255,))
    return im.resize((size, size), Image.LANCZOS)

def title_block(compact=False):
    """'PARENTS KE / SAWAAL / with Drishti' lockup."""
    w = 1000
    blk = Image.new("RGBA", (w, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(blk)
    f1 = F("baloo", 104 if compact else 118)
    f2 = F("pop_xb", 168 if compact else 196)
    y1 = 0
    d.text((w // 2, y1 + 62), "PARENTS KE", font=f1, fill=WHITE, anchor="mm")
    y2 = 112 if compact else 124
    d.text((w // 2, y2 + 100), "SAWAAL", font=f2, fill=YELLOW, anchor="mm")
    sw = f2.getlength("SAWAAL")
    # handwritten sign-off with a swoosh underline
    fk = F("kalam", 84 if compact else 92)
    ty = y2 + (200 if compact else 228)
    txt = "with Drishti"
    tw = fk.getlength(txt)
    tx = w // 2 + sw / 2 - tw + 10
    d.text((tx, ty), txt, font=fk, fill=TEAL)
    pts = [(tx + 10 + i * (tw - 10) / 30, ty + (100 if compact else 108) + 8 * math.sin(i / 30 * math.pi) - i * 0.3) for i in range(31)]
    d.line(pts, fill=TEAL + (255,), width=7, joint="curve")
    return shadowed(blk, blur=16, op=200)

def pill(text, font, fill, ink, padx=40, h=74, icon=None):
    w = int(font.getlength(text)) + 2 * padx + (h if icon else 0)
    p = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=fill + (255,))
    x = padx
    if icon is not None:
        p.alpha_composite(icon, (padx - 6, (h - icon.height) // 2)); x += h - 10
    d.text((x, h // 2), text, font=font, fill=ink, anchor="lm")
    return shadowed(p, blur=12, op=140)

def question_bubble(lines, size=70):
    f = F("baloo", size)
    lh = int(size * 1.08)
    w = int(max(f.getlength(l) for l in lines)) + 110
    h = lh * len(lines) + 60
    b = Image.new("RGBA", (w, h + 46), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill=YELLOW + (255,))
    d.polygon([(w - 190, h - 2), (w - 110, h - 2), (w - 70, h + 42)], fill=YELLOW + (255,))  # tail
    for i, l in enumerate(lines):
        d.text((w // 2, 30 + lh * i + lh // 2), l, font=f, fill=INK, anchor="mm")
    return shadowed(b, blur=18, op=170, off=(0, 10))

def finish(img, name):
    rgb = img.convert("RGB")
    p = os.path.join(OUT, name)
    rgb.save(p, quality=95)
    # grid preview (centre 4:5 crop) for checking
    rgb.crop((0, 285, W, 1635)).resize((540, 675)).save(os.path.join(OUT, "_grid_" + name))
    return p

# ---------------------------------------------------------------- series cover
img = compose_bg()
tb = title_block()
img.alpha_composite(tb, ((W - tb.width) // 2, 300))
img.alpha_composite(chat_q(110, YELLOW, INK, True, 10), (34, 292))
img.alpha_composite(chat_q(80, WHITE, INK, False, -12), (968, 400))
tag = pill("Aapke sawaal · speech therapist ke jawab", F("pop", 36), WHITE, INK, icon=heart(40))
img.alpha_composite(tag, ((W - tag.width) // 2, 1452))
finish(img, "parents_ke_sawaal_series_cover.jpg")

# ---------------------------------------------------------------- episode cover: this reel's question
img = compose_bg()
tb = title_block(compact=True)
img.alpha_composite(tb, ((W - tb.width) // 2, 292))
img.alpha_composite(chat_q(100, YELLOW, INK, True, 10), (30, 290))

def day_badge(n, size=150):
    k = 4; s = size * k
    b = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.ellipse([0, 0, s - 1, s - 1], fill=TEAL + (255,))
    d.ellipse([s * 0.06, s * 0.06, s * 0.94, s * 0.94], outline=WHITE + (255,), width=int(s * 0.025))
    d.text((s / 2, s * 0.33), "DAY", font=F("pop_xb", int(s * 0.2)), fill=WHITE, anchor="mm")
    d.text((s / 2, s * 0.64), str(n), font=F("pop_xb", int(s * 0.44)), fill=WHITE, anchor="mm")
    b = b.resize((size, size), Image.LANCZOS).rotate(-10, resample=Image.BICUBIC, expand=True)
    return shadowed(b, blur=12, op=170)

def day_question(day, lines, size=62):
    """yellow parent-question bubble headed 'DAY n KA SAWAAL'"""
    f, hf = F("baloo", size), F("pop_xb", 30)
    lh = int(size * 1.08)
    head = f"DAY {day} KA SAWAAL"
    w = int(max(f.getlength(l) for l in lines)) + 110
    hh = 46
    h = 18 + hh + 6 + lh * len(lines) + 18
    b = Image.new("RGBA", (w, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 38, fill=YELLOW + (255,))
    d.polygon([(w - 190, h - 2), (w - 110, h - 2), (w - 70, h + 36)], fill=YELLOW + (255,))
    hw = int(hf.getlength(head)) + 44
    d.rounded_rectangle([(w - hw) // 2, 18, (w + hw) // 2, 18 + hh], hh // 2, fill=INK + (255,))
    d.text((w // 2, 18 + hh // 2), head, font=hf, fill=YELLOW, anchor="mm")
    for i, l in enumerate(lines):
        d.text((w // 2, 18 + hh + 6 + lh * i + lh // 2), l, font=f, fill=INK, anchor="mm")
    return shadowed(b, blur=18, op=170, off=(0, 10))

badge = day_badge(1)
img.alpha_composite(badge, (W - badge.width - 6, 270))
qb = day_question(1, ["Bachcha pehle bolta tha…", "ab nahi bolta?"])
img.alpha_composite(qb, ((W - qb.width) // 2, 1414))
finish(img, "parents_ke_sawaal_day1_cover.jpg")
print("ok")
