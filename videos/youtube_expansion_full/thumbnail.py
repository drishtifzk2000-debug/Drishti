"""YouTube thumbnail (1280x720) for the full Expansion Technique video.

Usage: python3 thumbnail.py <frame.png> <out.png>
The frame is a raw still from the source clip (part 3, t=10.5s). Fonts come from ../../reels/din_regression/fonts,
the 3D emoji from ../youtube_expansion_part6/assets (Microsoft Fluent UI Emoji, MIT).
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "..", "reels", "din_regression", "fonts")
AD = os.path.join(HERE, "..", "youtube_expansion_part6", "assets")
W, H = 1280, 720
YELLOW, WHITE, INK = (255, 210, 63), (255, 255, 255), (20, 16, 14)
CORAL, GREEN = (226, 92, 80), (46, 158, 91)
F = lambda n, s: ImageFont.truetype(os.path.join(FD, {"xb": "Poppins-ExtraBold.ttf", "b": "Poppins-Bold.ttf"}[n]), s)

src = Image.open(sys.argv[1]).convert("RGB")
# face ~ (633, 297) in the 1280x720 frame -> scale and put it on the right third
sc = 1.42
big = src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)
fx, fy = 633 * sc, 297 * sc
ox, oy = int(905 - fx), int(320 - fy)
can = Image.new("RGB", (W, H), (10, 9, 9))
can.paste(big.filter(ImageFilter.UnsharpMask(2, 70, 2)), (ox, oy))
# subtle grade: lift face, warm
a = np.asarray(can).astype(np.float32)
a = np.clip((a - 128) * 1.08 + 128 + 6, 0, 255); a[..., 0] *= 1.03; a[..., 2] *= 0.97
can = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")

# left dark gradient so text pops; warm spotlight behind the head
grad = np.zeros((H, W, 4), np.uint8)
x = np.arange(W)
alpha = np.clip((760 - x) / 420, 0, 1) ** 1.2 * 235
grad[..., :3] = (12, 10, 10); grad[..., 3] = alpha.astype(np.uint8)[None, :]
can.alpha_composite(Image.fromarray(grad))
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse([700, -40, 1180, 520], fill=(255, 190, 60, 50))
can.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))

d = ImageDraw.Draw(can)

def stroked(xy, text, font, fill, stroke=9, anchor="la"):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 6, xy[1] + 8), text, font=font, fill=(0, 0, 0, 200), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(can).text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=INK)

def pill(x, y, text, font, bg, fg, padx=26, h=None, r=None):
    tw = font.getlength(text); h = h or int(font.size * 1.55); r = r or h // 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 4, y + 8, x + tw + 2 * padx + 4, y + h + 8], r, fill=(0, 0, 0, 150))
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    dd = ImageDraw.Draw(can)
    dd.rounded_rectangle([x, y, x + tw + 2 * padx, y + h], r, fill=bg)
    dd.text((x + padx, y + h / 2 + 2), text, font=font, fill=fg, anchor="lm")
    return x + tw + 2 * padx

# top label
pill(46, 40, "EXPANSION TECHNIQUE", F("xb", 34), YELLOW, INK, h=60)
# headline
stroked((46, 128), "BACHCHA SIRF", F("xb", 84), WHITE)
stroked((46, 222), "1 WORD", F("xb", 128), YELLOW)
stroked((46, 362), "BOLTA HAI?", F("xb", 84), WHITE)
# word blocks: paani -> paani chahiye?
y = 500
x1 = pill(46, y, "paani", F("xb", 46), CORAL, WHITE, h=82, r=22)
ax = x1 + 18; ay = y + 41
d = ImageDraw.Draw(can)
d.line([(ax, ay), (ax + 50, ay)], fill=YELLOW, width=12)
d.polygon([(ax + 46, ay - 22), (ax + 80, ay), (ax + 46, ay + 22)], fill=YELLOW)
pill(ax + 96, y, "paani chahiye?", F("xb", 46), GREEN, WHITE, h=82, r=22)

# 3D emoji accents (child + sparkles) near the speaker, never on the face
def emoji(name, size, x, y, rot=0):
    im = Image.open(os.path.join(AD, name + ".png")).convert("RGBA").resize((size, size), Image.LANCZOS).rotate(rot, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); a_ = im.split()[3].point(lambda v: v * 0.55)
    sh.paste((0, 0, 0, 255), (x + 6, y + 12), a_)
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8))); can.alpha_composite(im, (x, y))
emoji("f_speech_balloon", 150, 1110, 70, -8)
emoji("f_child", 150, 1105, 430, 6)

# thin yellow frame
ImageDraw.Draw(can).rectangle([0, 0, W - 1, H - 1], outline=YELLOW, width=10)
can.convert("RGB").save(sys.argv[2], quality=95)
print("saved", sys.argv[2])
