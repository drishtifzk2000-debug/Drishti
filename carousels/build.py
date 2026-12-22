"""Builds one HTML file per day (7 slides each, 1080x1350) for the Din 16-20 carousels."""
import html, json, pathlib

OUT = pathlib.Path(__file__).parent

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#ddd;font-family:'Inter',sans-serif;color:#1c1828}
.slide{width:1080px;height:1350px;position:relative;overflow:hidden;background:#fff8ec;display:flex;flex-direction:column;padding:72px 80px 64px}
.slide.cover{background:#1c1828;color:#fff}
.slide.cta{background:#7a5ac8;color:#fff}
.top{display:flex;justify-content:space-between;align-items:center;font-weight:800;font-size:28px;letter-spacing:.06em}
.pill{background:#ffd640;color:#1c1828;padding:12px 26px;border-radius:99px}
.cover .who,.cta .who{color:rgba(255,255,255,.75)}
.who{color:#6b6478;font-weight:700;letter-spacing:.02em}
.main{flex:1;display:flex;flex-direction:column;justify-content:center;gap:40px}
.kicker{font-weight:900;font-size:34px;letter-spacing:.1em;color:#7a5ac8}
.cover .kicker{color:#ffd640}
h1{font-family:'Inter Display','Inter',sans-serif;font-weight:900;font-size:104px;line-height:1.02;letter-spacing:-.02em}
h1 em{font-style:normal;color:#ffd640}
h1 .red{color:#ff5a64}
h2{font-family:'Inter Display','Inter',sans-serif;font-weight:900;font-size:76px;line-height:1.06;letter-spacing:-.015em}
h2 em{font-style:normal;color:#7a5ac8}
.cta h2 em{color:#ffd640}
.sub{font-size:40px;line-height:1.35;font-weight:600;color:#5b5468}
.cover .sub{color:rgba(255,255,255,.8)}
.cta .sub{color:rgba(255,255,255,.88)}
.art{font-size:190px;line-height:1;letter-spacing:10px}
.step{display:inline-flex;align-items:center;gap:18px;font-weight:900;font-size:32px;letter-spacing:.08em;color:#7a5ac8}
.step b{background:#7a5ac8;color:#fff;width:72px;height:72px;border-radius:50%;display:grid;place-items:center;font-size:38px;letter-spacing:0}
.bubble{position:relative;background:#fff;border:5px solid #1c1828;border-radius:44px;padding:40px 48px;font-size:54px;font-weight:800;line-height:1.25;box-shadow:12px 12px 0 #ffd640;align-self:flex-start;max-width:100%}
.bubble:after{content:'';position:absolute;left:70px;bottom:-38px;width:46px;height:46px;background:#fff;border-right:5px solid #1c1828;border-bottom:5px solid #1c1828;transform:rotate(45deg) skew(10deg,10deg)}
.bubble.kid{align-self:flex-end;background:#ffd640;box-shadow:12px 12px 0 #7a5ac8}
.bubble.kid:after{left:auto;right:70px;background:#ffd640}
.speaker{font-size:30px;font-weight:800;letter-spacing:.08em;color:#6b6478;margin-bottom:-24px}
.speaker.r{text-align:right}
.note{background:#efe9fb;border-radius:32px;padding:32px 40px;font-size:38px;line-height:1.4;font-weight:600}
.note b{font-weight:900;color:#7a5ac8}
.vs{display:grid;gap:26px}
.vs>div{border-radius:32px;padding:34px 40px;font-size:42px;font-weight:800;line-height:1.3;display:flex;gap:28px;align-items:center}
.vs .no{background:#fdecee}.vs .yes{background:#e3f5ea}
.vs i{font-style:normal;flex:none;width:76px;height:76px;border-radius:50%;display:grid;place-items:center;color:#fff;font-size:40px;font-weight:900}
.no i{background:#e23640}.yes i{background:#3fae72}
.vs small{display:block;font-size:32px;font-weight:600;color:#5b5468;margin-top:6px}
.list{display:grid;gap:22px}
.list>div{background:#fff;border:3px solid #ece5f7;border-radius:30px;padding:28px 36px;font-size:42px;font-weight:800;display:flex;gap:28px;align-items:center}
.list span.e{font-size:64px;flex:none;min-width:80px;white-space:nowrap;text-align:center}
.list small{display:block;font-size:32px;font-weight:600;color:#6b6478;margin-top:4px}
.chips{display:flex;flex-wrap:wrap;gap:22px}
.chip{border-radius:99px;padding:24px 38px;font-size:46px;font-weight:900;display:flex;gap:18px;align-items:center;background:#fff;border:4px solid #1c1828}
.dot{width:46px;height:46px;border-radius:50%;display:inline-block;border:3px solid rgba(0,0,0,.15)}
.big{font-family:'Inter Display','Inter',sans-serif;font-weight:900;font-size:220px;line-height:1;color:#7a5ac8;letter-spacing:-.03em}
.flow{display:flex;align-items:center;gap:20px;font-size:84px;flex-wrap:wrap}
.flow .arrow{font-size:56px;color:#9a92a8;font-weight:900}
.flow .lbl{font-size:40px;font-weight:900;background:#ffd640;border-radius:24px;padding:14px 24px}
.ctas{display:grid;gap:22px}
.ctas>div{background:rgba(255,255,255,.14);border:3px solid rgba(255,255,255,.35);border-radius:30px;padding:28px 36px;font-size:42px;font-weight:800;display:flex;gap:26px;align-items:center}
.ctas>div.hot{background:#ffd640;color:#1c1828;border-color:#ffd640}
.ctas span{font-size:56px}
.bottom{display:flex;justify-content:space-between;align-items:center;font-weight:800;font-size:30px;color:#9a92a8}
.cover .bottom,.cta .bottom{color:rgba(255,255,255,.7)}
.swipe{background:#1c1828;color:#fff;padding:16px 30px;border-radius:99px;font-size:30px}
.cover .swipe{background:#ffd640;color:#1c1828}
.blob{position:absolute;border-radius:50%;filter:blur(2px);opacity:.18}
"""

WHO = 'Drishti Narang · Speech Therapist'


def slide(day, i, n, body, kind=''):
    swipe = '<span class="swipe">swipe →</span>' if i < n else '<span></span>'
    deco = ''
    if kind == 'cover':
        deco = '<div class="blob" style="width:700px;height:700px;background:#ffd640;right:-260px;top:-220px"></div><div class="blob" style="width:520px;height:520px;background:#7a5ac8;left:-200px;bottom:-180px;opacity:.35"></div>'
    if kind == 'cta':
        deco = '<div class="blob" style="width:640px;height:640px;background:#ffd640;right:-240px;bottom:-240px;opacity:.22"></div>'
    return f'''<section class="slide {kind}" id="s{i}">{deco}
<div class="top"><span class="pill">DIN {day}/100</span><span class="who">{WHO}</span></div>
<div class="main">{body}</div>
<div class="bottom"><span>{i}/{n}</span>{swipe}</div></section>'''


def step(n, label): return f'<div class="step"><b>{n}</b>{label}</div>'
def bubble(text, kid=False): return f'<div class="bubble{" kid" if kid else ""}">{text}</div>'


DAYS = {}

DAYS[16] = [
    ('cover', '''<div class="kicker">PLAYTIME GAME 🧸</div>
<h1>Bachcha aapse nahi bolta…<br>par <em>gudiya</em> se bolega</h1>
<div class="sub">5 minute ka game — jisme bachche pe koi pressure nahi</div>
<div class="art">🧸🎎</div>'''),
    ('', '''<div class="kicker">KYUN KAAM KARTA HAI?</div>
<h2>Gudiya ke saath bolna <em>aasan</em> lagta hai</h2>
<div class="vs"><div class="no"><i>✕</i><div>"Bolo! Mumma bolo!"<small>= pressure → bachcha chup</small></div></div>
<div class="yes"><i>✓</i><div>Gudiya ke saath khel<small>= maza → bachcha khud bolta hai</small></div></div></div>'''),
    ('', f'''{step(1, 'GUDIYA YA TEDDY LO, USE KHILAO')}
<h2>Aap bolo 👇</h2>
{bubble('"Gudiya khana khaa rahi hai.<br>Yum yum! 😋"')}
<div class="note"><b>Tip:</b> slow bolo, khush awaaz mein. "Yum yum" jaise maze ke sounds bachche jaldi copy karte hain.</div>'''),
    ('', f'''{step(2, 'AB BACHCHE KO KAAM DO')}
<h2>Bachche se bolo 👇</h2>
{bubble('"Gudiya ko <u>paani</u> do 🥛"')}
<div class="note"><b>Koi sawal nahi,</b> koi test nahi — bas ek chhota sa kaam. Bachcha khelte khelte sunta hai.</div>'''),
    ('', f'''{step(3, 'JO BHI BOLE — DOHRAO')}
<div class="speaker r">BACHCHA</div>
{bubble('"Paani!" <small style="font-size:34px;font-weight:600">(ya sirf "pa")</small>', kid=True)}
<div class="speaker">AAP</div>
{bubble('"Haan, paani! Gudiya paani pee rahi hai 🥛"')}
<div class="note">Aadha word bhi <b>jeet</b> hai 👏 Use poora karke wapas bolo.</div>'''),
    ('', '''<div class="kicker">AUR KYA KHEL SAKTE HO?</div>
<h2>Ek gudiya, <em>4 games</em></h2>
<div class="list"><div><span class="e">😴</span><div>Gudiya ko sulao<small>"So jao, gudiya. Shhh…"</small></div></div>
<div><span class="e">🛁</span><div>Gudiya ko nahlao<small>"Chhap chhap! Paani!"</small></div></div>
<div><span class="e">👋</span><div>Gudiya ko tata karo<small>"Bye bye, gudiya!"</small></div></div>
<div><span class="e">🎢</span><div>Gudiya ko jhoola do<small>"Upar… neeche!"</small></div></div></div>'''),
    ('cta', '''<h2>Aaj sirf <em>5 minute</em><br>try karo 🧸</h2>
<div class="ctas"><div class="hot"><span>📌</span>Save karo — playtime pe kaam aayega</div>
<div><span>💬</span>Comment: bachche ka favourite toy kaunsa hai?</div>
<div><span>➕</span>Follow karo — kal Din 17: lunchtime ka trick 🍛</div></div>'''),
]

DAYS[17] = [
    ('cover', '''<div class="kicker">LUNCHTIME TRICK 🍛</div>
<h1>Lunch plate =<br><em>free speech class</em></h1>
<div class="sub">Khana khate waqt bachche ko rang sikhao — bina alag time nikaale</div>
<div class="art" style="font-size:150px">🟡🔴🟤</div>'''),
    ('', '''<div class="kicker">KYUN LUNCH TIME?</div>
<h2>Roz khaana = roz <em>same words</em> = jaldi yaad</h2>
<div class="list"><div><span class="e">🔁</span><div>Roz wahi plate, wahi rang<small>repeat se words pakke hote hain</small></div></div>
<div><span class="e">👀</span><div>Cheez saamne hoti hai<small>bachcha dekhta bhi hai, sunta bhi hai</small></div></div>
<div><span class="e">⏱️</span><div>Koi extra time nahi<small>khana toh roz khilate hi ho</small></div></div></div>'''),
    ('', f'''{step(1, 'PLATE KI HAR CHEEZ KA RANG BOLO')}
<h2>Aap bolo 👇</h2>
<div class="chips"><div class="chip"><span class="dot" style="background:#f4c430"></span>Dal — yellow</div>
<div class="chip"><span class="dot" style="background:#e23640"></span>Tamatar — red</div>
<div class="chip"><span class="dot" style="background:#9b6a3c"></span>Roti — brown</div></div>
<div class="note"><b>Tip:</b> rang ka word thoda zor se aur slow bolo — "Dal <b>yellow</b> hai."</div>'''),
    ('', f'''{step(2, 'PHIR POOCHO')}
{bubble('"Ye kaunsa rang hai? 🤔"')}
<div class="note">Jawab na aaye? <b>Koi baat nahi.</b> Khud bolo — "Red!" — aur khaate raho. Pressure zero rakhna hai.</div>'''),
    ('', f'''{step(3, 'BOLE YA ISHARA KARE — DOHRAO')}
<div class="speaker r">BACHCHA</div>
{bubble('👉 <small style="font-size:36px;font-weight:600">(tamatar ki taraf ishara)</small>', kid=True)}
<div class="speaker">AAP</div>
{bubble('"Haan! <u>Red</u> tamatar! 🍅"')}
<div class="note">Ishara bhi <b>baat karna</b> hai 👏 Aap uske ishare ko word do.</div>'''),
    ('', '''<div class="kicker">SHURU KAISE KAREIN?</div>
<h2>Is hafte sirf <em>ek rang</em></h2>
<div class="big" style="color:#e23640">RED 🔴</div>
<div class="list"><div><span class="e">🍅</span><div>Tamatar</div></div><div><span class="e">🍎</span><div>Seb</div></div><div><span class="e">🍉</span><div>Tarbooz</div></div></div>'''),
    ('cta', '''<h2>Aaj lunch mein<br><em>ek rang</em> try karo 🍛</h2>
<div class="ctas"><div class="hot"><span>📌</span>Save karo — kal lunch pe kaam aayega</div>
<div><span>💬</span>Comment: bachche ka favourite khana?</div>
<div><span>➕</span>Follow karo — kal Din 18: dinner ka ek sawal 🍽️</div></div>'''),
]

DAYS[18] = [
    ('cover', '''<div class="kicker">DINNER TIME 🍽️</div>
<h1>Dinner pe bas<br>ek sawal poocho:<br><em>"Kaun?"</em></h1>
<div class="sub">Naam aur chhote sentences sikhne ka sabse simple tarika</div>'''),
    ('', '''<div class="kicker">ISSE BACHCHA KYA SEEKHTA HAI?</div>
<h2>Ek sawal, <em>do faayde</em></h2>
<div class="list"><div><span class="e">👨‍👩‍👦</span><div>Naam<small>papa, mummy, didi, dadi…</small></div></div>
<div><span class="e">🗣️</span><div>Chhote sentences<small>"Papa khaa rahe hain."</small></div></div></div>'''),
    ('', f'''{step(1, 'SAB KHAANE BAITHE HON, TAB POOCHO')}
{bubble('"Kaun khaa raha hai? 🤔"')}
<div class="note"><b>Tip:</b> sawal poochte hi bachche ki taraf excited face banao — jaise koi game shuru ho raha ho.</div>'''),
    ('', f'''{step(2, 'KHUD JAWAB DO — ISHARA KARKE')}
<div class="list"><div><span class="e">👉👨</span><div>"Papa khaa rahe hain."</div></div>
<div><span class="e">👉👩</span><div>"Mummy khaa rahi hain."</div></div>
<div><span class="e">👉🧒</span><div>"Tum khaa rahe ho!"</div></div></div>
<div class="note">Bachcha sunta hai: <b>naam + kaam</b> = chhota sentence.</div>'''),
    ('', f'''{step(3, 'BACHCHA "PAPA" BOLE? CELEBRATE!')}
<div class="speaker r">BACHCHA</div>
{bubble('"Papa!"', kid=True)}
<div class="speaker">AAP</div>
{bubble('"Haan, papa! 👏<br>Papa khaa rahe hain!"')}
<div class="note">Taali, smile, high-five — bachche ko lagna chahiye ki <b>bolne se maza aata hai.</b></div>'''),
    ('', '''<div class="kicker">BONUS</div>
<h2>Din bhar ke <em>"kaun"</em> sawal</h2>
<div class="list"><div><span class="e">😴</span><div>"Kaun so raha hai?"</div></div>
<div><span class="e">🚪</span><div>"Kaun aaya?"</div></div>
<div><span class="e">🛁</span><div>"Kaun naha raha hai?"</div></div>
<div><span class="e">🐶</span><div>"Kaun bhaunk raha hai?"</div></div></div>'''),
    ('cta', '''<h2>Aaj raat <em>try</em> karo 🍽️</h2>
<div class="ctas"><div class="hot"><span>💬</span>Comment mein batao — bachche ne kya bola?</div>
<div><span>📌</span>Save karo — dinner pe yaad rahega</div>
<div><span>➕</span>Follow karo — kal Din 19: ek playtime game ⬆️⬇️</div></div>'''),
]

DAYS[19] = [
    ('cover', '''<div class="kicker">PLAYTIME GAME ⬆️⬇️</div>
<h1>1 ball.<br>2 words.<br><em>5 minute.</em></h1>
<div class="sub">"Upar-neeche" game — action words sikhane ka maze wala tarika</div>
<div class="art" style="font-size:160px">⚽⬆️⬇️</div>'''),
    ('', '''<div class="kicker">KYUN KHELEIN?</div>
<h2>Bachcha <em>action words</em> maze mein seekhta hai</h2>
<div class="vs"><div class="yes"><i>✓</i><div>Word + action saath mein<small>"Upar!" bolo aur toy upar karo — bachcha samajhta hai</small></div></div>
<div class="yes"><i>✓</i><div>Chhota aur repeat hone wala<small>2 hi words — copy karna aasan</small></div></div></div>'''),
    ('', f'''{step(1, 'BOLO "UPAR!" — TOY UPAR KARO')}
<div class="big">UPAR! ⬆️</div>
<div class="note"><b>Tip:</b> awaaz bhi upar le jao — "Upaaaar!" Bachche ko sound mein bhi farak sunai dena chahiye.</div>'''),
    ('', f'''{step(2, 'BOLO "NEECHE!" — TOY NEECHE KARO')}
<div class="big" style="color:#e2793a">NEECHE! ⬇️</div>
<div class="note">3–4 baar <b>same rhythm</b> mein repeat karo: upar… neeche… upar… neeche…</div>'''),
    ('', f'''{step(3, 'AB RUKO ⏸️')}
<h2>Toy upar pakdo… aur <em>wait</em> karo</h2>
<div class="speaker r">BACHCHA</div>
{bubble('"Upar!" <small style="font-size:34px;font-weight:600">(ya sirf "ne…")</small>', kid=True)}
<div class="note">Jaise hi bole — <b>turant game chalu karo!</b> Bachcha seekhta hai: mere bolne se game chalta hai.</div>'''),
    ('', '''<div class="kicker">AUR KAHAN TRY KAREIN?</div>
<h2>Din bhar <em>upar-neeche</em></h2>
<div class="list"><div><span class="e">🎢</span><div>Jhoola<small>"Upar… neeche!"</small></div></div>
<div><span class="e">🪜</span><div>Seedhi<small>"Upar chalo! Neeche aao!"</small></div></div>
<div><span class="e">🫧</span><div>Bubbles<small>"Bubble upar gaya!"</small></div></div>
<div><span class="e">🤗</span><div>Bachche ko god mein uthao<small>"Upaaar!" 😄</small></div></div></div>'''),
    ('cta', '''<h2>Aaj sirf <em>5 minute</em><br>try karo ⚽</h2>
<div class="ctas"><div class="hot"><span>📌</span>Save karo — playtime pe kaam aayega</div>
<div><span>📤</span>Bhejo kisi parent ko jiska bachcha late bol raha hai</div>
<div><span>➕</span>Follow karo — kal Din 20: ek galti jo parents karte hain ⚠️</div></div>'''),
]

DAYS[20] = [
    ('cover', '''<div class="kicker">⚠️ COMMON GALTI</div>
<h1>Bachcha maange…<br>aur aap <span class="red">turant</span><br>de dete ho?</h1>
<div class="sub">Ye pyaar hai 💛 — par isse bachche se bolne ka mauka chhin jaata hai</div>'''),
    ('', '''<div class="kicker">KYA HOTA HAI?</div>
<h2>Bina bole sab mil jaata hai — toh <em>bolna kyun?</em></h2>
<div class="flow"><span>👉</span><span class="arrow">→</span><span>🥛</span><span class="arrow">→</span><span class="lbl">bolne ki zaroorat hi nahi</span></div>
<div class="note">Bachcha ishara karta hai, hum turant samajh jaate hain. Hum <b>bahut acche parents</b> hain — bas yahan ek chhota sa change chahiye 😊</div>'''),
    ('', f'''{step(1, 'BAS 3 SECOND RUKO')}
<div class="big">1… 2… 3… ⏳</div>
<div class="note">Cheez apne chehre ke paas pakdo aur bachche ki aankhon mein dekho. <b>Ye chup rehna hi uska mauka hai.</b></div>'''),
    ('', f'''{step(2, 'WORD BOLO, PHIR DO')}
{bubble('"Paani chahiye?<br>Haan, <u>paani</u>." 🥛')}
<div class="note">Har baar <b>same word</b> — paani, paani, paani. Bachcha roz sunega toh copy karega.</div>'''),
    ('', f'''{step(3, 'SIRF ISHARA KARE? TAB BHI THEEK HAI 👍')}
<div class="vs"><div class="yes"><i>✓</i><div>Ishara bhi communication hai<small>bachche ko daantna nahi, mana nahi karna</small></div></div>
<div class="yes"><i>✓</i><div>Aap word bolo, aur de do<small>dheere dheere ishara → aadha word → poora word</small></div></div></div>'''),
    ('', '''<div class="kicker">PEHLE vs AB</div>
<div class="vs"><div class="no"><i>✕</i><div>Pehle<small style="font-size:64px">👉 → 🥛</small></div></div>
<div class="yes"><i>✓</i><div>Ab<small style="font-size:64px">👉 → ⏳ → "Paani!" → 🥛</small></div></div></div>
<h2>Sirf <em>3 second</em> ka farak 💛</h2>'''),
    ('cta', '''<h2>Aaj se <em>3 second</em><br>ka wait try karo ⏳</h2>
<div class="ctas"><div class="hot"><span>📥</span>Comment CHECKLIST — 10 tips DM mein</div>
<div><span>📤</span>Bhejo us parent ko jise iski zaroorat hai</div>
<div><span>📌</span>Save karo · ➕ Follow for Din 21</div></div>'''),
]


def build():
    for day, slides in DAYS.items():
        n = len(slides)
        body = '\n'.join(slide(day, i + 1, n, b, k) for i, (k, b) in enumerate(slides))
        page = f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Din {day} carousel</title><style>{CSS}</style></head><body>{body}</body></html>'
        (OUT / f'din{day}.html').write_text(page, encoding='utf-8')
    print(json.dumps({d: len(s) for d, s in DAYS.items()}))


if __name__ == '__main__':
    build()
