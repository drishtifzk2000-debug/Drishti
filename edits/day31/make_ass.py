import re, sys

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

YEL = r"{\c&H0000E5FF&}"
WHT = r"{\c&H00FFFFFF&}"
KEYS = ["picture book", "bolna", "bolne", "click", "aaloo", "page", "mat", "mauka",
        "wait", "ishaara", "khush", "repeat", "5 minutes", "lunch tip", "follow", "day 31"]

def hilite(text):
    out = text
    for k in sorted(KEYS, key=len, reverse=True):
        out = re.sub(rf"(?i)\b({re.escape(k)})\b", lambda m: "\x01" + m.group(1) + "\x02", out)
    return out.replace("\x01", YEL).replace("\x02", WHT)

POP = r"{\fscx80\fscy80\t(0,110,\fscx106\fscy106)\t(110,190,\fscx100\fscy100)}"

subs = [
    (0.0, 4.2, "It's Day 31, aur aaj ek chhoti si picture book se bachche ko bolna sikhao."),
    (4.2, 8.8, "Kitaab padhne ki zaroorat nahi hai. Bas picture pe click karo aur bolo—"),
    (11.5, 15.5, "\"Ye aaloo hai. Aaj humne aaloo khaya tha.\""),
    (15.5, 17.5, "Page palatne ki koshish mat karo."),
    (17.5, 20.4, "Bachche ko bolne ka mauka do aur wait karo."),
    (20.4, 24.2, "Bachcha ishaara kare toh khush ho jao aur usi cheez ko repeat karo."),
    (24.2, 28.9, "Aaj 5 minutes ise try karo aur kal lunch tip ke liye mujhe follow kar lena."),
]

def chunks(text, n=4):
    w = text.split()
    res, cur = [], []
    for word in w:
        cur.append(word)
        if len(cur) >= n or word.endswith((".", ",", "—", "?", "!")) and len(cur) >= 2:
            res.append(" ".join(cur)); cur = []
    if cur:
        if res and len(cur) == 1:
            res[-1] += " " + cur[0]
        else:
            res.append(" ".join(cur))
    return res

events = []
def ev(layer, start, end, style, text):
    events.append(f"Dialogue: {layer},{ts(start)},{ts(end)},{style},,0,0,0,,{text}")

# word-chunk captions, timed by character share
for s, e, text in subs:
    cs = chunks(text)
    total = sum(len(c) for c in cs)
    t = s
    for c in cs:
        d = (e - s) * len(c) / total
        ev(1, t, t + d, "Cap", POP + hilite(c.upper() if False else c))
        t += d

# Hook title 0-4.2
ev(3, 0.0, 4.2, "Hook", r"{\fad(0,250)\fscx40\fscy40\t(0,180,\fscx112\fscy112)\t(180,300,\fscx100\fscy100)}DAY 31")
ev(3, 0.35, 4.2, "Pill", r"{\fad(200,250)\move(540,560,540,520,0,250)}Picture Book se\NBolna Sikhao")

# persistent small badge after hook
ev(2, 4.2, 28.9, "Badge", r"{\fad(300,300)}DAY 31")

# Aaloo moment: big pop word (replaces caption 8.8-11.5)
ev(4, 8.8, 11.5, "Big", r"{\fad(0,200)\fscx30\fscy30\t(0,150,\fscx118\fscy118)\t(150,260,\fscx100\fscy100)\t(900,1100,\frz-4)\t(1100,1300,\frz4)\t(1300,1450,\frz0)}AALOO!")

# Tip labels at top
for s, e, txt in [(15.5, 17.5, "TIP 1  ·  Page mat palto"),
                  (17.5, 20.4, "TIP 2  ·  Wait karo"),
                  (20.4, 24.2, "TIP 3  ·  Ishaara = Repeat")]:
    ev(3, s, e, "Tip", r"{\fad(150,150)\fscx85\fscy85\t(0,150,\fscx100\fscy100)}" + txt)

# CTA end
ev(3, 24.2, 25.8, "Tip", r"{\fad(150,150)}Sirf 5 minutes roz")
ev(3, 25.8, 28.9, "CTA", r"{\fad(200,0)\fscx60\fscy60\t(0,180,\fscx108\fscy108)\t(180,300,\fscx100\fscy100)\t(800,1100,\fscx106\fscy106)\t(1100,1400,\fscx100\fscy100)\t(1700,2000,\fscx106\fscy106)\t(2000,2300,\fscx100\fscy100)}FOLLOW KARO\N{\fs52}Kal: Lunch Tip")

header = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,6,3,2,80,80,360,1
Style: Hook,Inter Black,190,&H0000E5FF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,1,9,5,8,40,40,170,1
Style: Pill,Inter ExtraBold,62,&H00FFFFFF,&H00FFFFFF,&H006A4BFF,&H006A4BFF,0,0,0,0,100,100,0,0,3,16,0,5,60,60,0,1
Style: Badge,Inter ExtraBold,40,&H00FFFFFF,&H00FFFFFF,&H006A4BFF,&H006A4BFF,0,0,0,0,100,100,1,0,3,12,0,7,60,60,150,1
Style: Big,Inter Black,190,&H0000E5FF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,4,0,1,10,6,2,40,40,330,1
Style: Tip,Inter ExtraBold,56,&H00FFFFFF,&H00FFFFFF,&H006A4BFF,&H006A4BFF,0,0,0,0,100,100,0,0,3,18,0,8,60,60,230,1
Style: CTA,Inter Black,92,&H00000000,&H00FFFFFF,&H0000E5FF,&H0000E5FF,0,0,0,0,100,100,1,0,3,22,0,8,60,60,210,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(sys.argv[1], "w").write(header + "\n".join(events) + "\n")
