"""Vertical teaser Shorts/Reels (1080x1920) cut from the Expansion Technique YouTube video,
edited in the 'figuringout' reference style (reels/reference/figuringout_style/STYLE_GUIDE.md).

Usage: python3 make_short.py <short_id> <out.mp4> [--preview]   (ONLY=t1,t2 env renders test PNGs)
Each short = a few spoken segments from one raw source clip + a 3 s "full video on YouTube" end card.
"""
import json, math, os, re, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "reference", "figuringout_style", "fonts")
UP = "/root/.claude/uploads/813382c3-2781-5117-b778-fe7e6faffd1b"
W, H, FPS, SR = 1080, 1920, 30, 48000
YEL, WHITE = (242, 238, 30), (255, 255, 255)
CTA_DUR = 3.0
FACE = (640, 307)              # face centre in the 1280x720 sources (same camera set-up in every part)

ANTON = lambda s: ImageFont.truetype(os.path.join(FONTS, "Anton-Regular.ttf"), s)
INTER = lambda s: ImageFont.truetype(os.path.join(FONTS, "Inter-SemiBold.otf"), s)

SHORTS = {
    "s1_ye_lo": dict(
        src=f"{UP}/c1ced47f-InShot_20261210_202037916.mp4",
        hook=["KYA AAP BHI", "“YE LO” BOLTE HO?"],
        segments=[(0.12, 1.95, "Bachcha “paani” bolta hai aur hum bolte hain “ye lo”,"),
                  (2.11, 3.43, "bolke turant aage badh jaate hain."),
                  (3.77, 8.39, "Aaj ek chhoti si aadat change karenge aur bachche ki language turant kaise badhti hai, wo dekhenge."),
                  (8.91, 12.01, "Namaste, main Drishti, aur aaj ki technique ka naam hai Expansion.")],
        keywords={"paani": 0, "lo": 1, "badh": 0, "aadat": 1, "language": 0, "dekhenge": 0, "expansion": 1},
        bw=[(2.11, 3.43)], cta_still=9.3),
    "s2_galtiyan": dict(
        src=f"{UP}/8d72fa05-InShot_20261210_212245342.mp4",
        hook=["2 GALTIYAN JO", "BACHCHE KO CHUP KARA DETI HAIN"],
        segments=[(0.25, 0.70, "Pehli galti:"),
                  (1.05, 2.49, "bachche ko kabhi bhi pressurize mat karo."),
                  (2.75, 4.01, "“Repeat karo, bolo paani.”"),
                  (4.29, 6.53, "“Bolo! Bolo paani! Aapko pata hai, bolo paani!”"),
                  (6.93, 7.56, "Kabhi ye mat karo."),
                  (7.91, 10.87, "Hamesha bachche ke saath engage hone ki koshish karo."),
                  (11.19, 14.05, "Isse bachcha pressure feel karta hai aur wo bilkul bhi nahi bolta."),
                  (14.41, 14.90, "Doosri galti:")],
        keywords={"galti": 1, "pressurize": 0, "repeat": 0, "paani": 1, "mat": 1, "engage": 0, "pressure": 1, "nahi": 0},
        bw=[(2.75, 6.53)], cta_still=8.6,
        cliff=14.97),      # cut right after "Doosri galti:" -> the answer is in the full video
    "s3_examples": dict(
        src=f"{UP}/1abd4d94-InShot_20261210_205135674.mp4",
        hook=["1 WORD KO", "SENTENCE KAISE BANAYEIN?"],
        segments=[(0.43, 2.04, "Bachcha bolta hai “gaadi”,"),
                  (2.31, 3.43, "aapne bola: “laal gaadi”."),
                  (4.02, 5.01, "Bachcha bolta hai “doodh”,"),
                  (5.47, 7.94, "“Haan, garam doodh. Bahut garam doodh hai.”"),
                  (8.30, 10.74, "Aap isme bachche ki baat ko sahi nahi karte,"),
                  (11.06, 13.43, "balki aap uske words mein aur words add karke"),
                  (13.66, 15.00, "usse ek sentence formation de dete ho,"),
                  (15.25, 16.85, "jo bilkul naturally aap karte ho,")],
        keywords={"gaadi": 0, "laal": 1, "doodh": 0, "garam": 1, "bahut": 1, "sahi": 0, "add": 1, "sentence": 0, "naturally": 1},
        bw=[], cta_still=16.0),
}

SID, OUT = sys.argv[1], sys.argv[2]
PREVIEW = "--preview" in sys.argv
C = SHORTS[SID]
SRC = C["src"]
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), f"_tmp_{SID}")
os.makedirs(TMP, exist_ok=True)

# ------------------------------------------------------------------ timeline: keep spoken segments, drop pauses
KEEP = []
for s, e, _ in C["segments"]:
    a, b = max(0.0, s - 0.08), e + 0.10
    if "cliff" in C and e == C["segments"][-1][1]: b = C["cliff"]
    if KEEP and a - KEEP[-1][1] < 0.18: KEEP[-1] = (KEEP[-1][0], b)
    else: KEEP.append((a, b))
SPEECH_DUR = sum(b - a for a, b in KEEP)
OUT_DUR = SPEECH_DUR + CTA_DUR
NFRAMES = int(round(OUT_DUR * FPS))
def o2n(t):
    acc = 0.0
    for a, b in KEEP:
        if t < a: return acc
        if t <= b: return acc + t - a
        acc += b - a
    return acc

# ------------------------------------------------------------------ word timing (syllables spread over voiced frames)
def load_db():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(a) // 320
    return 20 * np.log10(np.sqrt((a[: n * 320].reshape(n, 320) ** 2).mean(1)) + 1e-9)
def syl(w):
    w = re.sub(r"[^a-z0-9]", "", w.lower())
    return 2 if w.isdigit() else max(1, len(re.findall(r"[aeiouy]+", w)))
def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())
def word_times():
    db = load_db(); words = []
    for s, e, text in C["segments"]:
        i0, i1 = int(s / 0.02), min(len(db), int(e / 0.02))
        cum = np.concatenate([[0], np.cumsum((db[i0:i1] > -36).astype(float) + 0.04)]); cum /= cum[-1]
        ws = text.split()
        wt = np.array([syl(w) + (0.7 if re.search(r"[,.?!:]$", w) else 0) for w in ws], float)
        wc = np.concatenate([[0], np.cumsum(wt)]) / wt.sum()
        for k, w in enumerate(ws):
            words.append(dict(w=w, t=o2n(s + np.searchsorted(cum, wc[k]) * 0.02), seg=e))
    return words

def chunks(words):
    """phrases of <= 4 words; a keyword closes its phrase (it is shown big, like the reference)."""
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        key = norm(w["w"]) in C["keywords"]
        end = nxt is None or nxt["seg"] != w["seg"] or re.search(r"[.?!:]$", w["w"])
        if key or end or len(cur) >= 4 or (re.search(r",$", w["w"]) and len(cur) >= 2):
            if not key and nxt is not None and norm(nxt["w"]) in C["keywords"] and len(cur) < 5 and not end:
                continue                               # keep the words leading into a keyword on the same card
            out.append(cur[:]); cur.clear()
    if cur: out.append(cur)
    res = []
    for i, ch in enumerate(out):
        t0 = ch[0]["t"]; t1 = out[i + 1][0]["t"] if i + 1 < len(out) else SPEECH_DUR
        res.append((t0, min(t1, ch[-1]["t"] + 1.6), ch))
    return res

def title_case(w): return w[:1].upper() + w[1:] if w[:1].isalpha() else (w[:2].upper() + w[2:] if w[:1] in "“\"" else w)

# ------------------------------------------------------------------ text sprites
def text_sprite(text, font, fill, shadow=True):
    tw = int(font.getlength(text)) + 40; asc, desc = font.getmetrics(); th = asc + desc + 30
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ImageDraw.Draw(sh).text((20, 18), text, font=font, fill=(0, 0, 0, 170))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d.text((20, 14), text, font=font, fill=fill + (255,))
    return im
def big_word(text, color):
    s = 250
    while ANTON(s).getlength(text) > 900 and s > 120: s -= 6
    return text_sprite(text, ANTON(s), color)

def blit(dst, im, x, y, a=1.0, scale=1.0):
    if a <= 0.01: return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
        x += (im.width / scale - im.width) / 2; y += (im.height / scale - im.height) / 2
    x, y = int(round(x)), int(round(y))
    arr = np.asarray(im).astype(np.float32)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + im.width), min(dst.shape[0], y + im.height)
    if x0 >= x1 or y0 >= y1: return
    sub = arr[y0 - y:y1 - y, x0 - x:x1 - x]; al = sub[..., 3:4] / 255 * a
    dst[y0:y1, x0:x1] = (dst[y0:y1, x0:x1] * (1 - al) + sub[..., :3] * al).astype(np.uint8)
ease = lambda u: 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))
def back(u):
    u = min(1, max(0, u)); c = 1.6
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2

# ------------------------------------------------------------------ camera: wide / close-up framings, whip-blur cuts
CW = 405                                           # 9:16 crop width at full source height
def framing(kind):
    if kind == "wide":  ch = 720.0; cy = 360.0
    else:                ch = 720 / 1.2; cy = FACE[1] + 0.08 * ch      # face sits at ~42% height, clear of captions
    cw = ch * 9 / 16
    return FACE[0], min(720 - ch / 2, max(ch / 2, cy)), cw, ch
def render_cam(src, fr, push):
    cx, cy, cw, ch = fr
    cw /= push; ch /= push
    sx = W / cw
    M = np.float32([[sx, 0, W / 2 - cx * sx], [0, sx, H / 2 - cy * sx]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
def grade(img, bw=False):
    f = img.astype(np.float32)
    f = f + 0.55 * (f - cv2.GaussianBlur(f, (0, 0), 2.2))           # clarity after upscale
    f = (f - 128) * 1.10 + 120
    if bw:
        g = f.mean(2, keepdims=True); f = np.repeat(g, 3, 2) * 1.05
    else:
        f[..., 0] *= 1.02; f[..., 2] *= 0.95
    return np.clip(f * VIG, 0, 255).astype(np.uint8)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.42 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2, 0, 1))[..., None]
def whip(img, strength):
    k = int(6 + 70 * strength) | 1
    ker = np.zeros((k, k), np.float32); ker[k // 2, :] = 1 / k
    return cv2.filter2D(img, -1, ker)

# ------------------------------------------------------------------ audio
def synth_whoosh(d=0.45):
    n = int(d * SR); t = np.arange(n) / SR
    noise = np.random.default_rng(3).normal(0, 1, n)
    env = np.sin(np.pi * t / d) ** 2
    bp = np.convolve(noise, np.ones(30) / 30, "same") - np.convolve(noise, np.ones(240) / 240, "same")
    return bp * env * 0.35
def synth_hit():
    n = int(0.9 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 55 * t * (1 + 0.6 * np.exp(-t * 20))) * np.exp(-t * 5) * 0.55
            + np.random.default_rng(5).normal(0, 1, n) * np.exp(-t * 30) * 0.08)
def ambient(dur):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    chords = [(110.0, 164.8, 220.0, 261.6), (87.3, 130.8, 174.6, 220.0), (98.0, 146.8, 196.0, 246.9), (82.4, 123.5, 164.8, 207.7)]
    seg = 4.0
    for i in range(int(dur / seg) + 1):
        a = int(i * seg * SR); b = min(n, int((i + 1.25) * seg * SR))
        if a >= n: break
        tt = t[a:b] - t[a]; env = np.minimum(1, tt / 1.2) * np.minimum(1, (tt[-1] - tt + 1e-3) / 1.2)
        for f in chords[i % 4]:
            out[a:b] += env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.003 * f * tt)) * 0.18
    beat = 60 / 84
    for k in range(int(dur / beat)):                         # soft heartbeat pulse
        a = int(k * beat * SR); m = min(n - a, int(0.35 * SR)); tt = np.arange(m) / SR
        out[a:a + m] += np.sin(2 * np.pi * 50 * tt) * np.exp(-tt * 14) * (0.5 if k % 2 == 0 else 0.3)
    out /= np.abs(out).max() + 1e-9
    fade = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 1.2)
    return out * fade

def build_audio(events):
    fc = [f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,areverse,afade=t=in:d=0.02,areverse[a{i}]" for i, (a, b) in enumerate(KEEP)]
    fc.append("".join(f"[a{i}]" for i in range(len(KEEP))) + f"concat=n={len(KEEP)}:v=0:a=1,highpass=f=70,"
              "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=mono[o]")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[o]", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    mix = np.zeros(int(OUT_DUR * SR) + SR, np.float32); mix[:len(v)] += v
    bed = ambient(OUT_DUR); mix[:len(bed)] += bed * 0.075
    W_, HIT = synth_whoosh(), synth_hit()
    for t, kind in events:
        s = W_ if kind == "whoosh" else HIT
        i = int(max(0, t) * SR); m = min(len(s), len(mix) - i)
        if m > 0: mix[i:i + m] += s[:m] * (0.55 if kind == "whoosh" else 0.5)
    mix = np.clip(mix[:int(OUT_DUR * SR)], -0.98, 0.98)
    p = os.path.join(TMP, "audio.wav")
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    return p

# ------------------------------------------------------------------ main
def main():
    words = word_times()
    caps = chunks(words)
    json.dump([(round(a, 2), round(b, 2), " ".join(w["w"] for w in ch)) for a, b, ch in caps],
              open(os.path.join(TMP, "captions.json"), "w"), indent=1, ensure_ascii=False)
    # sprites per caption: small words (title case) + optional big keyword
    CAPS = []
    for a, b, ch in caps:
        key = next((w for w in ch if norm(w["w"]) in C["keywords"]), None)
        small = [w for w in ch if w is not key]
        sm = [(w["t"], text_sprite(title_case(re.sub(r"[“”\"]", "", w["w"])), INTER(50), WHITE)) for w in small]
        bigs = None
        if key is not None:
            col = YEL if C["keywords"][norm(key["w"])] else WHITE
            bigs = (key["t"], big_word(re.sub(r"[^A-Za-z0-9!?']", "", key["w"]).upper(), col))
        CAPS.append((a, b, sm, bigs))

    # camera plan: alternate wide / close at each sentence; push-in grows slowly inside a shot
    cuts = sorted({round(o2n(s), 3) for s, _, _ in C["segments"]})
    shots = []
    for i, c in enumerate(cuts):
        shots.append((0.0 if i == 0 else c, "close" if i % 2 else "wide"))
    BW = [(o2n(a), o2n(b)) for a, b in C["bw"]]

    hs = 84
    while max(ANTON(hs).getlength(x) for x in C["hook"]) > 880: hs -= 2
    hook = [text_sprite(C["hook"][0], ANTON(hs), WHITE), text_sprite(C["hook"][1], ANTON(hs), YEL)]
    # CTA sprites
    cta_small = text_sprite("Poori Video Dekhiye", INTER(56), WHITE)
    cta_big = big_word("YOUTUBE PAR", YEL)
    cta_sub = text_sprite("Expansion Technique  ·  Link Neeche ↓", INTER(44), (225, 225, 225))
    play = Image.new("RGBA", (104, 74), (0, 0, 0, 0)); pd = ImageDraw.Draw(play)
    pd.rounded_rectangle([0, 0, 103, 73], 22, fill=(255, 0, 0, 255)); pd.polygon([(41, 20), (41, 54), (70, 37)], fill=(255, 255, 255, 255))

    events = [(s - 0.18, "whoosh") for s, _ in shots[1:]] + [(b[0], "hit") for _, _, _, b in CAPS if b is not None and b[1].height > 0][:0]
    events += [(SPEECH_DUR - 0.15, "whoosh"), (SPEECH_DUR + 0.25, "hit")]
    audio = build_audio(events)

    fc = [f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]" for i, (a, b) in enumerate(KEEP)]
    fc.append("".join(f"[v{i}]" for i in range(len(KEEP))) + f"concat=n={len(KEEP)}:v=1:a=0,fps=30,scale=1280:720,"
              f"tpad=stop_mode=clone:stop_duration={CTA_DUR + 0.5},format=rgb24[out]")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[out]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "slow",
                            "-crf", "26" if PREVIEW else "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac",
                            "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    only = [int(float(x) * FPS) for x in os.environ.get("ONLY", "").split(",") if x]
    FW, FC_ = framing("wide"), framing("close"); STILL = [None]
    for fi in range(NFRAMES):
        buf = dec.stdout.read(1280 * 720 * 3)
        if len(buf) < 1280 * 720 * 3: break
        if only and fi not in only: continue
        t = fi / FPS
        src = np.frombuffer(buf, np.uint8).reshape(720, 1280, 3)
        if STILL[0] is None and t >= o2n(C["cta_still"]): STILL[0] = src.copy()
        if t >= SPEECH_DUR and STILL[0] is not None: src = STILL[0]
        si = max(i for i, (s, _) in enumerate(shots) if s <= t) if t < SPEECH_DUR else len(shots) - 1
        s0, kind = shots[si]
        s1 = shots[si + 1][0] if si + 1 < len(shots) else SPEECH_DUR
        push = 1.0 + 0.05 * ease((t - s0) / max(0.5, s1 - s0))
        if t >= SPEECH_DUR:                                            # CTA: slow push on the held last frame
            push = 1.0 + 0.06 * ease((t - SPEECH_DUR) / CTA_DUR)
        frame = render_cam(src, FW if (kind == "wide" or t >= SPEECH_DUR) else FC_, push)
        bw = any(a <= t < b for a, b in BW)
        frame = grade(frame, bw)
        # whip blur around cuts
        for s, _ in shots[1:] + [(SPEECH_DUR, None)]:
            dt = t - s
            if -0.1 <= dt <= 0.1: frame = whip(frame, 1 - abs(dt) / 0.1)
        frame = np.ascontiguousarray(frame)
        # hook headline (visible from the first frame)
        ha = 1.0 if t < SPEECH_DUR else max(0.0, 1 - (t - SPEECH_DUR) / 0.3)
        blit(frame, hook[0], (W - hook[0].width) / 2, 170, ha); blit(frame, hook[1], (W - hook[1].width) / 2, 272, ha)
        if t < SPEECH_DUR:
            for a, b, sm, bigs in CAPS:
                if not (a <= t < b): continue
                fade_out = min(1, (b - t) / 0.12)
                line_w = sum(s.width - 40 for _, s in sm) + 14 * max(0, len(sm) - 1)
                x = (W - line_w) / 2 - 20; y = 1250 if bigs else 1330
                for ts, s in sm:                                        # words appear as they are spoken
                    al = 0.28 + 0.72 * ease((t - ts + 0.05) / 0.12)
                    blit(frame, s, x, y, al * fade_out); x += s.width - 40 + 14
                if bigs and t >= bigs[0] - 0.04:
                    u = (t - bigs[0] + 0.04) / 0.22
                    blit(frame, bigs[1], (W - bigs[1].width) / 2, 1310, min(1, u * 2) * fade_out, 0.86 + 0.14 * back(u))
                break
        else:
            u = t - SPEECH_DUR
            dark = np.ascontiguousarray((frame.astype(np.float32) * (1 - 0.45 * ease(u / 0.4))).astype(np.uint8)); frame = dark
            lw = play.width + 18 + cta_small.width - 40; lx = (W - lw) / 2
            blit(frame, play, lx, 1200, min(1, u / 0.25), 0.8 + 0.2 * back(u / 0.35))
            if u > 0.2: blit(frame, cta_small, lx + play.width + 18 - 20, 1192, min(1, (u - 0.2) / 0.2))
            if u > 0.4: blit(frame, cta_big, (W - cta_big.width) / 2, 1268, min(1, (u - 0.4) / 0.15), 0.86 + 0.14 * back((u - 0.4) / 0.25))
            if u > 0.75: blit(frame, cta_sub, (W - cta_sub.width) / 2, 1560, min(1, (u - 0.75) / 0.25))
        if only:
            Image.fromarray(frame).save(f"{OUT}_{t:.2f}.png")
            if fi >= max(only): break
            continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print(f"  {fi}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done", OUT, f"{OUT_DUR:.2f}s", "shots", [(round(s, 2), k) for s, k in shots])

if __name__ == "__main__":
    main()
