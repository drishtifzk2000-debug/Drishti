"""Day 1 cover for "Parents ke Sawaal with Drishti" from a portrait photo with a busy background.
The person is cut out, placed on the reel's dark warm backdrop, and the same lockup / DAY 1 badge /
question bubble from make_thumbnails.py are added. 1080x1920, key content inside the grid crop y=285..1635.

Usage: python3 make_cover_photo2.py <photo> <selfie_segmenter.tflite> <out.jpg> [box x0,y0,x1,y1]
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageFilter

sys.argv = [sys.argv[0]] + sys.argv[1:]
PHOTO, SEG, OUT_JPG = sys.argv[1], sys.argv[2], sys.argv[3]
BOX = tuple(int(v) for v in sys.argv[4].split(",")) if len(sys.argv) > 4 else None

# reuse the graphics helpers from the series script without running its covers
here = os.path.dirname(os.path.abspath(__file__))
src_code = open(os.path.join(here, "make_thumbnails.py"), encoding="utf-8").read()
ns = {"__file__": os.path.join(here, "make_thumbnails.py")}
helpers = src_code.split("# ---------------------------------------------------------------- graphics")[1]
helpers = helpers.split("# ---------------------------------------------------------------- series cover")[0]
day_funcs = src_code[src_code.index("def day_badge"):src_code.index("badge = day_badge(1)")]
head = src_code[src_code.index("import math"):src_code.index("# ---------------------------------------------------------------- base photo")]
head = head.replace("PHOTO, SEG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]\nos.makedirs(OUT, exist_ok=True)\n", "")
exec(head + helpers + day_funcs, ns)
W, H = ns["W"], ns["H"]
YELLOW, INK, WHITE = ns["YELLOW"], ns["INK"], ns["WHITE"]

# ---------------------------------------------------------------- cut out the person
src = Image.open(PHOTO).convert("RGB")
if BOX:
    src = src.crop(BOX)
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpp.BaseOptions(model_asset_path=SEG), output_confidence_masks=True))
a = np.ascontiguousarray(np.asarray(src))
m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=a)).confidence_masks[0].numpy_view()
m = (m[..., 0] if m.ndim == 3 else m).astype(np.float32)
m = cv2.resize(m, (src.width, src.height))
# keep only the largest blob (drops guests in the background)
hard = (m > 0.5).astype(np.uint8)
n, lab, stats, _ = cv2.connectedComponentsWithStats(hard)
if n > 1:
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    keep = cv2.dilate((lab == big).astype(np.uint8), np.ones((9, 9), np.uint8))
    m = m * keep
m = np.clip((m - 0.45) / 0.3, 0, 1)
m = cv2.erode(m, np.ones((3, 3), np.uint8))

# size so the face is ~480px tall on the cover (detected on the source first)
_g = cv2.cvtColor(np.asarray(src), cv2.COLOR_RGB2GRAY)
_cc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_f = _cc.detectMultiScale(_g, 1.1, 6, minSize=(60, 60))
SCALE = 1.62 * 340 / max(_f, key=lambda r: r[2] * r[3])[3]
pw, ph = int(src.width * SCALE), int(src.height * SCALE)
person = src.resize((pw, ph), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
pa = np.asarray(person).astype(np.float32)
pa = pa * np.array([1.04, 1.0, 0.95])          # warm grade like the reel
pa = 255 * (pa / 255) ** 0.94
mask = cv2.GaussianBlur(cv2.resize(m, (pw, ph), interpolation=cv2.INTER_CUBIC), (0, 0), 2.2)
# fade the bottom of the cut-out into the backdrop
fade_start = ph - 260
mask[fade_start:] *= np.linspace(1, 0, ph - fade_start)[:, None] ** 1.3

# soften the left/right edges where the photo itself was cropped
edge = 70
ramp = np.clip(np.minimum(np.arange(pw), pw - 1 - np.arange(pw)) / edge, 0, 1) ** 1.5
mask *= ramp[None, :]
# face position (for layout)
gray = cv2.cvtColor(np.asarray(person), cv2.COLOR_RGB2GRAY)
cc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
faces = cc.detectMultiScale(gray, 1.1, 6, minSize=(150, 150))
fx, fy, fw, fh = max(faces, key=lambda r: r[2] * r[3])
print("face in cut-out:", fx, fy, fw, fh)

# place: face centre at x=540, face top at y≈760 (under the title lockup)
ox = int(540 - (fx + fw / 2))
oy = int(770 - fy)

# ---------------------------------------------------------------- backdrop
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32) + np.array([14, 11, 10], np.float32)
r = np.sqrt(((xx - 540) / 600) ** 2 + ((yy - 1000) / 700) ** 2)
bg += (np.clip(1 - r, 0, 1) ** 1.8)[..., None] * np.array([255, 190, 60], np.float32) * 0.45
# a couple of soft bokeh dots for depth
rng = np.random.default_rng(7)
for _ in range(14):
    cx, cy, rad = rng.uniform(40, W - 40), rng.uniform(700, 1700), rng.uniform(18, 46)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    bg += (np.clip(1 - d / rad, 0, 1) ** 1.5)[..., None] * np.array([255, 200, 120]) * rng.uniform(0.08, 0.2)

full_p = np.zeros_like(bg); full_m = np.zeros((H, W, 1), np.float32)
x0, y0 = max(ox, 0), max(oy, 0)
x1, y1 = min(ox + pw, W), min(oy + ph, H)
full_p[y0:y1, x0:x1] = pa[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
full_m[y0:y1, x0:x1, 0] = mask[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
# drop bright background scraps (e.g. a gold chair) left at the hair edge on her left:
# hair there is dark, so bright pixels outside the face/neck area are background
# soft eraser over a chair-back scrap beside her hair (cover coords)
er = np.clip(1 - np.sqrt(((xx - 262) / 42) ** 2 + ((yy - 822) / 62) ** 2), 0, 1)
er = np.clip(er * 4, 0, 1)
full_m *= (1 - er)[..., None]
full_m[..., 0] = cv2.GaussianBlur(full_m[..., 0], (0, 0), 1.2)
# soft rim light around her edge
rim = cv2.GaussianBlur(full_m[..., 0], (0, 0), 18)[..., None] * (1 - full_m)
bg += rim * np.array([255, 200, 110]) * 0.35
img = bg * (1 - full_m) + full_p * full_m
fade = np.clip(1 - np.arange(H) / 900, 0, 1)[:, None, None] ** 2
img = img * (1 - 0.3 * fade)
img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

# ---------------------------------------------------------------- graphics (same as the reel / series)
tb = ns["title_block"](compact=True)
img.alpha_composite(tb, ((W - tb.width) // 2, 292))
img.alpha_composite(ns["chat_q"](100, YELLOW, INK, True, 10), (30, 290))
badge = ns["day_badge"](1)
img.alpha_composite(badge, (W - badge.width - 6, 270))
qb = ns["day_question"](1, ["Bachcha pehle bolta tha…", "ab nahi bolta?"])
face_bottom = oy + fy + fh
qy = max(1414, face_bottom + 90)            # never over the face (chin + margin)
img.alpha_composite(qb, ((W - qb.width) // 2, qy))
print("face on cover y:", oy + fy, "-", face_bottom, "| bubble y:", qy, "-", qy + qb.height)

rgb = img.convert("RGB")
rgb.save(OUT_JPG, quality=95)
gp = os.path.join(os.path.dirname(OUT_JPG), "_grid_" + os.path.basename(OUT_JPG))
rgb.crop((0, 285, W, 1635)).resize((540, 675)).save(gp)
print("ok", OUT_JPG)
