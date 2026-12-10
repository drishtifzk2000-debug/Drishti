"""YouTube thumbnail (1280x720) in the reference thumbnail style (reels/reference/thumbnails/THUMBNAIL_STYLE.md).

Usage: python3 thumbnail.py <frame.png> <selfie_segmenter.tflite> <out.png>
<frame.png> is a raw still from part 1 at t=26.95s, mirrored back (hflip) so the book title reads correctly.
Fonts come from ../../reels/din_regression/fonts.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "..", "reels", "din_regression", "fonts")
W, H = 1280, 720
RED, WHITE = (229, 20, 20), (255, 255, 255)
F = lambda n, s: ImageFont.truetype(os.path.join(FD, n), s)

FRAME, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
src = np.array(Image.open(FRAME).convert("RGB"))
FACE = (688, 298)            # face centre in the 1280x720 still (Haar box 564,174,248,248)
BOOK_BOX = (440, 330, 650, 560)

# ---- person cut-out: selfie segmenter + the bright book inside its box
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(src))).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
m = np.clip((m - 0.3) / 0.4, 0, 1)
x0, y0, x1, y1 = BOOK_BOX
lum = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32)
bm = np.zeros_like(m); bm[y0:y1, x0:x1] = np.clip((lum[y0:y1, x0:x1] - 45) / 40, 0, 1)
bm = cv2.morphologyEx(bm, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
alpha = cv2.GaussianBlur(np.maximum(m, bm), (0, 0), 1.6)

# ---- grade the subject: clarity + contrast + warmth (reference thumbnails are crisp and punchy)
img = src.astype(np.float32)
blur = cv2.GaussianBlur(img, (0, 0), 3)
img = img + 0.9 * (img - blur)                        # clarity
img = (img - 128) * 1.10 + 128 + 8
img[..., 0] *= 1.03; img[..., 2] *= 0.96
img = np.clip(img, 0, 255)

# scale so the face is big and sits right of centre
sc = 1.62
tx, ty = 860 - FACE[0] * sc, 330 - FACE[1] * sc
M = np.float32([[sc, 0, tx], [0, sc, ty]])
subj = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
a = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
subj = np.clip(subj + 0.6 * (subj - cv2.GaussianBlur(subj, (0, 0), 1.2)), 0, 255)   # re-sharpen after upscale

# ---- background: dark charcoal, soft texture, red glow (as in the references)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32) + np.array([30, 31, 34], np.float32)
rng = np.random.default_rng(7)
tex = cv2.GaussianBlur(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 3)
bg += cv2.resize(tex, (W, H))[..., None] * 9
glow = np.exp(-(((xx - 1080) / 420) ** 2 + ((yy - 40) / 260) ** 2))
bg += glow[..., None] * np.array([150, 10, 10], np.float32)
glow2 = np.exp(-(((xx - 860) / 330) ** 2 + ((yy - 360) / 330) ** 2))
bg += glow2[..., None] * np.array([40, 36, 36], np.float32)        # soft light behind the head
vig = 1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1)
bg *= vig[..., None]
# rim light: blurred mask, slightly bigger than the subject
rim = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 10)
bg += (rim - a).clip(0, 1)[..., None] * np.array([255, 200, 190], np.float32) * 0.16
comp = bg * (1 - a[..., None]) + subj * a[..., None]
can = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)).convert("RGBA")

# ---- headline: big white words + one red box (reference rule)
def text_shadow(xy, text, font):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 3, xy[1] + 6), text, font=font, fill=(0, 0, 0, 190))
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(can).text(xy, text, font=font, fill=WHITE)

f1 = F("Poppins-ExtraBold.ttf", 118)
text_shadow((44, 4), "1 Word Se", f1)
f2 = F("Poppins-ExtraBold.ttf", 112)
t2 = "Sentence!"
bx0, by0 = 40, 158
bw = int(f2.getlength(t2)) + 44; bh = 138
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(sh).rectangle([bx0 + 4, by0 + 10, bx0 + bw + 4, by0 + bh + 10], fill=(0, 0, 0, 170))
can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
d = ImageDraw.Draw(can)
d.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=RED)
d.text((bx0 + 22, by0 + bh / 2 + 4), t2, font=f2, fill=WHITE, anchor="lm")

# ---- dashed curved arrow from the red box to the book
bxs = [(x0 * sc + tx), (y0 * sc + ty), (x1 * sc + tx), (y1 * sc + ty)]
p0 = np.array([bx0 + bw * 0.55, by0 + bh + 16]); p2 = np.array([bxs[0] + 140, bxs[1] + 40]); p1 = np.array([p0[0] - 30, p2[1] + 10])
pts = [((1 - u) ** 2) * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2 for u in np.linspace(0, 1, 60)]
for i in range(0, 52, 6):
    d.line([tuple(pts[i]), tuple(pts[min(i + 3, 59)])], fill=WHITE, width=7)
tip = pts[-1]; dirv = (pts[-1] - pts[-6]); dirv /= np.linalg.norm(dirv); nrm = np.array([-dirv[1], dirv[0]])
d.polygon([tuple(tip + dirv * 8), tuple(tip - dirv * 26 + nrm * 17), tuple(tip - dirv * 26 - nrm * 17)], fill=WHITE)

can.convert("RGB").save(OUT, quality=95)
print("saved", OUT, "book box in thumb:", [int(v) for v in bxs])
