"""Carousel: 100 Din Parent Talk Challenge — Din 14: Playtime ("chhupa ke dekho"). 7 slides, 1080x1350."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carousel_kit"))
from kit import *
import kit
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
kit.DIN = "14"

def ball_under_cloth(size=420):
    """a soft polka-dot cloth draped over a ball, with the ball peeking out on the right"""
    k = 3; S = size * k
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ball = icon("soccer_ball", int(S * .40)); im.alpha_composite(ball, (int(S * .58), int(S * .52)))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(61):
        t = i / 60; x = S * (.04 + .78 * t)
        y = S * (.86 - .40 * math.sin(math.pi * t) ** .55)
        pts.append((x, y))
    pts += [(S * (.82 - .04 * j / 8), S * (.88 + .025 * math.sin(j * 1.6))) for j in range(0, 9)][:1] + [(S * (.82 - .80 * j / 16), S * (.89 + .02 * math.sin(j * 1.9))) for j in range(17)]
    d.polygon(pts, fill=(64, 190, 196), outline=INK, width=6 * k)
    for (x, y) in [(.2, .66), (.33, .56), (.5, .6), (.3, .78), (.55, .78), (.68, .7), (.13, .8), (.42, .7), (.62, .56)]:
        r = S * .028; d.ellipse([S * x - r, S * y - r, S * x + r, S * y + r], fill=(255, 255, 255))
    for x0 in (.3, .5):
        d.arc([S * (x0 - .08), S * .5, S * (x0 + .08), S * .95], 250, 290, fill=(30, 120, 125), width=4 * k)
    return im.resize((size, size), Image.LANCZOS)

def s1():
    return icon_cover("14", "PLAYTIME", [["Chhupa", "Ke"], ["Dekho!"]], [PINK, YEL, TEAL],
                      [("see-no-evil_monkey", 80, 580, 260), ("magnifying_glass_tilted_left", 760, 570, 230),
                       ("soccer_ball", 430, 540, 210), ("child", 380, 800, 320)], 414, sub="Swipe: chhupan-chhupai game")

def s2():
    img = base(421, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Ek", "toy"], ["chhupao!"]], 140, cols=[WHITE, PINK, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    two_tone(img, 440, ["Chhupan-chhupai jaisa game:"], ["toy kapde ke neeche rakho"], size=42)
    put(img, ball_under_cloth(600), (W - 600) / 2, 500, op=100, blur=18, off=(0, 16))
    chrome(img, 1); return img

def s3():
    img = base(431, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Poocho"]], 150, cols=[ORANGE], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    b = bubble("“Ball kahan hai?”", F("baloo", 80), YEL, INK, tail="left", padx=56)
    put(img, b, (W - b.width) / 2, 360)
    put(img, icon("thinking_face", 170), 820, 300, op=100)
    st = bubbly([["Phir", "RUKO…"]], 130, cols=[WHITE, CORAL], maxw=900)
    img.alpha_composite(st, ((W - st.width) // 2, 640))
    put(img, icon("hourglass_not_done", 170), 130, 860, op=110)
    put(img, ball_under_cloth(300), 660, 800, op=100)
    c = card(820, 110, (255, 236, 200)); ImageDraw.Draw(c).text((410, 55), "Bachche ko dhoondhne do", font=F("pop_xb", 38), fill=INK, anchor="mm")
    put(img, c, (W - 820) / 2, 1080)
    chrome(img, 2); return img

def s4():
    img = base(441, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Jab", "mil", "jaye…"]], 130, cols=[WHITE, TEAL, PINK], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    b = bubble("“Mil gaya! Ball!”", F("baloo", 86), PINK, WHITE, tail="left", padx=56)
    put(img, b, (W - b.width) / 2, 360)
    put(img, icon("soccer_ball", 300), 390, 620, op=110, blur=18, off=(0, 16))
    put(img, icon("party_popper", 200), 90, 660, op=110); put(img, icon("grinning_face_with_big_eyes", 190), 790, 690, op=110)
    c = pill("Khush ho jao, taali bajao!", F("pop_xb", 38), INK, YEL, padx=40, h=88)
    put(img, c, (W - c.width) / 2, 1040)
    chrome(img, 3); return img

def s5():
    img = base(451, [(990, 230), (90, 250), (1000, 1110), (80, 1110)])
    hl = bubbly([["Naye", "words!"]], 150, cols=[PURPLE, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    f = F("baloo", 84)
    for i, (t, col, ink) in enumerate((("kahan?", YEL, INK), ("mil gaya!", TEAL, WHITE))):
        p = pill(t, f, col, ink, padx=56, h=150); put(img, p, 120 + i * 330, 420 + i * 200, op=110)
    put(img, icon("speech_balloon", 160), 820, 400, op=100)
    two_tone(img, 900, ["Game mein naye words aate hain,"], ["aur bachcha maze mein bolta hai!"], size=42)
    chrome(img, 4); return img

def s6():
    return task_slide("14", 5, [["Aaj", "ka", "task"]], [PINK, YEL, TEAL], "alarm_clock",
                      [["5", "minute"], ["try", "karo!"]], [ORANGE, ORANGE, PURPLE, PURPLE],
                      ["Toy kapde ke neeche chhupao", "Poocho: “Ball kahan hai?”", "Ruko, bachche ko dhoondhne do", "Bolo: “Mil gaya! Ball!”"], 461)

def s7():
    return next_slide("15", "Ek galti jo parents karte hain", "warning", 6, 471)

paths = [save(s(), OUT, i + 1, n) for i, (s, n) in enumerate([(s1, "cover"), (s2, "chhupao"), (s3, "poocho"),
         (s4, "mil_gaya"), (s5, "naye_words"), (s6, "aaj_ka_task"), (s7, "kal_din15")])]
contact_sheet(paths, OUT); print("\n".join(paths))
