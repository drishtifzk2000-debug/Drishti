"""Vertical 1080x1920 cover thumbnails for the 3 Expansion Shorts (YouTube Shorts + Instagram Reel cover),
in the reference thumbnail style (reels/reference/thumbnails/THUMBNAIL_STYLE.md) adapted to 9:16.

Usage: python3 make_thumbs.py <photo> <selfie_segmenter.tflite> <out_dir>
Headline and bubbles sit inside the centre 3:4 area (y 240-1680) so the Instagram grid crop keeps them.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "..", "din_regression", "fonts")
W, H = 1080, 1920
RED, WHITE, INK, GREY = (229, 20, 20), (255, 255, 255), (28, 24, 22), (95, 90, 88)
F = lambda s: ImageFont.truetype(os.path.join(FD, "Poppins-ExtraBold.ttf"), s)
PHOTO, SEG, OUTD = sys.argv[1], sys.argv[2], sys.argv[3]

src = np.array(Image.open(PHOTO).convert("RGB"))[:, 206:1234]     # drop the grey side bars
sh_, sw_ = src.shape[:2]

# ---- cut-out
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(src))).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
m = np.clip((m - 0.5) / 0.35, 0, 1)
n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
if n > 1:
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m *= cv2.dilate((lab == keep).astype(np.float32), np.ones((25, 25), np.uint8))
m = cv2.erode(m, np.ones((5, 5), np.uint8))
alpha = cv2.GaussianBlur(m, (0, 0), 2.5)
alpha[-4:] = alpha[-5]                        # photo ends at the chest: let her run off the bottom edge

img = src.astype(np.float32)
img = img + 0.6 * (img - cv2.GaussianBlur(img, (0, 0), 4))            # clarity
img = (img - 128) * 1.07 + 128 + 3
img[..., 2] *= 0.97
img = np.clip(img, 0, 255)

sc = 1.05
tx, ty = (W - sw_ * sc) / 2, H - sh_ * sc
M = np.float32([[sc, 0, tx], [0, sc, ty]])
subj = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
a = cv2.warpAffine(alpha, M, (W, H), flags=cv2.INTER_LINEAR)
subj = np.clip(subj + 0.3 * (subj - cv2.GaussianBlur(subj, (0, 0), 1.0)), 0, 255)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32) + np.array([30, 31, 34], np.float32)
tex = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 3)
bg += cv2.resize(tex, (W, H))[..., None] * 9
bg += np.exp(-(((xx - 980) / 420) ** 2 + ((yy - 120) / 420) ** 2))[..., None] * np.array([165, 12, 12], np.float32)
bg += np.exp(-(((xx - 540) / 420) ** 2 + ((yy - 900) / 520) ** 2))[..., None] * np.array([40, 37, 37], np.float32)
bg *= (1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1))[..., None]
rim = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 10)
bg += (rim - a).clip(0, 1)[..., None] * np.array([255, 215, 205], np.float32) * 0.2
BASE = np.clip(bg * (1 - a[..., None]) + subj * a[..., None], 0, 255).astype(np.uint8)
# darken the top so the headline reads over her hair
BASE = (BASE * (1 - 0.35 * np.clip((620 - yy) / 380, 0, 1))[..., None]).astype(np.uint8)


def make(name, line1, box, bubbles, strike=None):
    can = Image.fromarray(BASE).convert("RGBA")

    def shadow(fn, blur=9, op=190, off=(4, 9)):
        s = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(s), off, (0, 0, 0, op))
        can.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur)))

    def fit(text, size, maxw):
        while F(size).getlength(text) > maxw: size -= 4
        return F(size)

    f1 = fit(line1, 128, 960)
    y1 = 250
    shadow(lambda d, o, c: d.text((W / 2 + o[0], y1 + o[1]), line1, font=f1, fill=c, anchor="mt"), 8, 200, (3, 7))
    ImageDraw.Draw(can).text((W / 2, y1), line1, font=f1, fill=WHITE, anchor="mt")
    f2 = fit(box, 124, 900)
    bw, bh = int(f2.getlength(box)) + 56, 160
    bx0, by0 = (W - bw) // 2, y1 + 170
    shadow(lambda d, o, c: d.rectangle([bx0 + o[0], by0 + o[1], bx0 + bw + o[0], by0 + bh + o[1]], fill=c), 12, 180)
    d = ImageDraw.Draw(can)
    d.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=RED)
    d.text((W / 2, by0 + bh / 2 + 6), box, font=f2, fill=WHITE, anchor="mm")

    def bubble(x, y, text, size, fill, fg, tail):
        f = F(size); w, h = int(f.getlength(text) + size * 1.3), int(size * 1.9)
        if x == "r": x = W - 50 - w
        def body(dd, o, c):
            dd.rounded_rectangle([x + o[0], y + o[1], x + w + o[0], y + h + o[1]], h // 2, fill=c)
            t = x + (h * 0.6 if tail == "left" else w - h * 0.6) + o[0]
            dd.polygon([(t - 24, y + 10 + o[1]), (t + 24, y + 10 + o[1]), (t - 34 if tail == "left" else t + 34, y - 38 + o[1])], fill=c)
        shadow(body, 10, 170, (4, 10))
        dd = ImageDraw.Draw(can); body(dd, (0, 0), fill)
        dd.text((x + w / 2, y + h / 2 + 3), text, font=f, fill=fg, anchor="mm")
        return x, y, w, h

    bs = [bubble(*b) for b in bubbles]
    if strike is not None:                       # red X badge on a "don't do this" bubble
        x, y, w, h = bs[strike]
        cx, cy, r = x + w - 10, y + h - 6, 46
        shadow(lambda dd, o, c: dd.ellipse([cx - r + o[0], cy - r + o[1], cx + r + o[0], cy + r + o[1]], fill=c), 8, 170, (3, 7))
        d = ImageDraw.Draw(can)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=6)
        k = 18
        d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=WHITE, width=11)
        d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=WHITE, width=11)
    if len(bs) == 2 and strike is None:          # dashed arrow small bubble -> big bubble
        (x0, y0, w0, h0), (x2, y2, w2, h2) = bs
        p0 = np.array([x0 + w0 * 0.5, y0 + h0 + 14]); p2 = np.array([x2 - 16, y2 + h2 * 0.5]); p1 = np.array([p0[0], p2[1]])
        pts = [((1 - u) ** 2) * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2 for u in np.linspace(0, 1, 40)]
        d = ImageDraw.Draw(can)
        for i in range(0, 33, 6): d.line([tuple(pts[i]), tuple(pts[min(i + 3, 39)])], fill=WHITE, width=8)
        tip = pts[-1]; dv = pts[-1] - pts[-5]; dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
        d.polygon([tuple(tip + dv * 8), tuple(tip - dv * 28 + nv * 19), tuple(tip - dv * 28 - nv * 19)], fill=WHITE)

    out = os.path.join(OUTD, f"Thumb_{name}.png")
    can.convert("RGB").save(out)
    print("saved", out)


os.makedirs(OUTD, exist_ok=True)
# s1: child says "paani", parent just says "ye lo" (crossed out)
make("s1_ye_lo", "Aap Bhi Bolte Ho", '"Ye Lo"?',
     [(60, 1430, "paani", 58, (236, 236, 238), GREY, "left"), ("r", 1530, "ye lo.", 76, WHITE, INK, "right")], strike=1)
# s2: the pressure mistake
make("s2_galtiyan", "Ye 2 Galtiyan", "Mat Karna!",
     [(60, 1470, "Bolo! Repeat karo!", 70, WHITE, INK, "left")], strike=0)
# s3: gaadi -> laal gaadi
make("s3_examples", "1 Word Se", "Sentence!",
     [(60, 1420, "gaadi", 58, (236, 236, 238), GREY, "left"), ("r", 1540, "laal gaadi!", 76, WHITE, INK, "right")])
