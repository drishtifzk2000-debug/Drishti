"""Flat illustrations for the Din 1 carousel (drawn with PIL, supersampled).
All functions return RGBA images."""
import math
from PIL import Image, ImageDraw, ImageFilter

SS = 3  # supersample
SKIN_KID = (240, 192, 152)
SKIN_MOM = (222, 165, 125)
HAIR = (45, 32, 28)
BLUSH = (245, 140, 140, 120)
WOOD = (214, 160, 104)
WOOD_D = (180, 125, 75)
INK = (30, 22, 18)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def s(self, *v):
        return [x * SS for x in v]

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=0):
        self.d.ellipse(self.s(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill, outline=outline, width=width * SS)

    def rr(self, x0, y0, x1, y1, r, fill, outline=None, width=0):
        self.d.rounded_rectangle(self.s(x0, y0, x1, y1), r * SS, fill=fill, outline=outline, width=width * SS)

    def poly(self, pts, fill):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=int(width * SS), joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            self.ell(x, y, width / 2, width / 2, fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        self.d.arc(self.s(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill, width=int(width * SS))

    def pie(self, cx, cy, rx, ry, a0, a1, fill):
        self.d.pieslice(self.s(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill)

    def chord(self, cx, cy, rx, ry, a0, a1, fill):
        self.d.chord(self.s(cx - rx, cy - ry, cx + rx, cy + ry), a0, a1, fill=fill)

    def blush(self, cx, cy, rx, ry):
        lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse(self.s(cx - rx, cy - ry, cx + rx, cy + ry), fill=BLUSH)
        self.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3 * SS)))
        self.d = ImageDraw.Draw(self.im)

    def out(self, scale=1.0):
        return self.im.resize((int(self.w * scale), int(self.h * scale)), Image.LANCZOS)


# ------------------------------------------------------------------ food
def roti(c, cx, cy, r, steam=False):
    c.ell(cx, cy, r, r * 0.92, (236, 190, 120), (200, 145, 80), 3)
    import random
    rnd = random.Random(int(cx * 7 + cy))
    for _ in range(int(r / 5)):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, r * 0.8)
        s = rnd.uniform(r * .05, r * .11)
        c.ell(cx + rr * math.cos(a), cy + rr * math.sin(a) * .9, s, s * .7, (178, 112, 55, 210))
    if steam:
        for k, dx in enumerate((-r * .4, 0, r * .4)):
            pts = [(cx + dx + r * .12 * math.sin(t / 5 * math.pi * 2 + k), cy - r - 8 - t * r * .11) for t in range(9)]
            c.line(pts, (190, 190, 195, 230), max(3, r * .07))


def dal_bowl(c, cx, cy, r):
    c.ell(cx, cy + r * .15, r * 1.02, r * .55, (200, 185, 170))
    c.pie(cx, cy - r * .1, r, r * .95, 0, 180, WHITE)
    c.ell(cx, cy - r * .1, r, r * .32, (250, 194, 40))
    for dx, dy in ((-.4, -.05), (.3, .02), (0, -.15), (.55, -.12)):
        c.ell(cx + dx * r, cy - r * .1 + dy * r, r * .07, r * .05, (225, 145, 20))
    c.arc(cx, cy - r * .1, r, r * .32, 0, 360, (225, 210, 195), 2)


def plate(c, cx, cy, r):
    c.ell(cx, cy, r, r * .42, WHITE, (225, 212, 195), 3)
    c.ell(cx, cy, r * .78, r * .32, None, (236, 226, 212), 2)


def spoon(c, x0, y0, x1, y1, food=True):
    c.line([(x0, y0), (x1, y1)], (175, 178, 185), 9)
    ang = math.atan2(y1 - y0, x1 - x0)
    hx, hy = x1 + 22 * math.cos(ang), y1 + 22 * math.sin(ang)
    c.ell(hx, hy, 26, 19, (190, 192, 198))
    if food:
        c.ell(hx, hy - 4, 19, 12, (250, 194, 40))


# ------------------------------------------------------------------ people
def kid_head(c, cx, cy, r, mouth="open", eyes="open"):
    c.ell(cx - r * .95, cy + r * .05, r * .2, r * .24, SKIN_KID)           # ears
    c.ell(cx + r * .95, cy + r * .05, r * .2, r * .24, SKIN_KID)
    c.ell(cx, cy, r, r * .97, SKIN_KID)
    # hair: cap + a curl
    c.chord(cx, cy - r * .02, r * 1.02, r * .99, 192, 348, HAIR)
    c.ell(cx - r * .2, cy - r * .78, r * .42, r * .2, HAIR)
    c.arc(cx + r * .12, cy - r * 1.02, r * .16, r * .16, 120, 400, HAIR, r * .07)
    # eyes
    ey = cy + r * .1
    for ex in (cx - r * .38, cx + r * .38):
        if eyes == "open":
            c.ell(ex, ey, r * .12, r * .14, INK)
            c.ell(ex + r * .04, ey - r * .05, r * .04, r * .04, WHITE)
        else:  # happy closed
            c.arc(ex, ey + r * .04, r * .13, r * .1, 200, 340, INK, r * .05)
    c.blush(cx - r * .62, cy + r * .38, r * .17, r * .1)
    c.blush(cx + r * .62, cy + r * .38, r * .17, r * .1)
    my = cy + r * .45
    if mouth == "open":
        c.pie(cx, my - r * .08, r * .22, r * .22, 0, 180, (150, 45, 50))
        c.ell(cx, my + r * .07, r * .1, r * .05, (235, 110, 110))
    elif mouth == "o":
        c.ell(cx, my + r * .02, r * .09, r * .11, (150, 45, 50))
    else:
        c.arc(cx, my - r * .05, r * .2, r * .14, 20, 160, (150, 45, 50), r * .06)


def high_chair_kid(w=620, h=700, hold="roti", mouth="open", eyes="open", hand_ear=False):
    """toddler in a wooden high chair with tray, plate of roti + dal"""
    c = Canvas(w, h)
    cx = w / 2
    # chair back + legs
    c.rr(cx - 190, 170, cx + 190, 560, 70, WOOD)
    c.rr(cx - 160, 200, cx + 160, 540, 55, (232, 182, 128))
    c.line([(cx - 160, 560), (cx - 230, h - 12)], WOOD_D, 22)
    c.line([(cx + 160, 560), (cx + 230, h - 12)], WOOD_D, 22)
    c.line([(cx - 200, h - 120), (cx + 200, h - 120)], WOOD_D, 14)
    # body
    shirt = (110, 186, 222)
    c.rr(cx - 120, 330, cx + 120, 520, 60, shirt)
    c.pie(cx, 345, 70, 60, 0, 180, WHITE)                      # bib
    c.ell(cx, 380, 12, 12, (255, 210, 63))
    head_cy = 250
    # arms
    if hand_ear:
        c.line([(cx + 105, 370), (cx + 160, 300), (cx + 150, 255)], shirt, 44)
        c.ell(cx + 150, 245, 30, 32, SKIN_KID)
        c.line([(cx - 105, 380), (cx - 140, 455)], shirt, 44)
        c.ell(cx - 140, 470, 28, 28, SKIN_KID)
    elif hold == "roti":
        c.line([(cx - 105, 380), (cx - 150, 455)], shirt, 44)
        c.ell(cx - 150, 470, 28, 28, SKIN_KID)
        c.line([(cx + 105, 375), (cx + 175, 330)], shirt, 44)
    else:
        c.line([(cx - 105, 380), (cx - 150, 455)], shirt, 44)
        c.line([(cx + 105, 380), (cx + 150, 455)], shirt, 44)
        c.ell(cx - 150, 470, 28, 28, SKIN_KID)
        c.ell(cx + 150, 470, 28, 28, SKIN_KID)
    kid_head(c, cx, head_cy, 120, mouth=mouth, eyes=eyes)
    # tray + plate
    c.rr(cx - 270, 470, cx + 270, 530, 26, (245, 245, 240), (215, 205, 190), 3)
    plate(c, cx + 20, 478, 150)
    roti(c, cx - 40, 470, 62)
    dal_bowl(c, cx + 90, 470, 52)
    if hold == "roti" and not hand_ear:
        roti(c, cx + 195, 305, 48, steam=True)
        c.ell(cx + 180, 335, 28, 28, SKIN_KID)
    if hand_ear:
        for k in range(3):
            c.arc(cx + 190, 245, 40 + k * 26, 50 + k * 30, -50, 50, (64, 196, 180), 7)
    return c.out()


def mom(w=600, h=640, pointing=True, mouth="talk", spoon_out=False):
    """mom, half body, facing slightly right, talking"""
    c = Canvas(w, h)
    cx, hy, r = 240, 200, 105
    # hair behind
    c.rr(cx - 125, 150, cx + 125, 430, 90, HAIR)
    # body (kurta) + dupatta
    kurta = (236, 98, 80)
    c.poly([(cx - 60, 300), (cx + 60, 300), (cx + 165, 420), (cx - 165, 420)], kurta)
    c.rr(cx - 165, 360, cx + 165, h + 60, 110, kurta)
    c.poly([(cx - 60, 305), (cx - 10, 305), (cx + 110, h), (cx + 50, h)], (255, 210, 63))
    # neck + head
    c.rr(cx - 30, 270, cx + 30, 330, 20, SKIN_MOM)
    c.ell(cx, hy, r * .9, r, SKIN_MOM)
    # fringe / parting
    c.chord(cx, hy - 4, r * .93, r * 1.0, 185, 355, HAIR)
    c.poly([(cx - 8, hy - r), (cx + 8, hy - r), (cx + r * .7, hy - 20), (cx + r * .6, hy - 10)], HAIR)
    c.ell(cx, hy - r * .25, 7, 7, (210, 40, 60))                     # bindi
    for ex in (cx - 34, cx + 34):
        c.arc(ex, hy + 10, 16, 12, 200, 340, INK, 5)                  # smiling eyes
    c.ell(cx - 92, hy + 40, 9, 9, (240, 190, 60))                    # earrings
    c.ell(cx + 92, hy + 40, 9, 9, (240, 190, 60))
    c.blush(cx - 55, hy + 40, 18, 10)
    c.blush(cx + 55, hy + 40, 18, 10)
    if mouth == "talk":
        c.pie(cx, hy + 48, 22, 18, 0, 180, (160, 50, 55))
    else:
        c.arc(cx, hy + 40, 24, 16, 20, 160, (160, 50, 55), 5)
    # arm
    if spoon_out:
        c.line([(cx + 120, 420), (cx + 220, 380)], kurta, 46)
        c.ell(cx + 235, 375, 26, 26, SKIN_MOM)
        spoon(c, cx + 230, 380, cx + 300, 350)
    elif pointing:
        c.line([(cx + 120, 420), (cx + 220, 360)], kurta, 46)
        c.ell(cx + 236, 350, 26, 26, SKIN_MOM)
        c.line([(cx + 245, 342), (cx + 270, 325)], SKIN_MOM, 14)
    return c.out()


def milk_glass(w=160, h=200):
    c = Canvas(w, h)
    c.poly([(30, 20), (130, 20), (118, 190), (42, 190)], (225, 238, 245))
    c.poly([(36, 60), (124, 60), (118, 186), (42, 186)], WHITE)
    c.arc(80, 60, 44, 8, 0, 360, (215, 225, 232), 3)
    return c.out()


def food_icon(kind, size=180):
    c = Canvas(300, 300)
    if kind == "roti":
        plate(c, 150, 200, 130); roti(c, 150, 180, 85, steam=True)
    elif kind == "dal":
        dal_bowl(c, 150, 190, 105)
    elif kind == "spoon":
        dal_bowl(c, 120, 210, 80); spoon(c, 270, 40, 200, 110)
    elif kind == "milk":
        g = milk_glass(); c.im.alpha_composite(g.resize((g.width * SS, g.height * SS)), (70 * SS, 60 * SS))
    return c.out(size / 300)
