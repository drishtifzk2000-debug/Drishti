"""Day 37 reel cover (1080x1920) in the reference thumbnail style (reels/reference/thumbnails/THUMBNAIL_STYLE.md),
adapted to 9:16. Real frame of the speaker (16.2 s), cut out; prop = 3D plate + roti with "aur?" / "khatam!" bubbles.

Usage: python3 thumbnail.py <frame.png> <selfie_segmenter.tflite> <out.png>
Headline and props sit inside the centre 3:4 area (y 240-1680) so the Instagram grid crop keeps them.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "din_regression", "fonts")
AD = os.path.join(HERE, "assets")
W, H = 1080, 1920
RED, WHITE, INK, GREY, GREEN = (229, 20, 20), (255, 255, 255), (28, 24, 22), (95, 90, 88), (46, 158, 91)
F = lambda s, n="Poppins-ExtraBold.ttf": ImageFont.truetype(os.path.join(FD, n), s)
FRAME, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FACE = (340, 578)                      # Haar face centre in the 720x1280 frame (box 194,432,292,292)

src = np.array(Image.open(FRAME).convert("RGB"))
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(src))).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
m = np.clip((m - 0.45) / 0.35, 0, 1)
n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
if n > 1:
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m *= cv2.dilate((lab == keep).astype(np.float32), np.ones((15, 15), np.uint8))
alpha = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (0, 0), 1.6)
alpha[-3:] = alpha[-4]

img = src.astype(np.float32)
img = img + 0.6 * (img - cv2.GaussianBlur(img, (0, 0), 3))            # clarity
img = (img - 128) * 1.08 + 128 + 6
img[..., 0] *= 1.02; img[..., 2] *= 0.96                               # warm skin
img = np.clip(img, 0, 255)

sc = 1.6
tx, ty = 560 - FACE[0] * sc, 900 - FACE[1] * sc
M = np.float32([[sc, 0, tx], [0, sc, ty]])
subj = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
a = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
subj = np.clip(subj + 0.45 * (subj - cv2.GaussianBlur(subj, (0, 0), 1.2)), 0, 255)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32) + np.array([30, 31, 34], np.float32)
tex = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 3)
bg += cv2.resize(tex, (W, H))[..., None] * 9
bg += np.exp(-(((xx - 980) / 420) ** 2 + ((yy - 140) / 440) ** 2))[..., None] * np.array([165, 12, 12], np.float32)
bg += np.exp(-(((xx - 560) / 420) ** 2 + ((yy - 900) / 520) ** 2))[..., None] * np.array([40, 37, 37], np.float32)
bg *= (1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1))[..., None]
rim = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 10)
bg += (rim - a).clip(0, 1)[..., None] * np.array([255, 215, 205], np.float32) * 0.22
base = np.clip(bg * (1 - a[..., None]) + subj * a[..., None], 0, 255)
base *= (1 - 0.3 * np.clip((600 - yy) / 360, 0, 1))[..., None]                 # headline reads over her hair
can = Image.fromarray(base.astype(np.uint8)).convert("RGBA")

def shadow(fn, blur=9, op=190, off=(4, 9)):
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(s), off, (0, 0, 0, op))
    can.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur)))

# ---- headline: white line + one red box
line1, box = "Lunch Mein Sikhao", "Sirf 2 Words!"
f1 = F(112)
while f1.getlength(line1) > 980: f1 = F(f1.size - 4)
y1 = 250
shadow(lambda d, o, c: d.text((W / 2 + o[0], y1 + o[1]), line1, font=f1, fill=c, anchor="mt"), 8, 200, (3, 7))
ImageDraw.Draw(can).text((W / 2, y1), line1, font=f1, fill=WHITE, anchor="mt")
f2 = F(124)
bw, bh = int(f2.getlength(box)) + 56, 160
bx0, by0 = (W - bw) // 2, y1 + 150
shadow(lambda d, o, c: d.rectangle([bx0 + o[0], by0 + o[1], bx0 + bw + o[0], by0 + bh + o[1]], fill=c), 12, 180)
d = ImageDraw.Draw(can)
d.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=RED)
d.text((W / 2, by0 + bh / 2 + 6), box, font=f2, fill=WHITE, anchor="mm")

# ---- prop: 3D plate with a roti (bottom-left, on her chest, clear of the face)
def glow_paste(im, x, y):
    al = im.split()[3].filter(ImageFilter.GaussianBlur(14))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(al.point(lambda v: v * 170 // 255))
    can.alpha_composite(sh, (x + 6, y + 18)); can.alpha_composite(im, (x, y))
plate = Image.open(os.path.join(AD, "ms_fork_and_knife_with_plate_3d.png")).convert("RGBA").resize((430, 430), Image.LANCZOS)
roti = Image.open(os.path.join(AD, "ms_flatbread_3d.png")).convert("RGBA").resize((210, 210), Image.LANCZOS)
px, py = 20, 1300
glow_paste(plate, px, py)
glow_paste(roti, px + 112, py + 96)

def bubble(x, y, text, size, fill, fg, tail):
    f = F(size); w, h = int(f.getlength(text) + size * 1.3), int(size * 1.9)
    if x == "r": x = W - 40 - w
    def body(dd, o, c):
        dd.rounded_rectangle([x + o[0], y + o[1], x + w + o[0], y + h + o[1]], h // 2, fill=c)
        t = x + (h * 0.6 if tail == "left" else w - h * 0.6) + o[0]
        dd.polygon([(t - 24, y + h - 10 + o[1]), (t + 24, y + h - 10 + o[1]), (t - 34 if tail == "left" else t + 34, y + h + 38 + o[1])], fill=c)
    shadow(body, 10, 170, (4, 10))
    dd = ImageDraw.Draw(can); body(dd, (0, 0), fill)
    dd.text((x + w / 2, y + h / 2 + 3), text, font=f, fill=fg, anchor="mm")
    return x, y, w, h

b1 = bubble(60, 1170, "aur?", 74, WHITE, INK, "left")
b2 = bubble("r", 1470, "khatam!", 74, (255, 214, 64), INK, "left")

# dashed curved arrow from the red box to the plate
d = ImageDraw.Draw(can)
p0 = np.array([bx0 + 40, by0 + bh + 26]); p2 = np.array([b1[0] + 40, b1[1] - 30]); p1 = np.array([p0[0] - 160, (p0[1] + p2[1]) / 2])
pts = [((1 - u) ** 2) * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2 for u in np.linspace(0, 1, 50)]
# keep the arrow left of the face: it runs down the left edge
pts = [np.array([min(p[0], 150), p[1]]) for p in pts]
for i in range(0, 42, 6): d.line([tuple(pts[i]), tuple(pts[min(i + 3, 49)])], fill=WHITE, width=8)
tip = pts[-1]; dv = pts[-1] - pts[-5]; dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
d.polygon([tuple(tip + dv * 8), tuple(tip - dv * 28 + nv * 19), tuple(tip - dv * 28 - nv * 19)], fill=WHITE)

can.convert("RGB").save(OUT)
print("saved", OUT)
