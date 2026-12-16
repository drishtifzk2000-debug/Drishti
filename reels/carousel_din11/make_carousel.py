"""Carousel: 100 Din Parent Talk Challenge — Din 11: Playtime ("gaana gao, bachcha bolega"). 7 slides, 1080x1350.
Usage: python3 make_carousel.py <out_dir>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carousel_kit"))
from kit import *
import kit
kit.DIN = "11"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))

def s1():
    return icon_cover("11", "PLAYTIME", [["Gaana", "Gao,"], ["Bachcha", "Bolega!"]], [PINK, YEL, TEAL, PURPLE],
                      [("glowing_star", 70, 560, 280), ("microphone", 740, 560, 260), ("musical_notes", 420, 520, 240),
                       ("child", 380, 800, 320)], 111, sub="Swipe: ek gaane ka trick")

def s2():
    img = base(121, [(990, 220), (80, 260), (1000, 1100), (70, 1080)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Ek", "chhota", "sa"], ["gaana", "gao"]], 128, cols=[WHITE, WHITE, WHITE, PINK, YEL], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    b = bubble("Twinkle twinkle little…", F("baloo", 64), WHITE, INK, tail="left", padx=50)
    put(img, b, (W - b.width) / 2, 470)
    stop = bubbly([["…aur", "RUKO!"]], 130, cols=[WHITE, CORAL], maxw=900)
    img.alpha_composite(stop, ((W - stop.width) // 2, 660))
    put(img, icon("raised_hand", 190), 120, 860, op=110)
    put(img, icon("hourglass_not_done", 170), 790, 880, op=110)
    c = card(820, 120, (255, 236, 200))
    ImageDraw.Draw(c).text((410, 60), "Gaana beech mein rok do", font=F("pop_xb", 38), fill=INK, anchor="mm")
    put(img, c, (W - 820) / 2, 1070)
    chrome(img, 1); return img

def s3():
    img = base(131, [(990, 220), (80, 250), (1000, 1110), (70, 980)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Last", "word"], ["bachche", "ka!"]], 130, cols=[ORANGE, TEAL, PINK, YEL], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    you = bubble("Aap: “Twinkle twinkle little…”", F("pop_xb", 40), WHITE, INK, tail="left", padx=40)
    put(img, you, 60, 440)
    k1 = bubble("“STAR!”", F("baloo", 66), YEL, INK, tail="right", padx=50)
    k2 = bubble("ya sirf “ta!”", F("baloo", 56), (205, 238, 226), INK, tail="right", padx=44)
    put(img, k1, W - k1.width - 70, 600); put(img, k2, W - k2.width - 70, 760)
    put(img, icon("baby", 200), 90, 640, op=110)
    ok = bubbly([["Dono", "chalega!"]], 104, cols=[TEAL, PINK], maxw=900)
    img.alpha_composite(ok, ((W - ok.width) // 2, 900))
    c = card(900, 120, (255, 236, 200)); cd = ImageDraw.Draw(c)
    cd.text((450, 60), "Khush ho jao aur gaana aage badhao", font=F("pop_xb", 38), fill=INK, anchor="mm")
    put(img, c, (W - 900) / 2, 1080)
    chrome(img, 2); return img

def s4():
    img = base(141, [(990, 230), (90, 240), (1000, 1110), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Gaana", "kyun?"]], 140, cols=[PURPLE, YEL], maxw=900)
    img.alpha_composite(hl, ((W - hl.width) // 2, 110))
    # lyric card with the repeated words highlighted
    c = card(900, 330, WHITE); cd = ImageDraw.Draw(c); f = F("baloo", 62)
    for i, line in enumerate([[("Twinkle", 1), (" twinkle", 1), (" little star,", 0)],
                              [("how I wonder", 0), (" what you are", 0)],
                              [("Twinkle", 1), (" twinkle", 1), (" little star…", 0)]]):
        x = 50; y = 70 + i * 96
        for t, h in line:
            if h:
                wd = f.getlength(t); cd.rounded_rectangle([x + (f.getlength(" ") if t.startswith(" ") else 0) - 6, y - 36, x + wd + 6, y + 34], 14, fill=YEL)
            cd.text((x, y), t, font=f, fill=INK, anchor="lm"); x += f.getlength(t)
    put(img, c, (W - 900) / 2, 330)
    put(img, icon("repeat_button", 150), 860, 270, op=110)
    fb = F("pop_xb", 44); y = 740
    for ln in ["Gaane mein words", "baar baar aate hain,"]:
        text(d, (W / 2, y), ln, fb, INK, anchor="ma"); y += 60
    y += 16
    for ln in ["isliye bachche ko yaad", "rakhna aasan lagta hai."]:
        text(d, (W / 2, y), ln, fb, PINK, anchor="ma"); y += 60
    put(img, icon("light_bulb", 140), 70, 960, op=110)
    chrome(img, 3); return img

def s5():
    img = base(151, [(990, 230), (90, 250), (1000, 1110), (80, 1110)]); d = ImageDraw.Draw(img)
    hl = bubbly([["Aur", "gaane", "bhi"], ["chalenge"]], 120, cols=[WHITE, TEAL, WHITE, ORANGE], maxw=920)
    img.alpha_composite(hl, ((W - hl.width) // 2, 100))
    rows = [("Machli jal ki rani…", "hai!", PINK), ("Chanda mama door…", "ke!", YEL), ("Johny Johny yes…", "papa!", TEAL)]
    y = 400
    for i, (a, bword, col) in enumerate(rows):
        c = card(900, 170, WHITE); cd = ImageDraw.Draw(c)
        cd.text((40, 85), a, font=F("baloo", 54), fill=INK, anchor="lm")
        p = pill(bword, F("baloo", 50), col, INK if col != PINK else WHITE, padx=30, h=84)
        c.alpha_composite(p, (900 - p.width - 40, 43))
        put(img, c, (W - 900) / 2, y); y += 200
    c = pill("Ruko, aur bachche ko bolne do", F("pop_xb", 36), INK, YEL, padx=40, h=84)
    put(img, c, (W - c.width) / 2, 1040)
    chrome(img, 4); return img

def s6():
    return task_slide("11", 5, [["Aaj", "ka", "task"]], [PINK, YEL, TEAL], "musical_notes",
                      [["Ek", "gaana,"], ["3", "baar!"]], [ORANGE, ORANGE, PURPLE, PURPLE],
                      ["1st time: poora gaao", "2nd time: last word pe ruko", "3rd time: phir ruko, wait karo", "Bachcha bole toh khush ho jao!"], 161)

def s7():
    return next_slide("12", "Lunchtime ka trick", "pot_of_food", 6, 171)

paths = [save(s(), OUT, i + 1, n) for i, (s, n) in enumerate([(s1, "cover"), (s2, "gaana_gao"), (s3, "last_word"),
         (s4, "kyun"), (s5, "aur_gaane"), (s6, "aaj_ka_task"), (s7, "kal_din12")])]
contact_sheet(paths, OUT); print("\n".join(paths))
