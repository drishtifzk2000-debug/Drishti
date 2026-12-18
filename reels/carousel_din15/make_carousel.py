"""Carousel: 100 Din Parent Talk Challenge — Din 15: Common mistake ("ye galti mat karo"). 7 slides, 1080x1350."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carousel_kit"))
from kit import *
import kit
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
kit.DIN = "15"

def s1():
    return icon_cover("15", "COMMON MISTAKE", [["Ye", "Galti"], ["Mat", "Karo!"]], [WHITE, CORAL, YEL, PINK],
                      [("cross_mark", 90, 590, 230), ("megaphone", 420, 540, 230), ("anxious_face_with_sweat", 760, 580, 230),
                       ("child", 380, 800, 320)], 515, sub="Swipe: kya karna hai uski jagah")

def s2():
    img = base(521, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Ye", "galti"], ["hai!"]], 150, cols=[WHITE, CORAL, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    k = bubble("Bachcha: “gaddi”", F("baloo", 60), (230, 230, 240), INK, tail="left", padx=44)
    put(img, k, 80, 470)
    p = bubble("“Galat hai, aise nahi bolte.”", F("baloo", 60), (255, 214, 214), INK, tail="right", padx=44)
    put(img, p, W - p.width - 60, 680)
    put(img, icon("cross_mark", 220), 430, 880, op=110)
    chrome(img, 1); return img

def s3():
    img = base(531, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Kyun", "galat?"]], 150, cols=[PURPLE, CORAL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    put(img, icon("anxious_face_with_sweat", 330), (W - 330) / 2, 360, op=110, blur=18, off=(0, 16))
    two_tone(img, 760, ["Isse bachcha"], ["bolne se darne lagta hai."], size=52)
    chrome(img, 2); return img

def s4():
    img = base(541, [(990, 220), (80, 250), (1000, 1110), (70, 1100)])
    hl = bubbly([["Uski", "jagah:"], ["sahi", "word", "dohrao"]], 124, cols=[WHITE, WHITE, TEAL, YEL, PINK], maxw=940)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    exchange(img, 500, "gaddi", "Haan, gaadi! Badi gaadi.", ic="automobile", mark="check_mark_button")
    two_tone(img, 830, ["Bachche ko galat mat bolo,"], ["bas sahi version", "pyaar se bol do."], size=44)
    chrome(img, 3); return img

def s5():
    img = base(551, [(990, 230), (90, 250), (1000, 1110), (80, 1110)])
    hl = bubbly([["Daant", "nahi,"], ["bas", "example!"]], 132, cols=[CORAL, WHITE, WHITE, TEAL], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    L = card(440, 420, (255, 228, 222)); R = card(440, 420, (220, 245, 232))
    L.alpha_composite(icon("cross_mark", 120), (160, 30)); R.alpha_composite(icon("check_mark_button", 120), (160, 30))
    for c_, lines in ((L, ["“Galat hai!”", "“Aise nahi", "bolte!”"]), (R, ["“Haan, gaadi!", "Badi gaadi.”", ""])):
        cd = ImageDraw.Draw(c_)
        for i, ln in enumerate(lines): cd.text((220, 210 + i * 64), ln, font=F("baloo", 52), fill=INK, anchor="mm")
    put(img, L, 70, 450); put(img, R, 570, 450)
    c = pill("Bachcha khud seekh jayega", F("pop_xb", 40), INK, YEL, padx=44, h=94)
    put(img, c, (W - c.width) / 2, 990)
    put(img, icon("red_heart", 110), 880, 940, op=100)
    chrome(img, 4); return img

def s6():
    return task_slide("15", 5, [["Aaj", "se", "try", "karo"]], [PINK, YEL, TEAL, PURPLE], "smiling_face_with_hearts",
                      [["Galat", "nahi,"], ["sahi", "dohrao!"]], [CORAL, CORAL, TEAL, TEAL],
                      ["Galat bole toh “galat” mat bolo", "Sahi word pyaar se dohrao", "Saath mein 1 word jod do", "Koshish pe khush ho jao!"], 561)

def s7():
    return next_slide("16", "Ek naya tip, roz", "spiral_calendar", 6, 571, follow="FOLLOW karo, ek bhi din miss na ho!")

paths = [save(s(), OUT, i + 1, n) for i, (s, n) in enumerate([(s1, "cover"), (s2, "galti"), (s3, "kyun_galat"),
         (s4, "sahi_dohrao"), (s5, "daant_nahi"), (s6, "aaj_se"), (s7, "kal_din16")])]
contact_sheet(paths, OUT); print("\n".join(paths))
