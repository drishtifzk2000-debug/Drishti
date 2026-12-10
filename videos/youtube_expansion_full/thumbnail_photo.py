"""YouTube thumbnail (1280x720) from a portrait photo, in the reference thumbnail style
(reels/reference/thumbnails/THUMBNAIL_STYLE.md).

Usage: python3 thumbnail_photo.py <photo.jpg> <selfie_segmenter.tflite> <out.png>
Prop = two speech bubbles ("paani" -> "paani chahiye?") that show the Expansion idea.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "..", "reels", "din_regression", "fonts")
W, H = 1280, 720
RED, WHITE, INK = (229, 20, 20), (255, 255, 255), (28, 24, 22)
F = lambda n, s: ImageFont.truetype(os.path.join(FD, n), s)
PHOTO, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FACE = (677, 568)            # Haar face centre in the 1080x1920 photo (box 331,222,693,693)

src = np.array(Image.open(PHOTO).convert("RGB"))
sh_, sw_ = src.shape[:2]

# ---- cut-out
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(src))).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
m = np.clip((m - 0.55) / 0.35, 0, 1)
n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))   # keep only her (largest blob)
if n > 1:
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m *= cv2.dilate((lab == keep).astype(np.float32), np.ones((25, 25), np.uint8))
edge = np.minimum(np.clip(np.arange(sw_) / 90, 0, 1), np.clip((sw_ - 1 - np.arange(sw_)) / 90, 0, 1))
m *= edge[None, :]                                                                   # photo is cropped at the sides
m = cv2.erode(m, np.ones((7, 7), np.uint8))
alpha = cv2.GaussianBlur(m, (0, 0), 2.5)

img = src.astype(np.float32)
img = img + 0.7 * (img - cv2.GaussianBlur(img, (0, 0), 4))           # clarity
img = (img - 128) * 1.08 + 128 + 4
img[..., 2] *= 0.97
img = np.clip(img, 0, 255)

sc = 0.56
tx, ty = 1015 - FACE[0] * sc, 345 - FACE[1] * sc
M = np.float32([[sc, 0, tx], [0, sc, ty]])
subj = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_AREA)
a = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
subj = np.clip(subj + 0.35 * (subj - cv2.GaussianBlur(subj, (0, 0), 1.0)), 0, 255)

# ---- background
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32) + np.array([30, 31, 34], np.float32)
tex = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 3)
bg += cv2.resize(tex, (W, H))[..., None] * 9
bg += np.exp(-(((xx - 1150) / 430) ** 2 + ((yy - 30) / 280) ** 2))[..., None] * np.array([160, 12, 12], np.float32)
bg += np.exp(-(((xx - 1010) / 330) ** 2 + ((yy - 330) / 330) ** 2))[..., None] * np.array([46, 42, 42], np.float32)
bg *= (1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1))[..., None]
rim = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 9)
bg += (rim - a).clip(0, 1)[..., None] * np.array([255, 210, 200], np.float32) * 0.22
can = Image.fromarray(np.clip(bg * (1 - a[..., None]) + subj * a[..., None], 0, 255).astype(np.uint8)).convert("RGBA")

def shadow(draw_fn, blur=8, op=180, off=(4, 8)):
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(s), off, (0, 0, 0, op))
    can.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur)))

# ---- headline
f1 = F("Poppins-ExtraBold.ttf", 118)
shadow(lambda d, o, c: d.text((44 + o[0], 4 + o[1]), "1 Word Se", font=f1, fill=c), 7, 190, (3, 6))
ImageDraw.Draw(can).text((44, 4), "1 Word Se", font=f1, fill=WHITE)
f2 = F("Poppins-ExtraBold.ttf", 112); t2 = "Sentence!"
bx0, by0 = 40, 158; bw = int(f2.getlength(t2)) + 44; bh = 138
shadow(lambda d, o, c: d.rectangle([bx0 + o[0], by0 + o[1] + 2, bx0 + bw + o[0], by0 + bh + o[1] + 2], fill=c), 10, 170)
d = ImageDraw.Draw(can)
d.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=RED)
d.text((bx0 + 22, by0 + bh / 2 + 4), t2, font=f2, fill=WHITE, anchor="lm")

# ---- prop: speech bubbles
def bubble(x, y, text, size, fill, fg, tail="left"):
    f = F("Poppins-ExtraBold.ttf", size); tw = f.getlength(text); w, h = int(tw + size * 1.3), int(size * 1.9)
    def body(dd, o, c):
        dd.rounded_rectangle([x + o[0], y + o[1], x + w + o[0], y + h + o[1]], h // 2, fill=c)
        tx_ = x + (h * 0.55 if tail == "left" else w - h * 0.55) + o[0]
        dd.polygon([(tx_ - 22, y + h - 8 + o[1]), (tx_ + 22, y + h - 8 + o[1]), (tx_ - 30 if tail == "left" else tx_ + 30, y + h + 34 + o[1])], fill=c)
    shadow(body, 9, 160, (4, 10))
    dd = ImageDraw.Draw(can); body(dd, (0, 0), fill)
    dd.text((x + w / 2, y + h / 2 + 3), text, font=f, fill=fg, anchor="mm")
    return x, y, w, h

b1 = bubble(48, 352, "paani", 50, (238, 238, 240), (90, 86, 84))
b2 = bubble(150, 520, "paani chahiye?", 62, WHITE, INK)
# dashed arrow from the small bubble to the big one
d = ImageDraw.Draw(can)
p0 = np.array([b1[0] + b1[2] + 18, b1[1] + b1[3] * 0.55]); p2 = np.array([b2[0] + b2[2] * 0.62, b2[1] - 12]); p1 = np.array([p2[0] + 10, p0[1]])
pts = [((1 - u) ** 2) * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2 for u in np.linspace(0, 1, 50)]
for i in range(0, 42, 6): d.line([tuple(pts[i]), tuple(pts[min(i + 3, 49)])], fill=WHITE, width=7)
tip = pts[-1]; dv = pts[-1] - pts[-6]; dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
d.polygon([tuple(tip + dv * 8), tuple(tip - dv * 26 + nv * 17), tuple(tip - dv * 26 - nv * 17)], fill=WHITE)

can.convert("RGB").save(OUT, quality=95)
print("saved", OUT)
