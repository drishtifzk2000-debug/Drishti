"""Din 26-30 storybook carousels, using the same template as storybook.py.
Run: python3 days26_30.py && node shoot.js"""
import storybook as sb
from storybook import scene, mom, kid, narr, tip

D = {}

D[26] = dict(c='#2f7f7a', wash='#c4e6e2', kid='#ddf1ee', cov='linear-gradient(160deg,#3a9690,#1f5c58)',
    title='Bow bow!', kick='Din 26 of 100: jaanwar ki awaaz', sub='Chhotu aur khilona kutte ki kahani',
    cover=scene('🧒', ('🐶', ''), ('🐱', 's'), ('🐄', 's')),
    pages=[
        [scene('👩', ('🐶', 's'), '🧒'),
         narr('Aaj playtime mein Mumma ek <b>khilona kutta</b> le aayi. Aaj jaanwaron ki awaazein nikaalni thi! 🐾', True)],
        [scene(('🐶', ''), ('💬', 's up'), short=True), mom('"Kutta. Bow bow!" 🐶'),
         narr('Phir Mumma <b>ruk gayi…</b> ⏸️ aur Chhotu ki taraf dekha.'),
         tip('Bachche ko <b>"bow"</b> bolne ka mauka do.')],
        [scene(('🐶', 's'), '🧒', ('🎉', 's up'), short=True), kid('"Bo!"'),
         narr('Chhotu ne bas <b>"bo"</b> bola — aur Mumma khush ho gayi!'),
         mom('"Haan! Bow bow!" 👏')],
        [narr('Ek jaanwar ho gaya… ab <b>do aur!</b>', True),
         mom('"Billi. Meow!" 🐱'), mom('"Gaay. Moo!" 🐄'),
         tip('Har awaaz ke baad <b>ruko</b> — Chhotu ki baari aane do.')],
    ],
    moral=['<div class="card">Awaazein = bachche ke<br><em>pehle words</em> 🐶<br>wo unhe <em>maze se</em> dohrata hai</div>',
           '<div class="try">3 jaanwar, aaj hi try karo 🐶🐱🐄</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🐶',
             acts=[('hot', '📌', 'Save karo — playtime pe kaam aayegi'),
                   ('', '💬', 'Comment karo: bachche ka favourite jaanwar kaunsa hai?'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 27</b>: lunchtime ka trick 🍛'))

D[27] = dict(c='#9a6b16', wash='#f1dfb2', kid='#f8ecce', cov='linear-gradient(160deg,#b8852a,#7a520c)',
    title='Mera ya<br>Tumhara?', kick="Din 27 of 100: khana khate waqt 'mera' 'tumhara'", sub='Do plates ki kahani',
    cover=scene(('🍽️', 's'), '👩', '🧒', ('🍽️', 's')),
    pages=[
        [scene('👩', ('🫓', 's'), ('🫓', 's'), '🧒'),
         narr('Lunch ka time tha. Mumma aur Chhotu, dono ki plate mein roti thi. Aaj Mumma ne <b>"mera"</b> aur <b>"tumhara"</b> sikhaya…', True)],
        [scene(('🫓', ''), ('✋', 's up'), short=True),
         narr('Mumma ne <b>apni plate</b> pe haath rakha…'), mom('"Mera roti." ✋')],
        [scene('🧒', ('👉', 's up'), ('🫓', 's'), short=True),
         narr('Phir <b>Chhotu ki plate</b> pe haath rakha…'), mom('"Tumhara roti." 👉')],
        [mom('"Ye kiska hai?" 🤔'),
         kid('👉 <small style="font-size:34px">(apni plate)</small>'),
         narr('Chhotu ne <b>ishara</b> kiya — aur Mumma ne dohraya…'),
         mom('"Haan, tumhara!" 👏')],
    ],
    moral=['<div class="card"><em>Mera</em> ✋ = apni plate<br><em>Tumhara</em> 👉 = bachche ki plate<br>haath rakh ke bolo 🍽️</div>',
           '<div class="try">Aaj lunch mein ek baar try karo 🍛</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🍛',
             acts=[('hot', '📌', 'Save karo — kal lunch pe yaad rahega'),
                   ('', '💬', 'Comment karo: bachcha ishara karta hai ya bolta hai?'),
                   ('', '➕', 'Follow karo taaki miss na ho')],
             next='Kal <b>Din 28</b>: dinner ki baat 🍽️'))

D[28] = dict(c='#3f4a8a', wash='#cfd4f0', kid='#e2e5f7', cov='linear-gradient(160deg,#4b57a0,#262d5e)',
    title='Aaj kya<br>hua?', kick='Din 28 of 100: dinner pe din ki kahani', sub='Dinner pe din ki ek chhoti si baat',
    cover=scene('👩', ('🍽️', 's'), '🧒', ('🌙', 'xs up')),
    pages=[
        [scene('👩', ('🍽️', 's'), '🧒', ('⭐', 'xs up')),
         narr('Raat ko dinner pe Mumma ne Chhotu ko <b>aaj ki ek chhoti si baat</b> batayi…', True)],
        [scene(('🌳', ''), ('🛝', 's'), short=True), mom('"Aaj humne park mein jhoola jhoola." 🌳'),
         tip('Bas <b>ek line.</b> Lambi kahani nahi.')],
        [mom('"Tumhe jhoola pasand aaya?"'),
         kid('😊 <small style="font-size:34px">(sar hilaya)</small>'),
         narr('Chhotu ne bas <b>sar hilaya</b> — par Mumma phir bhi <b>khush ho gayi!</b> 👏')],
        [scene('🧒', ('👂', 's up'), ('💬', 's up'), short=True),
         narr('Jab hum din ki baatein batate hain, bachcha <b>sentences sunna aur samajhna</b> seekhta hai.', True),
         tip('"Haan" bole ya sirf sar hilaye — <b>dono jeet hain.</b>')],
    ],
    moral=['<div class="card"><em>Ek baat</em> batao 🗣️<br>phir <em>ek sawal</em> poocho ❓<br>— bas itna hi!</div>',
           '<div class="try">Aaj raat ek hi baat batao 🌙</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 🌙',
             acts=[('hot', '💬', 'Comment mein bataiye — aapne aaj kya baat batayi?'),
                   ('', '📌', 'Save karo — dinner pe yaad rahega'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 29</b>: ek aur playtime idea 📦'))

D[29] = dict(c='#8a5a3b', wash='#ecd5c3', kid='#f5e6da', cov='linear-gradient(160deg,#a06b48,#5e3a22)',
    title='Dabba<br>kholo!', kick='Din 29 of 100: dabba kholo, bolo', sub='Chhotu aur band dabbe ki kahani',
    cover=scene('🧒', ('📦', ''), ('❓', 's up')),
    pages=[
        [scene('👩', ('📦', ''), ('🧸', 's up')),
         narr('Aaj Mumma ne ek dabba liya aur uske andar <b>ek toy chhupa diya.</b> 🤫', True)],
        [scene(('📦', ''), ('🔒', 's up'), short=True), mom('"Dabba band hai." 📦'),
         narr('Phir Chhotu ko dikhaya ki dabba <b>nahi khul raha…</b> aur ruk gayi. ⏸️')],
        [scene(('📦', 's'), ('🧸', 'up'), ('🎉', 's up'), short=True), kid('"Kholo!"'),
         narr('Chhotu ne bola — aur Mumma ne <b>turant</b> dabba khol diya! 🧸'),
         tip('"Kholo" ho ya <b>"open"</b> — dono chalega.')],
        [narr('Aur agar Chhotu <b>kuch na bole?</b>', True),
         mom('"Kholo!" 📦'),
         narr('Mumma ne <b>khud bola</b> — aur dabba khol diya.')],
    ],
    moral=['<div class="card">Bachche ko samajh aata hai ki<br><em>bolne se kaam hota hai</em> 📦✨</div>',
           '<div class="try">Aaj 3 baar try karo 📦</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 📦',
             acts=[('hot', '📌', 'Save karo — playtime pe kaam aayegi'),
                   ('', '📤', 'Bhejo kisi parent ko jiska bachcha late bol raha hai'),
                   ('', '➕', 'Follow karo — nayi kahani roz')],
             next='Kal <b>Din 30</b>: ek galti jo parents karte hain ⚠️'))

D[30] = dict(c='#c23a32', wash='#f3cdc9', kid='#fbe3e0', cov='linear-gradient(160deg,#3e3650,#1d1828)',
    title='Screen ON,<br>Baat OFF?', kick='Din 30 of 100: ye galti mat karo', sub='30 din ho gaye… aur ek badi galti baaki hai',
    cover=scene(('📱', 's'), '🧒', ('🔇', 's up')), seal='🎉<br>30/100<br>complete',
    pages=[
        [scene('🧒', ('📱', '')),
         narr('Khana ho ya khelna… Chhotu ko hamesha <b>tablet ya mobile</b> pe bitha diya jaata tha. 📱', True),
         '<div class="x" style="text-align:right">❌ yahi badi galti hai</div>'],
        [scene('🧒', ('👂', 's up'), ('📱', 's'), short=True),
         narr('Screen pe bachcha <b>sunta hai…</b> par <b>bolta nahi.</b>', True),
         tip('Bolna tab seekhta hai jab <b>koi uske saath baat kare.</b>')],
        ['<div class="orn">✨ phir ek din… ✨</div>',
         scene('👩', ('📵', 's up'), '🧒', short=True),
         narr('Mumma ne screen <b>band</b> kar di — khana khate waqt bhi, khelte waqt bhi.')],
        [scene('👩', ('💬', 's up'), '🧒', short=True),
         narr('Aur roz <b>bas 10 minute</b> — sirf baat. Mumma aur Chhotu, aamne-saamne. 💛', True),
         tip('Kya baat karein? <b>Din 16 se 29</b> ke games try karo 😉')],
    ],
    moral=['<div class="compare"><div class="bad"><i>✕</i>📱 Screen ON = bolna nahi</div>'
           '<div class="good"><i>✓</i>📵 Screen OFF + 10 min baat</div></div>',
           '<div class="try">Fark aapko khud dikhega 💛</div>'],
    end=dict(h='Kahani khatam…<br>ab aapki baari! 📵',
             acts=[('hot', '📥', 'Comment CHECKLIST — "Screen OFF, Baat ON" checklist DM mein'),
                   ('', '📤', 'Bhejo us parent ko jise ye sunna chahiye'),
                   ('', '➕', 'Follow karo — agle 70 din ki kahaniyan')],
             next='<b>30 din complete</b> 🎉 Kal Din 31'))

if __name__ == '__main__':
    sb.DAYS = D
    sb.build()
