"""Carousel: 100 Din Parent Talk Challenge — Din 12: Lunchtime ("khana banate waqt bolo"). 7 slides, 1080x1350.
Usage: python3 make_carousel.py <out_dir>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carousel_kit"))
from kit import *
import kit
kit.DIN = "12"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))

def s1():
    return icon_cover("12", "LUNCHTIME", [["Khana", "Banate"], ["Waqt", "Bolo!"]], [ORANGE, PINK, TEAL, YEL],
                      [("potato", 90, 600, 260), ("pot_of_food", 400, 540, 280), ("carrot", 760, 590, 240),
                       ("child", 380, 820, 300)], 212, sub="Swipe: kitchen = talking time")

def s2():
    img = base(221, [(990, 220), (80, 260), (1000, 1000), (70, 1100)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Bachche", "ko"], ["saath", "rakho"]], 136, cols=[PINK, WHITE, YEL, TEAL], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    text(d, (W / 2, 520), "Lunch banate waqt", F("pop_xb", 52), INK, anchor="mm")
    put(img, icon("woman", 340), 80, 600, op=110); put(img, icon("child", 300), 690, 640, op=110)
    put(img, icon("pot_of_food", 200), 440, 760, op=110)
    c = card(900, 120, (255, 232, 226)); cd = ImageDraw.Draw(c)
    c.alpha_composite(icon("warning", 80), (30, 20))
    cd.text((500, 60), "Chaaku aur garam cheezein door rakho", font=F("pop_xb", 34), fill=INK, anchor="mm")
    put(img, c, (W - 900) / 2, 1020)
    chrome(img, 1); return img

def s3():
    img = base(231, [(990, 210), (80, 250), (1000, 1110), (70, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Sabzi", "kaato,"], ["aur", "bolo"]], 132, cols=[TEAL, ORANGE, WHITE, PINK], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    rows = [("“Aloo.”", YEL, "1 word"), ("“Chhota aloo.”", (205, 238, 226), "2 words"), ("“Aloo kat raha hai.”", (255, 214, 226), "chhota sentence")]
    y = 440
    for i, (t, col, tag) in enumerate(rows):
        b = bubble(t, F("baloo", 64 - i * 2), col, INK, tail="left", padx=46)
        put(img, b, 70 + i * 40, y)
        tg = pill(tag, F("pop_xb", 26), INK, WHITE, padx=18, h=46)
        img.alpha_composite(tg, (int(70 + i * 40 + b.width - tg.width + 10), int(y - 22)))
        y += 200
    put(img, icon("potato", 230), 800, 500, op=110)
    put(img, icon("kitchen_knife", 160), 840, 760, op=110)
    chrome(img, 2); return img

def s4():
    img = base(241, [(990, 230), (90, 240), (1000, 1110), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Dikhao", "aur"], ["chhuane", "do"]], 136, cols=[PURPLE, WHITE, ORANGE, YEL], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    items = [("eyes", "Dekho", PINK), ("ear", "Suno", TEAL), ("open_hands", "Chhuo", YEL)]
    for i, (ic, lab, col) in enumerate(items):
        c = card(290, 360, WHITE); c.alpha_composite(icon(ic, 200), (45, 30))
        lb = bubbly([[lab]], 70, cols=[col], maxw=260); c.alpha_composite(lb, ((290 - lb.width) // 2, 236))
        put(img, c, 60 + i * 330, 470)
    c = card(900, 200, (255, 236, 200)); cd = ImageDraw.Draw(c)
    cd.text((450, 66), "Aloo haath mein do:", font=F("pop_xb", 40), fill=INK, anchor="mm")
    cd.text((450, 136), "gol hai, thanda hai, bhaari hai", font=F("pop_sb", 36), fill=PINK, anchor="mm")
    put(img, c, (W - 900) / 2, 900)
    chrome(img, 3); return img

def s5():
    img = base(251, [(990, 230), (90, 250), (1000, 1110), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Kyun", "kaam"], ["karta", "hai?"]], 136, cols=[PINK, YEL, TEAL, PURPLE], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    put(img, icon("potato", 230), 90, 480, op=110)
    put(img, icon("link", 170), 455, 510, op=110)
    w_ = bubbly([["“Aloo”"]], 110, cols=[YEL], maxw=360); img.alpha_composite(w_, (690, 520))
    fb = F("pop_xb", 44); y = 790
    for ln in ["Jab bachcha dekhta hai", "aur sunta hai,"]:
        text(d, (W / 2, y), ln, fb, INK, anchor="ma"); y += 60
    y += 16
    for ln in ["wo words ko cheezon se", "jodna seekhta hai."]:
        text(d, (W / 2, y), ln, fb, PINK, anchor="ma"); y += 60
    chrome(img, 4); return img

def s6():
    img = base(261, [(990, 220), (90, 240), (1000, 1120), (80, 1010)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Aaj", "ka", "task"]], 140, cols=[PINK, YEL, TEAL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    t = bubbly([["Ek", "cheez", "ke", "saath"], ["try", "karo!"]], 92, cols=[ORANGE, ORANGE, ORANGE, ORANGE, PURPLE, PURPLE], maxw=900)
    img.alpha_composite(t, ((W - t.width) // 2, 320))
    text(d, (W / 2, 610), "Aaj kaunsi? Ek chuno:", F("pop_xb", 40), INK, anchor="mm")
    for i, (ic, nm) in enumerate([("potato", "Aloo"), ("tomato", "Tamatar"), ("onion", "Pyaaz"), ("carrot", "Gajar")]):
        c = card(210, 270, WHITE); c.alpha_composite(icon(ic, 150), (30, 20))
        ImageDraw.Draw(c).text((105, 220), nm, font=F("baloo", 46), fill=INK, anchor="mm")
        put(img, c, 60 + i * 245, 680, op=80)
    c = pill("SAVE karo, taaki yaad rahe", F("pop_xb", 34), TEAL, WHITE, padx=36, h=78)
    put(img, c, (W - c.width) / 2, 1060)
    chrome(img, 5); return img

def s7():
    return next_slide("13", "Dinner ki baat", "crescent_moon", 6, 271, follow="FOLLOW karo taaki miss na ho!")

paths = [save(s(), OUT, i + 1, n) for i, (s, n) in enumerate([(s1, "cover"), (s2, "saath_rakho"), (s3, "sabzi_bolo"),
         (s4, "dikhao_chhuao"), (s5, "kyun"), (s6, "aaj_ka_task"), (s7, "kal_din13")])]
contact_sheet(paths, OUT); print("\n".join(paths))
