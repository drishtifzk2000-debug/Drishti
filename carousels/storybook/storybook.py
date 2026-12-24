"""Storybook-style carousels (7 pages, 1080x1350) for Din 21-25.
Run: python3 storybook.py && node shoot.js"""
import pathlib

OUT = pathlib.Path(__file__).parent

FONTS = ''.join(
    f"@font-face{{font-family:'{fam}';src:url(fonts/{f}.woff2);font-weight:{w};font-style:{s}}}"
    for fam, f, w, s in [
        ('Fraunces', 'fraunces-latin-400-normal', 400, 'normal'),
        ('Fraunces', 'fraunces-latin-600-normal', 600, 'normal'),
        ('Fraunces', 'fraunces-latin-800-normal', 800, 'normal'),
        ('Fraunces', 'fraunces-latin-900-normal', 900, 'normal'),
        ('Fraunces', 'fraunces-latin-400-italic', 400, 'italic'),
        ('Fraunces', 'fraunces-latin-600-italic', 600, 'italic'),
        ('Hand', 'patrick-hand-latin-400-normal', 400, 'normal'),
    ])

CSS = FONTS + """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#ccc}
.page{width:1080px;height:1350px;position:relative;overflow:hidden;color:#3a2a1e;font-family:'Fraunces',serif;
 background:radial-gradient(ellipse at 20% 10%,#fffaf0 0,transparent 60%),radial-gradient(ellipse at 90% 95%,#f0dfbf 0,transparent 55%),#f8edd6}
.page:before{content:'';position:absolute;inset:34px;border:3px solid #c9a978;border-radius:18px;pointer-events:none}
.page:after{content:'';position:absolute;inset:46px;border:1.5px solid #dcc39a;border-radius:12px;pointer-events:none}
.inner{position:absolute;inset:46px;padding:50px 64px 40px;display:flex;flex-direction:column}
.head{display:flex;justify-content:space-between;align-items:center;font-family:'Fraunces';font-weight:600;font-style:italic;font-size:28px;color:#9a7a52}
.head .din{font-style:normal;font-weight:800;font-size:24px;letter-spacing:.12em;color:#fff;background:var(--c);padding:10px 22px;border-radius:99px}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;gap:34px}
.scene{align-self:center;position:relative;width:820px;height:400px;display:flex;align-items:flex-end;justify-content:center;gap:24px;font-size:150px;line-height:1;padding-bottom:42px}
.scene:before{content:'';position:absolute;inset:0;border-radius:50% 46% 52% 48%/55% 50% 50% 45%;background:var(--wash);opacity:.55;z-index:0}
.scene:after{content:'';position:absolute;left:80px;right:80px;bottom:34px;height:6px;border-radius:6px;background:#c9a978;opacity:.6}
.scene span{position:relative;z-index:1}
.scene .s{font-size:96px}.scene .xs{font-size:70px;align-self:center}
.scene .up{align-self:flex-start;margin-top:40px}
.narr{font-style:italic;font-size:46px;line-height:1.42;color:#4a3626}
.narr b{font-style:normal;font-weight:800;color:var(--c)}
.narr:first-letter{font-size:1em}
.drop:first-letter{float:left;font-style:normal;font-weight:900;font-size:128px;line-height:.82;margin:8px 16px 0 0;color:var(--c)}
.say{display:flex;gap:20px;align-items:flex-end}
.say.k{flex-direction:row-reverse}
.say .who{flex:none;width:108px;text-align:center;font-size:86px;line-height:1}
.say .who small{display:block;font-family:'Hand';font-size:28px;color:#9a7a52;margin-top:4px}
.bub{position:relative;font-family:'Hand';font-size:64px;line-height:1.12;background:#fff;border:4px solid #3a2a1e;border-radius:38px 42px 36px 44px;padding:22px 38px;box-shadow:7px 8px 0 rgba(58,42,30,.14)}
.say.m .bub{border-bottom-left-radius:8px}
.say.k .bub{background:var(--kid);border-bottom-right-radius:8px}
.bub.no{background:#fde3e1;border-color:#b8322c;color:#7a1f1a}
.x{font-family:'Hand';font-size:40px;color:#b8322c}
.tip{font-family:'Fraunces';font-size:36px;line-height:1.4;background:rgba(255,255,255,.65);border:2px dashed #c9a978;border-radius:22px;padding:24px 32px}
.tip b{color:var(--c)}
.foot{display:flex;justify-content:space-between;align-items:center;font-family:'Fraunces';font-size:28px;color:#9a7a52}
.foot .pg{font-style:italic}
.foot .turn{font-family:'Hand';font-size:36px;color:#3a2a1e}
.orn{text-align:center;font-family:'Hand';font-size:44px;color:#9a7a52;letter-spacing:.04em}
.scene.short{height:280px;width:700px;font-size:120px;padding-bottom:36px}.scene.short .s{font-size:84px}
/* cover */
.cover{background:var(--cov)}
.cover:before{border-color:rgba(255,255,255,.55)}.cover:after{border-color:rgba(255,255,255,.3)}
.cover .inner{color:#fff;text-align:center;align-items:center}
.cover .head{width:100%;color:rgba(255,255,255,.85)}
.cover .head .din{background:#ffd640;color:#3a2a1e}
.cover .kick{font-family:'Hand';font-size:40px;color:#ffe9a8}
.cover h1{font-family:'Fraunces';font-weight:900;font-size:122px;line-height:1;letter-spacing:-.01em;text-shadow:0 5px 0 rgba(0,0,0,.18)}
.cover .sub{font-style:italic;font-size:42px;color:rgba(255,255,255,.9)}
.cover .scene:before{background:#fff;opacity:.16}.cover .scene:after{background:#fff;opacity:.35}
.cover .by{font-size:30px;font-weight:600;letter-spacing:.06em;color:rgba(255,255,255,.85)}
.cover .foot{width:100%;color:rgba(255,255,255,.8)}.cover .foot .turn{color:#ffd640}
.seal{position:absolute;left:96px;top:660px;width:170px;height:170px;border-radius:50%;background:#ffd640;color:#3a2a1e;display:grid;place-items:center;text-align:center;font-family:'Hand';font-size:34px;line-height:1.05;transform:rotate(-12deg);box-shadow:0 6px 0 rgba(0,0,0,.18);z-index:2}
/* moral */
.moral h2,.end h2{font-family:'Fraunces';font-weight:900;font-size:84px;line-height:1.05;color:var(--c);text-align:center}
.moral .card{background:#fff;border:4px solid var(--c);border-radius:34px;padding:40px 46px;font-size:48px;line-height:1.35;font-weight:600;text-align:center;box-shadow:10px 10px 0 var(--wash)}
.moral .card em{font-style:normal;color:var(--c);font-weight:900}
.moral .try{align-self:center;font-family:'Hand';font-size:54px;background:#ffd640;padding:14px 40px;border-radius:99px;transform:rotate(-2deg)}
.compare{display:grid;gap:22px}
.compare div{display:flex;gap:24px;align-items:center;border-radius:28px;padding:26px 34px;font-family:'Hand';font-size:52px}
.compare .bad{background:#fde3e1;color:#7a1f1a}.compare .good{background:#e2f2e6;color:#1f5a33}
.compare i{font-style:normal;font-family:'Fraunces';font-weight:900;font-size:44px;width:68px;height:68px;border-radius:50%;display:grid;place-items:center;color:#fff;flex:none}
.bad i{background:#c23a32}.good i{background:#3fae72}
/* end */
.end .theend{font-family:'Fraunces';font-style:italic;font-weight:600;font-size:56px;text-align:center;color:#9a7a52}
.acts{display:grid;gap:20px}
.acts div{display:flex;gap:24px;align-items:center;background:#fff;border:3px solid #dcc39a;border-radius:26px;padding:24px 32px;font-family:'Fraunces';font-weight:600;font-size:40px;line-height:1.25}
.acts div.hot{background:var(--c);border-color:var(--c);color:#fff}
.acts span{font-size:52px;flex:none}
.next{text-align:center;font-family:'Hand';font-size:48px;color:#3a2a1e}
.next b{background:#ffd640;padding:2px 16px;border-radius:12px;font-weight:400}
"""

WHO = 'Drishti Narang · Speech Therapist'


def scene(*items, short=False):
    return f'<div class="scene{" short" if short else ""}">' + ''.join(
        f'<span class="{c}">{e}</span>' if c else f'<span>{e}</span>'
        for e, c in ((i if isinstance(i, tuple) else (i, '')) for i in items)) + '</div>'


def mom(t, cls=''): return f'<div class="say m"><div class="who">👩<small>Mumma</small></div><div class="bub {cls}">{t}</div></div>'
def kid(t): return f'<div class="say k"><div class="who">🧒<small>Chhotu</small></div><div class="bub">{t}</div></div>'
def narr(t, drop=False): return f'<p class="narr{" drop" if drop else ""}">{t}</p>'
def tip(t): return f'<div class="tip">{t}</div>'


DAYS = {}

DAYS[21] = dict(c='#5a7d3a', wash='#cfe3b0', kid='#e7f3d4', cov='linear-gradient(160deg,#6b8f45,#3f6128)',
    title='Ek… Do…<br>___?', kick='Din 21 of 100: ek, do, teen ginti karo', sub='Chhotu aur teen blocks ki kahani',
    cover=scene('🧒', ('🧱', 's'), ('🧱', 's'), ('❓', 's up')),
    pages=[
        [scene('👩', ('🧱', 's'), ('🚗', 's'), '🧒'),
         narr('Ek din playtime mein Mumma blocks le aayi. Chhotu ke saath baith gayi… aaj <b>saath mein ginti</b> karni thi.', True),
         tip('Blocks nahi hain? <b>Gaadiyan</b> bhi chalengi 🚗')],
        [scene(('🧱', ''), ('', '')),
         narr('Mumma ne ek block rakha aur boli…'), mom('"Ek." ☝️'),
         narr('Phir doosra block rakha…'), mom('"Do." ✌️')],
        [scene(('🧱', 's'), ('🧱', 's'), ('✋', 'up'), ('🧱', 'xs up')),
         narr('Teesra block haath mein liya… aur <b>ruk gayi.</b> ⏸️ Chhotu ki taraf dekha, aur intezaar kiya.', True),
         tip('Yahi hai asli trick: bachche ko <b>"teen" bolne ka mauka</b> do.')],
        [scene(('🧱', 's'), ('🧱', 's'), ('🧱', 's'), ('🎉', 's up'), short=True), kid('"Te…!"'),
         narr('Chhotu ne bas <b>"te"</b> bola. Par Mumma toh khushi se uchhal padi!'),
         mom('"Haan, teen! 👏"')],
    ],
    moral=['<div class="card">Ek… do… phir <em>ruko.</em><br>Aur agar wo <em>"te"</em> bhi bole —<br>toh khush ho jao! 🎉</div>',
           '<div class="try">Aaj 5 minute try karo ⏱️</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🧱',
             acts=[('hot', '📌', 'Save karo — playtime pe kaam aayegi'),
                   ('', '💬', 'Comment karo: aapka bachcha kitne tak ginti bolta hai?'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 22</b>: lunchtime ka trick 🍛'))

DAYS[22] = dict(c='#c0602a', wash='#f6d3b4', kid='#fbe6d3', cov='linear-gradient(160deg,#d9783c,#a2481c)',
    title='Garam ya<br>Thanda?', kick="Din 22 of 100: khana khate waqt 'garam' aur 'thanda'", sub='Chhotu ki lunch plate ki kahani',
    cover=scene(('♨️', 's up'), '🍚', '🧒', '🥣', ('❄️', 's up')),
    pages=[
        [scene(('🫓', 's'), ('🍚', 's'), '🧒', ('🥣', 's')),
         narr('Lunch ka time tha. Chhotu ki plate mein roti, chawal aur dahi tha. Aaj Mumma ne bataya ki <b>khana kaisa hai…</b>', True)],
        [mom('"Roti naram hai." 🫓'), mom('"Chawal garam hai." ♨️'), mom('"Dahi thanda hai." ❄️'),
         tip('Har baar sirf <b>ek word</b> pe zor do: naram… garam… thanda.')],
        [scene(('🥣', ''), ('✋', 'up'), ('❄️', 's up')),
         narr('Phir Mumma ne Chhotu ka haath dahi ki katori pe lagaya aur boli…'),
         mom('"Chhuo, thanda!" ❄️'),
         tip('⚠️ Garam cheez sirf <b>dikhao aur bolo</b> — haath mat lagwao.')],
        [scene('🧒', ('✋', 's up'), ('❄️', 's up')),
         narr('Chhotu ne chhua… aur suna <b>"thanda"</b>.', True),
         narr('Jab bachcha <b>chhoota hai aur sunta hai</b>, wo word ka matlab jaldi samajhta hai.')],
    ],
    moral=['<div class="card"><em>Chhoo ke</em> ✋ + <em>sun ke</em> 👂<br>= word ka matlab<br>jaldi samajh aata hai</div>',
           '<div class="try">Aaj lunch mein ek cheez ke saath try karo 🍛</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🍛',
             acts=[('hot', '📌', 'Save karo — kal lunch pe yaad rahega'),
                   ('', '💬', 'Comment karo: aaj bachche ki plate mein kya tha?'),
                   ('', '➕', 'Follow karo taaki miss na ho')],
             next='Kal <b>Din 23</b>: dinner ki baat 🍽️'))

DAYS[23] = dict(c='#3b5f9e', wash='#c9d8f0', kid='#dfe8f7', cov='linear-gradient(160deg,#4a70b0,#27447a)',
    title='Tumne kya<br>khaya?', kick='Din 23 of 100: dinner pe ye poocho', sub='Dinner table ki ek chhoti si kahani',
    cover=scene('👩', ('🍲', 's'), ('🥦', 's'), '🧒', ('🌙', 'xs up')),
    pages=[
        [scene('👩', ('🍽️', 's'), '🧒', ('🌙', 'xs up')),
         narr('Raat ko sab dinner pe baithe. Mumma ne sawal poochne se pehle <b>apni baat batayi…</b>', True),
         mom('"Aaj maine sabzi khayi." 🥦')],
        [scene('🧒', ('🤔', 's up'), short=True), mom('"Tumne kya khaya?"'),
         narr('Chhotu soch mein pad gaya. 🤔 Sawal thoda bada tha. Toh Mumma ne use <b>aasan</b> bana diya…')],
        [scene(('🍲', ''), ('<span style="font-family:Hand;font-size:80px">ya</span>', 'xs'), ('🥦', '')),
         mom('"Dal ya sabzi?"'),
         tip('Bas <b>do options</b> — chhota sa choice. Jawab dena aasan ho jaata hai.')],
        [scene(('🍲', ''), ('👏', 's up'), short=True), kid('"Dal!" 🍲'),
         narr('Chhotu ne jo bola, Mumma ne <b>wahi dohraya…</b>'),
         mom('"Haan, dal!" 👏')],
    ],
    moral=['<div class="card">Pehle <em>apni baat</em> batao 🗣️<br>phir <em>choice</em> do ✌️<br>— jawab dena aasan lagta hai</div>',
           '<div class="try">Aaj raat try karo 🌙</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🍽️',
             acts=[('hot', '💬', 'Comment mein batao — bachche ne kya bola?'),
                   ('', '📌', 'Save karo — dinner pe yaad rahega'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 24</b>: ek aur playtime idea 🚗'))

DAYS[24] = dict(c='#b23a48', wash='#f3c9cf', kid='#fbe0e4', cov='linear-gradient(160deg,#c94a59,#87232f)',
    title='Chal!<br>…Ruk!', kick="Din 24 of 100: gaadi aur 'ruk' 'chal'", sub='Chhotu ki gaadi ki kahani',
    cover=scene('🧒', ('💨', 's'), '🚗', ('🛑', 's up')),
    pages=[
        [scene(('💨', 's'), '🚗', ('', '')),
         narr('Aaj Mumma ne gaadi uthayi aur boli…', True), mom('"Chal!" 🚗'),
         narr('…aur gaadi chal padi!')],
        [scene('🚗', ('🛑', 's up')),
         mom('"Ruk!" ✋'), narr('Gaadi ruk gayi.')],
        [scene('👩', ('🚗', 's'), ('⏸️', 'xs up'), '🧒'),
         narr('Ab Mumma ne kuch nahi bola. Bas <b>ruki</b>, aur Chhotu ki taraf dekha…', True),
         tip('Bachche ko <b>"chal"</b> ya <b>"ruk"</b> bolne ka mauka do.')],
        [scene('🧒', ('💨', 's'), '🚗', short=True), kid('"Chal!"'),
         narr('Chhotu ke bolte hi Mumma ne <b>turant</b> gaadi chala di! 🚗💨'),
         tip('Wo bole toh <b>turant</b> gaadi chala do ya roko — der mat karo.')],
    ],
    moral=['<div class="card">Bachcha dekhta hai ki<br><em>uske bolne se kuch hota hai</em> —<br>aur wo aur bolta hai 🗣️</div>',
           '<div class="try">Aaj 3 baar try karo 🚗</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🚗',
             acts=[('hot', '📌', 'Save karo — playtime pe kaam aayegi'),
                   ('', '📤', 'Bhejo kisi parent ko jiske bachche ko gaadiyan pasand hain'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 25</b>: ek galti jo parents karte hain ⚠️'))

DAYS[25] = dict(c='#6b4aa8', wash='#dccff2', kid='#ece4f9', cov='linear-gradient(160deg,#7a5ac8,#45297e)',
    title='"Phir se<br>bolo?"', kick='Din 25 of 100: ye galti mat karo', sub='Ek galti jo hum pyaar mein kar dete hain',
    cover=scene('👩', ('❓', 's up'), '🧒'), seal='⚠️<br>common<br>galti',
    pages=[
        [kid('"Paa…"'),
         narr('Chhotu ne kuch bola. Mumma ko samajh nahi aaya. Toh unhone poocha…', True),
         mom('"Kya bola? Phir se bolo."', 'no'), '<div class="x" style="text-align:right">❌ yahi galti hai</div>'],
        [scene(('🧒', ''), ('😟', 's up')),
         narr('Chhotu <b>ghabra gaya.</b> Aur chup ho gaya.', True),
         tip('"Phir se bolo" sun ke bachche ko lagta hai ki usne <b>galat</b> bola.')],
        ['<div class="orn">⏪ kahani dobara ⏪</div>', kid('"Paa…"'),
         narr('Is baar Mumma ne jo <b>samajh aaya</b>, wahi dohraya…'),
         mom('"Paani? Haan, paani chahiye." 🥛')],
        [scene('🧒', ('👉', 's up'), '🥛', short=True), narr('Aur agar <b>kuch bhi samajh na aaye?</b>', True),
         mom('"Dikhao mujhe." 👀'),
         narr('Chhotu ne <b>ishara</b> kiya 👉 — aur Mumma ne word bol diya.')],
    ],
    moral=['<div class="compare"><div class="bad"><i>✕</i>"Kya bola? Phir se bolo."</div>'
           '<div class="good"><i>✓</i>"Paani? Haan, paani chahiye."</div>'
           '<div class="good"><i>✓</i>"Dikhao mujhe." 👉</div></div>',
           '<div class="try">Aaj se "phir se bolo" band 🙅‍♀️</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 💛',
             acts=[('hot', '📤', 'Bhejo us parent ko jise ye sunna chahiye'),
                   ('', '📌', 'Save karo — yaad rahega'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 26</b>: nayi kahani 📖'))


def page(day, d, i, n, body, kind=''):
    turn = '<span class="turn">panna palto →</span>' if i < n else '<span class="turn">✦ The End ✦</span>'
    return f'''<section class="page {kind}" id="p{i}"><div class="inner">
<div class="head"><span class="din">DIN {day}/100</span><span>{WHO}</span></div>
<div class="body">{body}</div>
<div class="foot"><span class="pg">— {i} —</span>{turn}</div></div></section>'''


def build():
    for day, d in DAYS.items():
        pages = []
        seal = f'<div class="seal">{d["seal"]}</div>' if d.get('seal') else ''
        pages.append(('cover', f'''{seal}<div class="kick">📖 {d["kick"]}</div>
<h1>{d["title"]}</h1><div class="sub">{d["sub"]}</div>{d["cover"]}
<div class="by">Ek kahani · har parent ke liye</div>'''))
        for p in d['pages']:
            pages.append(('', '\n'.join(p)))
        pages.append(('moral', '<h2>Kahani ki seekh ✨</h2>' + ''.join(d['moral'])))
        e = d['end']
        acts = ''.join(f'<div class="{c}"><span>{ic}</span>{t}</div>' for c, ic, t in e['acts'])
        pages.append(('end', f'<div class="theend">~ The End ~</div><h2>{e["h"]}</h2><div class="acts">{acts}</div><div class="next">{e["next"]}</div>'))
        n = len(pages)
        html = ''.join(page(day, d, i + 1, n, b, k) for i, (k, b) in enumerate(pages))
        style = f':root{{--c:{d["c"]};--wash:{d["wash"]};--kid:{d["kid"]};--cov:{d["cov"]}}}'
        (OUT / f'din{day}.html').write_text(
            f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Din {day} storybook</title><style>{CSS}{style}</style></head><body>{html}</body></html>',
            encoding='utf-8')
    print('built', list(DAYS))


if __name__ == '__main__':
    build()
