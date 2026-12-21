import cv2, numpy as np, base64, pathlib
c = cv2.imread('cut2.png', cv2.IMREAD_UNCHANGED)[420:1180, 180:560]; a = c[:, :, 3]
a = cv2.erode(a, np.ones((3, 3), np.uint8))  # trim fringe
ring = cv2.dilate((a > 128).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
ring = cv2.GaussianBlur(ring, (3, 3), 0)
out = np.zeros_like(c); out[:, :, :3] = 255; out[:, :, 3] = ring
af = (a / 255.0)[..., None]; out[:, :, :3] = (c[:, :, :3] * af + 255 * (1 - af)).astype(np.uint8)
out[:, :, 3] = np.maximum(ring, a)
cv2.imwrite('sticker.png', out)
E = pathlib.Path('/tmp/claude-0/s/314565393233/scratchpad/emoji/node_modules/@lobehub/fluent-emoji-3d/assets'); F = pathlib.Path('/home/user/Drishti/instagram/node_modules/@fontsource')
b64 = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode()
def ic(c):
    for n in (c + '.webp', c + '-fe0f.webp'):
        if (E / n).exists(): return 'data:image/webp;base64,' + b64(E / n)
    raise SystemExit('missing ' + c)
font = lambda fam, f, wgt=400: f"@font-face{{font-family:{fam};font-weight:{wgt};src:url(data:font/woff2;base64,{b64(F / f)})}}"
topics = [('1f3db', 'History'), ('1f30d', 'Geography'), ('2696', 'Polity'), ('1f4b0', 'Economy'), ('1f52c', 'Science'), ('1f4f0', 'Current Affairs')]
chips = ''.join(f'<div class="chip"><img src="{ic(c)}"><span>{n}</span></div>' for c, n in topics)
html = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{font('Fraunces','fraunces/files/fraunces-latin-900-normal.woff2',900)}
{font('Poppins','poppins/files/poppins-latin-800-normal.woff2',800)}
{font('Poppins','poppins/files/poppins-latin-600-normal.woff2',600)}
{font('Caveat','caveat/files/caveat-latin-700-normal.woff2',700)}
*{{box-sizing:border-box;margin:0}} body{{width:1080px;height:1350px;overflow:hidden}}
.post{{width:1080px;height:1350px;position:relative;overflow:hidden;font-family:Poppins;
 background:radial-gradient(circle at 75% 45%,#1F5FBF 0%,#0E2A66 45%,#071534 100%)}}
.grid{{position:absolute;inset:0;opacity:.13;background-image:linear-gradient(#fff 1px,transparent 1px),linear-gradient(90deg,#fff 1px,transparent 1px);background-size:60px 60px}}
.globe{{position:absolute;right:-170px;top:250px;width:900px;height:900px;border-radius:50%;border:3px solid rgba(255,255,255,.14)}}
.globe::before,.globe::after{{content:"";position:absolute;inset:0;border-radius:50%;border:3px solid rgba(255,255,255,.12)}}
.globe::before{{transform:scaleX(.55)}} .globe::after{{transform:scaleY(.55)}}
.sun{{position:absolute;right:70px;top:330px;width:620px;height:620px;border-radius:50%;background:radial-gradient(circle,#FFD54F 0%,#FFB300 55%,rgba(255,179,0,0) 72%);opacity:.9}}
.person{{position:absolute;right:-10px;bottom:-330px;height:1500px;filter:drop-shadow(0 20px 40px rgba(0,0,0,.5))}}
.tag{{position:absolute;left:60px;top:58px;background:#FFC93C;color:#0E2A66;font-weight:800;font-size:26px;padding:10px 26px;border-radius:40px;letter-spacing:1px}}
h1{{position:absolute;left:52px;top:118px;font-family:Fraunces;font-weight:900;font-size:200px;line-height:.95;color:#FFC93C;text-shadow:0 8px 0 #07193F,0 14px 30px rgba(0,0,0,.4)}}
h1 small{{display:block;font-size:150px;color:#fff}}
.with{{position:absolute;left:62px;top:500px;font-family:Caveat;font-weight:700;font-size:92px;color:#fff;transform:rotate(-4deg)}}
.with b{{color:#FFC93C;font-family:Poppins;font-weight:800;font-size:84px;letter-spacing:2px}}
.chips{{position:absolute;left:52px;top:670px;display:flex;flex-direction:column;gap:16px}}
.chip{{display:flex;align-items:center;gap:14px;background:rgba(255,255,255,.95);border-radius:50px;padding:8px 28px 8px 10px;width:max-content;box-shadow:0 6px 0 rgba(0,0,0,.25)}}
.chip img{{width:56px;height:56px}} .chip span{{font-weight:800;font-size:31px;color:#0E2A66}}
.bottom{{position:absolute;left:0;right:0;bottom:0;height:150px;background:#FFC93C;display:flex;align-items:center;padding:0 52px;gap:22px;border-top:6px solid #07193F}}
.bottom img{{width:86px}} .bottom .t{{font-weight:800;font-size:40px;color:#0E2A66;line-height:1.1}} .bottom .t span{{display:block;font-weight:600;font-size:27px;color:#3A4A6B}}
.follow{{margin-left:auto;background:#0E2A66;color:#fff;font-weight:800;font-size:34px;padding:18px 40px;border-radius:50px}}
.float{{position:absolute;width:110px;filter:drop-shadow(0 10px 18px rgba(0,0,0,.35))}}
</style></head><body><div class="post">
<div class="grid"></div><div class="globe"></div><div class="sun"></div>
<img class="float" src="{ic('2753')}" style="right:60px;top:170px;width:120px;transform:rotate(14deg)">
<img class="float" src="{ic('1f4a1')}" style="right:330px;top:110px;width:110px;transform:rotate(-12deg)">
<img class="float" src="{ic('1f4da')}" style="right:600px;top:930px;width:0px">
<img class="person" src="data:image/png;base64,{b64('sticker.png')}">
<div class="tag">DAILY GK · GS · QUIZ</div>
<h1>GK<small>GS</small></h1>
<div class="with">with <b>NITIN</b></div>
<div class="chips">{chips}</div>
<div class="bottom"><img src="{ic('1f3c6')}"><div class="t">Follow for daily GK quiz<span>SSC · UPSC · State exams · Railway</span></div><div class="follow">FOLLOW</div></div>
</div></body></html>'''
pathlib.Path('post2.html').write_text(html)
