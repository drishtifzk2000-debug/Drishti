"""Carousel: 100 Din Parent Talk Challenge — Din 13: Dinnertime ("ek word ko lamba karo"). 7 slides, 1080x1350."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carousel_kit"))
from kit import *
import kit
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
kit.DIN = "13"

def s1():
    return icon_cover("13", "DINNERTIME", [["Ek", "Word"], ["Lamba", "Karo!"]], [PINK, YEL, TEAL, PURPLE],
                      [("flatbread", 80, 600, 250), ("plus", 430, 560, 200), ("fire", 760, 580, 230), ("child", 380, 800, 320)],
                      313, sub="Swipe: dinner ka 1-word trick")

def s2():
    img = base(321, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Ye", "trick"], ["bahut", "kaam", "ki", "hai!"]], 124, cols=[WHITE, PINK, YEL, TEAL, WHITE, ORANGE], maxw=940)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    two_tone(img, 440, ["Bachcha ek word bole,"], ["toh aap usme ek word jod do."], size=44)
    f = F("baloo", 70)
    a = pill("roti", f, (230, 230, 240), INK, padx=40, h=120); b = pill("garam", f, YEL, INK, padx=40, h=120)
    c = pill("garam roti", f, TEAL, WHITE, padx=44, h=130)
    put(img, a, 90, 640); put(img, b, 560, 640)
    put(img, icon("plus", 110), 375, 645, op=90)
    d = ImageDraw.Draw(img); d.line([(W / 2, 800), (W / 2, 860)], fill=INK, width=8); d.polygon([(W / 2, 885), (W / 2 - 22, 855), (W / 2 + 22, 855)], fill=INK)
    put(img, c, (W - c.width) / 2, 905)
    chrome(img, 1); return img

def s3():
    img = base(331, [(990, 220), (80, 250), (1000, 1120), (70, 1110)])
    hl = bubbly([["Aise", "bolo"]], 140, cols=[ORANGE, PINK], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    exchange(img, 350, "roti", "Haan, garam roti.", ic="flatbread")
    exchange(img, 690, "paani", "Thanda paani.", ic="droplet", you_col=(205, 238, 226))
    c = pill("Bachche ka word + aapka 1 word", F("pop_xb", 36), INK, YEL, padx=40, h=84)
    put(img, c, (W - c.width) / 2, 1050)
    chrome(img, 2); return img

def s4():
    img = base(341, [(990, 220), (80, 250), (1000, 1120), (70, 1110)])
    hl = bubbly([["Bas", "EK", "word"], ["zyada!"]], 140, cols=[WHITE, PINK, YEL, TEAL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    ok = card(940, 190, (220, 245, 232)); od = ImageDraw.Draw(ok)
    ok.alpha_composite(icon("check_mark_button", 110), (30, 40))
    od.text((170, 95), "“Garam roti.”", font=F("baloo", 72), fill=INK, anchor="lm")
    put(img, ok, (W - 940) / 2, 450)
    no = card(940, 230, (255, 228, 222)); nd = ImageDraw.Draw(no)
    no.alpha_composite(icon("cross_mark", 110), (30, 60))
    for i, ln in enumerate(["“Dekho beta, ye garam garam", "roti hai jo mummy ne banayi…”"]):
        nd.text((170, 70 + i * 66), ln, font=F("baloo", 46), fill=(130, 110, 100), anchor="lm")
    nd.line([(160, 115), (900, 140)], fill=CORAL, width=8)
    put(img, no, (W - 940) / 2, 690)
    c = pill("Zyada lamba nahi!", F("pop_xb", 40), CORAL, WHITE, padx=44, h=90)
    put(img, c, (W - c.width) / 2, 1000)
    chrome(img, 3); return img

def s5():
    img = base(351, [(990, 230), (90, 250), (1000, 1110), (80, 1110)])
    hl = bubbly([["Kyun", "kaam"], ["karta", "hai?"]], 136, cols=[PINK, YEL, TEAL, PURPLE], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    f = F("baloo", 60)
    steps = [("roti", (230, 230, 240), INK), ("garam roti", YEL, INK), ("roti do!", TEAL, WHITE)]
    for i, (t, col, ink) in enumerate(steps):
        p = pill(t, f, col, ink, padx=36, h=104)
        put(img, p, 70 + i * 290, 660 - i * 110)
    put(img, icon("seedling", 150), 860, 360, op=90)
    two_tone(img, 860, ["Isse bachcha dheere dheere"], ["2-word sentences ki", "taraf badhta hai."], size=44)
    chrome(img, 4); return img

def s6():
    return task_slide("13", 5, [["Aaj", "ka", "task"]], [PINK, YEL, TEAL], "fork_and_knife_with_plate",
                      [["Dinner", "pe"], ["3", "baar!"]], [ORANGE, ORANGE, PURPLE, PURPLE],
                      ["Try 1: bachche ka word + 1 word", "Try 2: phir se, naya word", "Try 3: ek aur baar", "Comment mein batao kaisa raha!"],
                      361, cta="COMMENT mein batao")

def s7():
    return next_slide("14", "Ek playtime idea", "soccer_ball", 6, 371)

paths = [save(s(), OUT, i + 1, n) for i, (s, n) in enumerate([(s1, "cover"), (s2, "trick"), (s3, "aise_bolo"),
         (s4, "bas_ek_word"), (s5, "kyun"), (s6, "aaj_ka_task"), (s7, "kal_din14")])]
contact_sheet(paths, OUT); print("\n".join(paths))
