"""Animated reel: Mummy & Papa discuss "Mahino se therapy chal rahi hai, result nahi... therapist change karein?"
1080x1920, 30 fps. Characters drawn in code (flat style), original synthesized music + soft talk blips.

Usage: python3 render.py <out.mp4>
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "reels", "carousel_din1"))
import illus
from illus import Canvas, HAIR, INK, WHITE

OUT = sys.argv[1]
W, H, FPS = 1080, 1920, 30
FD = os.path.join(HERE, "..", "..", "reels", "din_regression", "fonts")
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, {
        "baloo": "Baloo2-ExtraBold.ttf", "baloo_sb": "Baloo2-SemiBold.ttf", "kalam": "Kalam-Bold.ttf",
        "pop": "Poppins-Bold.ttf", "pop_xb": "Poppins-ExtraBold.ttf", "pop_sb": "Poppins-SemiBold.ttf"}[name]), size)
YELLOW = (255, 210, 63); TEAL = (40, 170, 155); CORAL = (236, 98, 80)

# ---------------------------------------------------------------- script
# (speaker, text with *highlight*, mood of the speaker, mood of the listener)
LINES = [
    ("M", "Suniye… *mahino se* beta therapy le raha hai.", "worry", "neutral"),
    ("M", "Par mujhe *koi khaas result* nahi dikh raha.", "worry", "think"),
    ("D", "Haan… bolna toh abhi bhi *utna hi* hai.", "think", "worry"),
    ("M", "Kya hum *therapist change* kar lein?", "worry", "think"),
    ("D", "Ho sakta hai. Par pehle therapist se *khul ke baat* karte hain.", "smile", "worry"),
    ("M", "Kya poochenge?", "worry", "smile"),
    ("D", "*Goals* kya hain, *progress* kaise check ho rahi hai…", "smile", "neutral"),
    ("D", "…aur *ghar pe* humein kya practice karni hai.", "smile", "neutral"),
    ("M", "Aur agar phir bhi baat *clear* na hui?", "worry", "smile"),
    ("D", "Toh kisi aur speech therapist se *second opinion* lenge.", "smile", "neutral"),
    ("M", "Theek hai. Bas beta *jaldi bolna* seekh jaaye.", "smile", "smile"),
]
START = 1.0
TIMES = []
t = START
for sp, txt, *_ in LINES:
    n = len(txt.replace("*", ""))
    dur = max(2.4, 1.0 + 0.062 * n)
    TIMES.append((t, t + dur))
    t += dur + 0.25
END_T = t + 0.2
TOTAL = END_T + 5.0
NFR = int(TOTAL * FPS)
print(f"total {TOTAL:.1f}s")

def ease_out_back(x):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def clamp(x, a=0, b=1): return max(a, min(b, x))

# ---------------------------------------------------------------- characters
SKIN_M = (222, 165, 125); SKIN_D = (205, 150, 112)
_cache = {}

def eyes(c, cx, ey, dx, blink, look, r=11):
    for ex in (cx - dx, cx + dx):
        if blink:
            c.arc(ex, ey + 2, r + 2, 6, 10, 170, INK, 4)
        else:
            c.ell(ex + look, ey, r, r * 1.25, INK)
            c.ell(ex + look + 3, ey - 5, 3.5, 3.5, WHITE)

def mouth(c, cx, my, lvl, mood):
    red = (160, 50, 55)
    if lvl == 0:
        if mood == "smile":
            c.arc(cx, my - 6, 22, 14, 20, 160, red, 5)
        elif mood == "worry":
            c.arc(cx, my + 8, 16, 9, 200, 340, red, 5)
        else:
            c.line([(cx - 12, my), (cx + 12, my)], red, 5)
    else:
        h = 8 if lvl == 1 else 15
        c.ell(cx, my + 2, 15 if lvl == 1 else 17, h, red)
        if lvl == 2:
            c.ell(cx, my + 10, 9, 4, (235, 110, 110))

def brows(c, cx, by, dx, mood, col, w=5):
    if mood == "worry":
        c.line([(cx - dx - 22, by + 6), (cx - dx + 18, by - 6)], col, w)
        c.line([(cx + dx - 18, by - 6), (cx + dx + 22, by + 6)], col, w)
    elif mood == "think":
        c.line([(cx - dx - 20, by), (cx - dx + 20, by)], col, w)
        c.line([(cx + dx - 20, by - 8), (cx + dx + 20, by - 2)], col, w)
    else:
        c.arc(cx - dx, by + 8, 22, 10, 200, 340, col, w)
        c.arc(cx + dx, by + 8, 22, 10, 200, 340, col, w)

def mom_sprite(lvl, blink, mood, sweat=False):
    key = ("M", lvl, blink, mood, sweat)
    if key in _cache: return _cache[key]
    c = Canvas(560, 540)
    cx, hy, r = 280, 230, 105
    kurta = CORAL
    c.rr(cx - 132, 150, cx + 132, 500, 95, HAIR)
    c.rr(cx - 175, 390, cx + 175, 900, 130, kurta)
    c.rr(cx - 30, 300, cx + 30, 360, 20, SKIN_M)
    c.poly([(cx - 70, 395), (cx - 20, 395), (cx + 125, 760), (cx + 65, 760)], YELLOW)
    c.ell(cx, hy, r * .9, r, SKIN_M)
    c.chord(cx, hy - 4, r * .93, r * 1.0, 185, 355, HAIR)
    c.rr(cx - r * .98, hy - 40, cx - r * .66, hy + 150, 30, HAIR)
    c.rr(cx + r * .66, hy - 40, cx + r * .98, hy + 150, 30, HAIR)
    c.ell(cx, hy - r * .3, 6, 6, (210, 40, 60))
    c.ell(cx - 90, hy + 48, 8, 8, (240, 190, 60)); c.ell(cx + 90, hy + 48, 8, 8, (240, 190, 60))
    brows(c, cx, hy - 26, 36, mood, HAIR)
    eyes(c, cx, hy + 10, 36, blink, 4)
    c.blush(cx - 55, hy + 42, 17, 9); c.blush(cx + 55, hy + 42, 17, 9)
    mouth(c, cx, hy + 58, lvl, mood)
    if sweat:
        c.poly([(cx + 95, hy - 70), (cx + 82, hy - 40), (cx + 108, hy - 40)], (130, 200, 240))
        c.ell(cx + 95, hy - 38, 13, 13, (130, 200, 240))
    im = c.out(1.2); _cache[key] = im
    return im

def dad_sprite(lvl, blink, mood):
    key = ("D", lvl, blink, mood)
    if key in _cache: return _cache[key]
    c = Canvas(560, 540)
    cx, hy, r = 280, 225, 108
    shirt = (75, 115, 175)
    c.rr(cx - 185, 385, cx + 185, 900, 120, shirt)
    c.rr(cx - 34, 295, cx + 34, 370, 20, SKIN_D)
    c.poly([(cx - 40, 380), (cx, 430), (cx - 70, 440)], WHITE)       # collar
    c.poly([(cx + 40, 380), (cx, 430), (cx + 70, 440)], WHITE)
    for k in range(4): c.ell(cx, 470 + k * 60, 6, 6, (230, 235, 245))
    c.ell(cx - r * .96, hy + 10, 18, 26, SKIN_D); c.ell(cx + r * .96, hy + 10, 18, 26, SKIN_D)
    c.ell(cx, hy, r * .95, r, SKIN_D)
    c.chord(cx, hy - 6, r * .98, r * .97, 188, 352, HAIR)
    c.ell(cx - 40, hy - r * .78, 60, 26, HAIR)
    brows(c, cx, hy - 24, 38, mood, HAIR, w=8)
    eyes(c, cx, hy + 10, 38, blink, -4, r=10)
    # glasses
    for ex in (cx - 38, cx + 38):
        c.rr(ex - 30, hy - 12, ex + 30, hy + 32, 14, None, (40, 40, 45), 5)
    c.line([(cx - 8, hy + 4), (cx + 8, hy + 4)], (40, 40, 45), 5)
    c.rr(cx - 28, hy + 40, cx + 28, hy + 52, 6, HAIR)                 # moustache
    mouth(c, cx, hy + 68, lvl, mood)
    im = c.out(1.2); _cache[key] = im
    return im

def kid_sprite(phase):
    key = ("K", phase)
    if key in _cache: return _cache[key]
    c = Canvas(420, 420)
    cx = 210
    shirt = (110, 186, 222)
    c.ell(cx - 70, 375, 70, 32, (60, 80, 120)); c.ell(cx + 70, 375, 70, 32, (60, 80, 120))   # legs
    c.rr(cx - 85, 230, cx + 85, 380, 55, shirt)
    illus.kid_head(c, cx, 150, 90, mouth="smile", eyes="open")
    # blocks
    cols = [(236, 98, 80), (255, 210, 63), (64, 196, 180)]
    c.rr(cx + 100, 320, cx + 160, 380, 8, cols[0]); c.rr(cx + 108, 262, cx + 158, 318, 8, cols[1])
    lift = [0, 10, 18, 10][phase]
    c.line([(cx + 70, 280), (cx + 120, 250 - lift)], shirt, 34)
    c.rr(cx + 100, 200 - lift, cx + 152, 252 - lift, 8, cols[2])
    c.ell(cx + 122, 252 - lift, 20, 20, illus.SKIN_KID)
    c.line([(cx - 70, 290), (cx - 110, 345)], shirt, 34); c.ell(cx - 112, 352, 20, 20, illus.SKIN_KID)
    im = c.out(); _cache[key] = im
    return im

# ---------------------------------------------------------------- room
def build_room():
    yy = np.arange(H)[:, None, None].astype(np.float32)
    wall = np.array([250, 236, 214]) * (1 - yy / 1400) + np.array([236, 214, 186]) * (yy / 1400)
    img = Image.fromarray(np.clip(np.broadcast_to(wall, (H, 1, 3)).repeat(W, 1), 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # floor
    d.rectangle([0, 1520, W, H], fill=(196, 150, 108))
    for y in range(1560, H, 70):
        d.line([(0, y), (W, y)], fill=(176, 132, 92), width=3)
    for i, y in enumerate(range(1520, H, 70)):
        off = (i % 2) * 180
        for x in range(off, W, 360):
            d.line([(x, y), (x, y + 70)], fill=(176, 132, 92), width=3)
    d.rectangle([0, 1506, W, 1522], fill=(250, 245, 235))
    d.ellipse([140, 1690, 940, 1930], fill=(242, 200, 120))           # rug
    d.ellipse([190, 1720, 890, 1900], outline=(230, 175, 90), width=6)
    # window with evening sky
    wx0, wy0, wx1, wy1 = 70, 590, 400, 930
    sky = Image.new("RGBA", (wx1 - wx0, wy1 - wy0))
    sa = np.zeros((wy1 - wy0, wx1 - wx0, 4), np.uint8)
    tt = np.linspace(0, 1, wy1 - wy0)[:, None]
    sa[..., :3] = (np.array([255, 170, 120]) * tt + np.array([120, 140, 210]) * (1 - tt))[:, None, :].astype(np.uint8)[:, 0][:, None, :]
    sa[..., 3] = 255
    sky = Image.fromarray(sa)
    img.alpha_composite(sky, (wx0, wy0))
    d.ellipse([260, 780, 330, 850], fill=(255, 235, 170))
    d.rectangle([wx0, wy0, wx1, wy1], outline=WHITE, width=16)
    d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=WHITE, width=12)
    d.line([(wx0, (wy0 + wy1) // 2), (wx1, (wy0 + wy1) // 2)], fill=WHITE, width=12)
    d.polygon([(wx0 - 30, wy0 - 20), (wx0 + 70, wy0 - 20), (wx0 + 40, wy1 + 30), (wx0 - 30, wy1 + 30)], fill=(236, 120, 100))
    d.polygon([(wx1 + 30, wy0 - 20), (wx1 - 70, wy0 - 20), (wx1 - 40, wy1 + 30), (wx1 + 30, wy1 + 30)], fill=(236, 120, 100))
    d.rounded_rectangle([wx0 - 50, wy0 - 34, wx1 + 50, wy0 - 18], 8, fill=(150, 110, 80))
    # frame on wall
    d.rounded_rectangle([520, 640, 680, 780], 10, fill=(150, 110, 80))
    d.rectangle([536, 656, 664, 764], fill=(200, 230, 225))
    d.polygon([(536, 764), (590, 700), (630, 740), (664, 712), (664, 764)], fill=(110, 170, 120))
    # plant
    d.rounded_rectangle([960, 1390, 1050, 1520], 14, fill=(200, 110, 80))
    for a in range(-60, 61, 24):
        ex = 1005 + 110 * math.sin(math.radians(a)); ey = 1390 - 140 * math.cos(math.radians(a))
        d.ellipse([ex - 26, ey - 46, ex + 26, ey + 46], fill=(80, 150, 95))
    return img

def build_sofa():
    back = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(back)
    d.rounded_rectangle([50, 1150, 1030, 1460], 70, fill=(64, 140, 138))
    d.rounded_rectangle([540 - 8, 1180, 540 + 8, 1440], 8, fill=(54, 120, 118))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(front)
    d.rounded_rectangle([80, 1420, 1000, 1580], 40, fill=(78, 160, 156))
    d.rounded_rectangle([20, 1300, 160, 1600], 50, fill=(70, 150, 146))
    d.rounded_rectangle([920, 1300, 1060, 1600], 50, fill=(70, 150, 146))
    for x in (110, 950):
        d.rectangle([x, 1590, x + 24, 1630], fill=(110, 80, 55))
    return back, front

def calendar(month):
    key = ("cal", month)
    if key in _cache: return _cache[key]
    im = Image.new("RGBA", (190, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 10, 189, 219], 16, fill=WHITE)
    d.rounded_rectangle([0, 10, 189, 80], 16, fill=CORAL)
    d.rectangle([0, 60, 189, 80], fill=CORAL)
    d.text((95, 46), ["JAN", "FEB", "MAR", "APR", "MAY", "JUN"][month], font=F("pop_xb", 40), fill=WHITE, anchor="mm")
    for r in range(4):
        for k in range(5):
            x, y = 22 + k * 34, 100 + r * 28
            d.rounded_rectangle([x, y, x + 22, y + 18], 4, fill=(230, 222, 210))
    d.ellipse([60, 0, 76, 22], fill=(120, 120, 125)); d.ellipse([114, 0, 130, 22], fill=(120, 120, 125))
    _cache[key] = im
    return im

# ---------------------------------------------------------------- text sprites
def shadowed(layer, blur=16, op=110, off=(0, 10), p=40):
    big = Image.new("RGBA", (layer.width + 2 * p, layer.height + 2 * p), (0, 0, 0, 0))
    big.alpha_composite(layer, (p, p))
    a = big.split()[3].point(lambda v: v * op // 255)
    sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", big.size, (50, 35, 20, 255)), off, a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); sh.alpha_composite(big)
    return sh

def wrap_marked(text, font, maxw):
    toks, hl = [], False
    for part in text.split("*"):
        for w in part.split(): toks.append((w, hl))
        hl = not hl
    lines, cur = [], []
    for tk in toks:
        trial = " ".join(w for w, _ in cur + [tk])
        if cur and font.getlength(trial) > maxw: lines.append(cur); cur = [tk]
        else: cur.append(tk)
    if cur: lines.append(cur)
    return lines

def bubble(speaker, text):
    f = F("baloo", 60); sp = f.getlength(" ")
    lines = wrap_marked(text, f, 780)
    lh = 74
    tw = max(sum(f.getlength(w) for w, _ in l) + sp * (len(l) - 1) for l in lines)
    w = int(tw) + 90; h = lh * len(lines) + 110
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 44, fill=WHITE)
    name, col = ("MUMMY", CORAL) if speaker == "M" else ("PAPA", (75, 115, 175))
    nf = F("pop_xb", 28)
    d.rounded_rectangle([40, 22, 40 + nf.getlength(name) + 36, 62], 20, fill=col)
    d.text((58, 42), name, font=nf, fill=WHITE, anchor="lm")
    y = 74
    for l in lines:
        x = (w - (sum(f.getlength(wd) for wd, _ in l) + sp * (len(l) - 1))) / 2
        for wd, hl in l:
            if hl:
                d.rounded_rectangle([x - 8, y + 18, x + f.getlength(wd) + 8, y + 66], 10, fill=YELLOW)
            d.text((x, y), wd, font=f, fill=INK)
            x += f.getlength(wd) + sp
        y += lh
    return im

def with_tail(b, tail_x):
    """add a tail under the bubble pointing at tail_x (bubble-local x)"""
    out = Image.new("RGBA", (b.width, b.height + 60), (0, 0, 0, 0))
    out.alpha_composite(b)
    d = ImageDraw.Draw(out)
    tx = clamp(tail_x, 70, b.width - 70)
    d.polygon([(tx - 34, b.height - 4), (tx + 34, b.height - 4), (tail_x + (12 if tail_x > tx else -12 if tail_x < tx else 0), b.height + 56)], fill=WHITE)
    return shadowed(out)

def hook_sprite():
    im = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pf = F("pop_xb", 30); pt = "PARENTS KE SAWAAL"
    pw = pf.getlength(pt) + 56
    d.rounded_rectangle([(W - pw) / 2, 0, (W + pw) / 2, 60], 30, fill=INK)
    d.text((W / 2, 31), pt, font=pf, fill=YELLOW, anchor="mm")
    l1, l2 = "Mahino se therapy… par result nahi?", "Kya therapist change karein?"
    sz = 66
    while max(F("baloo", sz).getlength(l1), F("baloo", sz).getlength(l2)) > 900: sz -= 2
    f1 = f2 = F("baloo", sz)
    bw = max(f1.getlength(l1), f2.getlength(l2)) + 80
    d.rounded_rectangle([(W - bw) / 2, 80, (W + bw) / 2, 290], 36, fill=YELLOW)
    d.text((W / 2, 140), l1, font=f1, fill=INK, anchor="mm")
    d.text((W / 2, 225), l2, font=f2, fill=INK, anchor="mm")
    return shadowed(im, op=120)

def end_card():
    cw, ch = 900, 560
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], 50, fill=WHITE)
    d.text((cw / 2, 90), "Kya aapke ghar mein bhi", font=F("baloo", 60), fill=INK, anchor="mm")
    d.text((cw / 2, 160), "yahi baat ho rahi hai?", font=F("baloo", 60), fill=INK, anchor="mm")
    d.rounded_rectangle([90, 220, cw - 90, 330], 30, fill=YELLOW)
    d.text((cw / 2, 275), "Comment mein batao", font=F("pop_xb", 46), fill=INK, anchor="mm")
    d.text((cw / 2, 400), "Follow karo:", font=F("pop_sb", 38), fill=(110, 98, 88), anchor="mm")
    d.text((cw / 2, 470), "Parents ke Sawaal with Drishti", font=F("kalam", 52), fill=TEAL, anchor="mm")
    return shadowed(im, op=150)

# ---------------------------------------------------------------- render
ROOM = build_room()
SOFA_B, SOFA_F = build_sofa()
HOOK = hook_sprite()
END = end_card()
MOM_POS, DAD_POS, KID_POS = (10, 860), (400, 838), (330, 1530)
MOM_HEAD_X, DAD_HEAD_X = MOM_POS[0] + 336, DAD_POS[0] + 336
BUBBLES = []
for (sp, txt, *_), (t0, t1) in zip(LINES, TIMES):
    b = bubble(sp, txt)
    hx = MOM_HEAD_X if sp == "M" else DAD_HEAD_X
    bx = int(clamp(hx - b.width / 2, 40, W - 40 - b.width))
    full = with_tail(b, hx - bx)
    BUBBLES.append((full, bx - 40, 1000 - full.height + 40))

def active(t):
    for i, (t0, t1) in enumerate(TIMES):
        if t0 <= t < t1 + 0.25: return i
    return None

def mouth_level(t, t0, n_words, seed):
    talk = min(n_words * 0.30, 99)
    if not (t0 + 0.1 <= t < t0 + 0.1 + talk): return 0
    k = int((t - t0) * 11)
    return [1, 2, 1, 0, 2, 1, 2, 0][(k + seed) % 8]

def frame(i):
    t = i / FPS
    img = ROOM.copy()
    img.alpha_composite(calendar(min(5, int(max(0, t - 0.3) / 0.5))), (780, 610))
    img.alpha_composite(SOFA_B)
    ai = active(t)
    m_mood, d_mood, m_lvl, d_lvl, sweat = "neutral", "neutral", 0, 0, False
    m_dx = d_dx = 0
    if ai is not None:
        sp, txt, smood, lmood = LINES[ai]
        t0, _ = TIMES[ai]
        lvl = mouth_level(t, t0, len(txt.split()), ai)
        if sp == "M":
            m_mood, d_mood, m_lvl = smood, lmood, lvl; m_dx = 8
            sweat = ai == 3
        else:
            d_mood, m_mood, d_lvl = smood, lmood, lvl; d_dx = -8
    elif t >= END_T:
        m_mood = d_mood = "smile"
    elif t < START:
        m_mood, d_mood = "worry", "neutral"
    m_blink = (t % 3.3) < 0.12
    d_blink = ((t + 1.4) % 3.9) < 0.12
    bob_m = 4 * math.sin(t * 2.2) + (3 * math.sin(t * 9) if m_lvl else 0)
    bob_d = 4 * math.sin(t * 2.0 + 1) + (3 * math.sin(t * 9) if d_lvl else 0)
    img.alpha_composite(mom_sprite(m_lvl, m_blink, m_mood, sweat), (MOM_POS[0] + m_dx, int(MOM_POS[1] + bob_m)))
    img.alpha_composite(dad_sprite(d_lvl, d_blink, d_mood), (DAD_POS[0] + d_dx, int(DAD_POS[1] + bob_d)))
    img.alpha_composite(SOFA_F)
    img.alpha_composite(kid_sprite(int(t * 3) % 4), KID_POS)
    img.alpha_composite(HOOK, (0, 230))
    if ai is not None:
        spr, bx, by = BUBBLES[ai]
        t0, t1 = TIMES[ai]
        a = clamp((t - t0) / 0.28)
        out_a = 1 - clamp((t - t1) / 0.25)
        s = 0.55 + 0.45 * ease_out_back(a)
        if s != 1 or out_a < 1:
            sw, sh = max(1, int(spr.width * s)), max(1, int(spr.height * s))
            sc = spr.resize((sw, sh), Image.BILINEAR)
            if out_a < 1:
                sc.putalpha(sc.split()[3].point(lambda v: int(v * out_a)))
            # scale from the tail point
            ax, ay = bx + spr.width / 2, by + spr.height
            img.alpha_composite(sc, (int(ax - sw / 2), int(ay - sh)))
        else:
            img.alpha_composite(spr, (bx, by))
    if t >= END_T:
        k = clamp((t - END_T) / 0.4)
        dim = Image.new("RGBA", (W, H), (20, 14, 10, int(150 * k)))
        img.alpha_composite(dim)
        img.alpha_composite(HOOK, (0, 230))
        s = 0.6 + 0.4 * ease_out_back(k)
        e = END.resize((int(END.width * s), int(END.height * s)), Image.BILINEAR)
        img.alpha_composite(e, ((W - e.width) // 2, 760 + (END.height - e.height) // 2))
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
SR = 48000
rng = np.random.default_rng(5)
def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
def piano(f, dur, vel):
    n = int((dur + 1.5) * SR); tt = np.arange(n) / SR
    o = np.zeros(n)
    for k in range(1, 7):
        o += (1 / k ** 1.5) * np.sin(2 * np.pi * k * f * tt) * np.exp(-tt * (1.2 + 0.8 * k))
    return o * vel * np.minimum(1, tt / 0.006)

def music(total):
    out = np.zeros(int((total + 2) * SR))
    bpm = 78; b = 60 / bpm
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]     # Am F C G
    mel = [[76, 72, 69, 72], [77, 72, 69, 72], [76, 72, 67, 72], [74, 71, 67, 71]]
    bar = 0; tt = 0.0
    while tt < total:
        ch = prog[bar % 4]
        s = int(tt * SR)
        x = piano(midi(ch[0] - 12), 4 * b, 0.22); out[s:s + len(x)] += x[:len(out) - s]
        for k in range(8):                     # gentle arpeggio
            nn = ch[k % 3] + (12 if k >= 4 else 0)
            s2 = int((tt + k * b / 2) * SR)
            x = piano(midi(nn), b / 2, 0.07); out[s2:s2 + len(x)] += x[:len(out) - s2]
        if bar >= 2:
            for k, nn in enumerate(mel[bar % 4]):
                s2 = int((tt + k * b) * SR)
                x = piano(midi(nn), b, 0.09); out[s2:s2 + len(x)] += x[:len(out) - s2]
        tt += 4 * b; bar += 1
    fade = np.ones(len(out)); fe = int(total * SR); fs = int((total - 2.5) * SR)
    fade[fs:fe] = np.linspace(1, 0, fe - fs); fade[fe:] = 0
    return out * fade

def blip(f, vel):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    return vel * np.sin(2 * np.pi * f * tt * (1 + 0.15 * tt / 0.06)) * np.exp(-tt * 55) * np.minimum(1, tt / 0.003)

def pop(vel=0.35):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    f = 500 + 900 * np.exp(-tt * 40)
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 30)

def ding(vel=0.3):
    n = int(1.5 * SR); tt = np.arange(n) / SR
    return vel * (np.sin(2 * np.pi * 1318 * tt) + 0.4 * np.sin(2 * np.pi * 1976 * tt)) * np.exp(-tt * 3)

def build_audio(path):
    mix = music(TOTAL) * 0.55
    def add(sig, t0):
        s = int(t0 * SR); e = min(len(mix), s + len(sig)); mix[s:e] += sig[:e - s]
    for (sp, txt, *_), (t0, t1) in zip(LINES, TIMES):
        add(pop(), t0)
        base = 520 if sp == "M" else 300
        talk = len(txt.split()) * 0.30
        k = 0.0
        while k < talk:
            add(blip(base * rng.uniform(0.9, 1.15), 0.06), t0 + 0.1 + k)
            k += rng.uniform(0.09, 0.14)
    add(ding(), END_T)
    mix = mix[:int(TOTAL * SR)]
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
    st = np.stack([mix, mix], 1)
    import wave
    with wave.open(path, "wb") as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR)
        w_.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    wav = OUT + ".wav"
    build_audio(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav,
                          "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    only = os.environ.get("ONLY")
    if only:
        for tt in only.split(","):
            frame(int(float(tt) * FPS)).save(f"{OUT}_{tt}.png")
        p.stdin.close(); p.kill(); sys.exit()
    for i in range(NFR):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
    os.remove(wav)
    print("done", OUT)
