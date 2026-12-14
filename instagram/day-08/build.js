// Builds the Day 8 carousel (1080 x 1350 PNGs) from HTML + hand-drawn SVG.
// Run from this folder: node build.js
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const FONTS = path.resolve(__dirname, '../node_modules/@fontsource');
const C = {
  cream: '#FBF5EC', terra: '#C8553D', sage: '#DDE5CF', sageDark: '#7E9B5F', blush: '#F7DCD3',
  ink: '#2A2420', blue: '#4C8BBF', blueLight: '#DCEBF7', mustard: '#E9B44C',
  skinMom: '#C98C62', skinKid: '#D9A06F', hair: '#2A1A12', wood: '#E3B98A', woodDark: '#D29E6A',
};

// ---------- SVG pieces ----------
const leaves = (x, y, s = 1, flip = false) => `
<g transform="translate(${x},${y}) scale(${flip ? -s : s},${s})" fill="${C.sageDark}" opacity="0.85">
  <path d="M0 0 C60 20 120 60 170 130" stroke="#6E8A50" stroke-width="5" fill="none"/>
  ${[[30, 12, -30], [70, 35, -20], [105, 65, -10], [135, 98, 0], [55, 20, 60], [95, 48, 70], [128, 82, 80]]
    .map(([lx, ly, r]) => `<ellipse cx="${lx}" cy="${ly}" rx="34" ry="13" transform="rotate(${r} ${lx} ${ly})"/>`).join('')}
</g>`;

function face(cx, cy, r, { mouth = 'smile', look = 0, kid = false } = {}) {
  const ex = r * 0.36, ey = cy - r * 0.02, er = r * (kid ? 0.15 : 0.12);
  const eyes = [-1, 1].map(s => `
    <ellipse cx="${cx + s * ex + look}" cy="${ey}" rx="${er * 0.85}" ry="${er}" fill="#2A1A12"/>
    <circle cx="${cx + s * ex + look + er * 0.3}" cy="${ey - er * 0.35}" r="${er * 0.32}" fill="#fff"/>`).join('');
  const cheeks = [-1, 1].map(s => `<ellipse cx="${cx + s * r * 0.56}" cy="${cy + r * 0.28}" rx="${r * 0.17}" ry="${r * 0.11}" fill="#F08A8A" opacity="0.55"/>`).join('');
  const my = cy + r * 0.42;
  const m = mouth === 'open'
    ? `<path d="M${cx - r * 0.2} ${my - r * 0.04} Q${cx} ${my + r * 0.34} ${cx + r * 0.2} ${my - r * 0.04} Z" fill="#7A1F2B"/><ellipse cx="${cx}" cy="${my + r * 0.12}" rx="${r * 0.09}" ry="${r * 0.05}" fill="#FF8C98"/>`
    : mouth === 'o'
      ? `<ellipse cx="${cx}" cy="${my + r * 0.04}" rx="${r * 0.1}" ry="${r * 0.13}" fill="#7A1F2B"/>`
      : `<path d="M${cx - r * 0.22} ${my - r * 0.02} Q${cx} ${my + r * 0.2} ${cx + r * 0.22} ${my - r * 0.02}" stroke="#7A1F2B" stroke-width="${r * 0.07}" fill="none" stroke-linecap="round"/>`;
  return eyes + cheeks + m;
}

function mom(cx, cy, { mouth = 'smile', arm = 'rest', look = 4 } = {}) {
  const r = 84;
  const armPath = arm === 'point'
    ? `<path d="M${cx + 95} ${cy + 150} Q${cx + 190} ${cy + 170} ${cx + 235} ${cy + 150}" stroke="${C.terra}" stroke-width="48" stroke-linecap="round" fill="none"/><circle cx="${cx + 250}" cy="${cy + 145}" r="26" fill="${C.skinMom}"/>`
    : `<path d="M${cx + 95} ${cy + 160} Q${cx + 140} ${cy + 230} ${cx + 175} ${cy + 255}" stroke="${C.terra}" stroke-width="48" stroke-linecap="round" fill="none"/><circle cx="${cx + 185}" cy="${cy + 262}" r="26" fill="${C.skinMom}"/>`;
  return `
  <g>
    <path d="M${cx - 130} ${cy + 330} Q${cx - 135} ${cy + 120} ${cx} ${cy + 112} Q${cx + 135} ${cy + 120} ${cx + 130} ${cy + 330} Z" fill="${C.terra}"/>
    ${[[-60, 200], [0, 240], [60, 200], [-30, 290], [30, 290]].map(([dx, dy]) => `<circle cx="${cx + dx}" cy="${cy + dy}" r="7" fill="#F3C9A8" opacity="0.8"/>`).join('')}
    <path d="M${cx - 34} ${cy + 112} Q${cx} ${cy + 150} ${cx + 34} ${cy + 112}" fill="${C.skinMom}"/>
    <rect x="${cx - 22}" y="${cy + 70}" width="44" height="46" fill="${C.skinMom}"/>
    ${armPath}
    <circle cx="${cx}" cy="${cy - 92}" r="44" fill="${C.hair}"/>
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="${C.skinMom}"/>
    <path d="M${cx - r - 4} ${cy + 6} Q${cx - r} ${cy - r - 14} ${cx} ${cy - r - 8} Q${cx + r} ${cy - r - 14} ${cx + r + 4} ${cy + 6} Q${cx + r * 0.6} ${cy - r * 0.62} ${cx + 10} ${cy - r * 0.55} Q${cx - r * 0.6} ${cy - r * 0.55} ${cx - r - 4} ${cy + 6} Z" fill="${C.hair}"/>
    ${[-1, 1].map(s => `<circle cx="${cx + s * (r - 2)}" cy="${cy + 14}" r="14" fill="${C.skinMom}"/><circle cx="${cx + s * (r - 2)}" cy="${cy + 36}" r="7" fill="${C.mustard}"/>`).join('')}
    <circle cx="${cx + look}" cy="${cy - r * 0.32}" r="5" fill="${C.terra}"/>
    ${face(cx, cy, r, { mouth, look })}
  </g>`;
}

function kid(cx, cy, { mouth = 'smile', look = -4, arms = 'table' } = {}) {
  const r = 74;
  const stripes = [0, 1, 2, 3, 4].map(i => `<rect x="${cx - 95}" y="${cy + 112 + i * 34}" width="190" height="16" fill="${C.sageDark}" opacity="0.55"/>`).join('');
  const armSvg = arms === 'up'
    ? [-1, 1].map(s => `<path d="M${cx + s * 80} ${cy + 140} Q${cx + s * 130} ${cy + 90} ${cx + s * 128} ${cy + 40}" stroke="#F4F1E6" stroke-width="40" stroke-linecap="round" fill="none"/><circle cx="${cx + s * 128}" cy="${cy + 32}" r="22" fill="${C.skinKid}"/>`).join('')
    : [-1, 1].map(s => `<path d="M${cx + s * 85} ${cy + 140} Q${cx + s * 100} ${cy + 220} ${cx + s * 60} ${cy + 250}" stroke="#F4F1E6" stroke-width="40" stroke-linecap="round" fill="none"/><circle cx="${cx + s * 55}" cy="${cy + 254}" r="22" fill="${C.skinKid}"/>`).join('');
  return `
  <g>
    <defs><clipPath id="kb${cx}"><rect x="${cx - 100}" y="${cy + 95}" width="200" height="200" rx="80"/></clipPath></defs>
    <rect x="${cx - 100}" y="${cy + 95}" width="200" height="200" rx="80" fill="#F4F1E6"/>
    <g clip-path="url(#kb${cx})">${stripes}</g>
    ${armSvg}
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="${C.skinKid}"/>
    ${[[-60, -40, 30], [-30, -68, 32], [8, -76, 33], [44, -62, 31], [66, -32, 27], [-70, -8, 20], [72, -4, 18]]
      .map(([dx, dy, rr]) => `<circle cx="${cx + dx}" cy="${cy + dy}" r="${rr}" fill="#4A2A1A"/>`).join('')}
    ${[-1, 1].map(s => `<circle cx="${cx + s * (r - 2)}" cy="${cy + 14}" r="13" fill="${C.skinKid}"/>`).join('')}
    ${face(cx, cy + 6, r * 0.95, { mouth, look, kid: true })}
  </g>`;
}

const steam = (x, y, s = 1, color = C.terra) => `<g transform="translate(${x},${y}) scale(${s})" stroke="${color}" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.85">
  ${[-28, 0, 28].map(dx => `<path d="M${dx} 0 q-14 -22 0 -44 q14 -22 0 -44"/>`).join('')}</g>`;

function dalBowl(x, y, s = 1, withSteam = true) {
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${withSteam ? steam(0, -40, 1) : ''}
    <ellipse cx="0" cy="0" rx="92" ry="26" fill="#B9BEC4"/>
    <path d="M-92 0 Q-86 70 0 74 Q86 70 92 0 Z" fill="#CFD4D9"/>
    <ellipse cx="0" cy="2" rx="80" ry="19" fill="${C.mustard}"/>
    <circle cx="-25" cy="0" r="5" fill="#C77B2E"/><circle cx="18" cy="5" r="4" fill="#3E7D3A"/><circle cx="35" cy="-3" r="4" fill="#C77B2E"/>
  </g>`;
}
function roti(x, y, s = 1) {
  return `<g transform="translate(${x},${y}) scale(${s})">
    <ellipse cx="0" cy="16" rx="115" ry="34" fill="#fff" stroke="#E6DCCB" stroke-width="4"/>
    ${[10, 0, -10].map(o => `<ellipse cx="0" cy="${o}" rx="88" ry="26" fill="#E7B877" stroke="#D49A55" stroke-width="3"/>`).join('')}
    ${[[-40, -12], [-5, -16], [30, -8], [55, -14], [-60, -6], [10, -4]].map(([a, b]) => `<ellipse cx="${a}" cy="${b}" rx="9" ry="4" fill="#A8692E" opacity="0.7"/>`).join('')}
  </g>`;
}
function waterGlass(x, y, s = 1) {
  return `<g transform="translate(${x},${y}) scale(${s})">
    <path d="M-48 -120 L48 -120 L38 40 Q0 52 -38 40 Z" fill="${C.blueLight}" stroke="#9CC3E2" stroke-width="5"/>
    <path d="M-44 -70 L44 -70 L38 40 Q0 52 -38 40 Z" fill="#A9D3F2" opacity="0.8"/>
    <rect x="-28" y="-62" width="30" height="30" rx="6" fill="#fff" opacity="0.85" transform="rotate(-12 -13 -47)"/>
    <rect x="4" y="-40" width="28" height="28" rx="6" fill="#fff" opacity="0.85" transform="rotate(10 18 -26)"/>
    <g stroke="${C.blue}" stroke-width="6" stroke-linecap="round" transform="translate(70,-120)">
      <line x1="0" y1="-26" x2="0" y2="26"/><line x1="-22" y1="-13" x2="22" y2="13"/><line x1="-22" y1="13" x2="22" y2="-13"/>
    </g>
  </g>`;
}
const table = (y, w = 900) => `<rect x="${540 - w / 2}" y="${y}" width="${w}" height="56" rx="28" fill="${C.wood}"/><rect x="${540 - w / 2 + 30}" y="${y + 40}" width="${w - 60}" height="400" fill="${C.woodDark}" opacity="0.55"/>`;

function dinnerScene(y0 = 0, { momMouth = 'open', kidMouth = 'smile', momArm = 'point' } = {}) {
  return `<g transform="translate(0,${y0})">
    ${mom(300, 150, { mouth: momMouth, arm: momArm })}
    ${kid(790, 205, { mouth: kidMouth })}
    ${table(450)}
    ${roti(430, 452, 0.85)}
    ${dalBowl(600, 440, 0.9)}
    ${waterGlass(930, 455, 0.8)}
  </g>`;
}

// ---------- slide frame ----------
const xIcon = `<svg viewBox="0 0 60 60" width="64" height="64"><circle cx="30" cy="30" r="30" fill="#F2B8AC"/><path d="M19 19 L41 41 M41 19 L19 41" stroke="${C.terra}" stroke-width="8" stroke-linecap="round"/></svg>`;
const okIcon = `<svg viewBox="0 0 60 60" width="64" height="64"><circle cx="30" cy="30" r="30" fill="${C.sageDark}"/><path d="M16 31 L26 41 L45 20" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>`;
const heart = `<svg viewBox="0 0 40 36" width="46" height="42"><path d="M20 34 C-6 16 4 -4 20 8 C36 -4 46 16 20 34 Z" fill="${C.terra}"/></svg>`;

function slide(n, inner, { leavesOn = true } = {}) {
  return `<section class="slide" id="s${n}">
    ${leavesOn ? `<svg class="deco" width="1080" height="1350">${leaves(-10, -10, 1.1)}${leaves(1090, 1360, 1.0, false).replace('scale(1,1)', 'scale(-1,-1)')}</svg>` : ''}
    <div class="badge">DIN 8 / 100</div>
    ${inner}
    <div class="foot">Speech therapist ki taraf se ♥</div>
  </section>`;
}

const slides = [
  // 1. Hook cover
  slide(1, `
    <div class="cover-top">
      <h1 class="h-cover">Dinner pe<br><span class="brush">ye game</span></h1>
      <div class="pill sage big-pill"><span class="hand">khelo:</span> Garam ya thanda?</div>
    </div>
    <svg class="art" viewBox="0 0 1080 800" width="1080" height="800" style="position:absolute;bottom:0;left:0">${dinnerScene(150)}
      ${steam(250, 120, 0, C.terra)}
    </svg>
    <div class="swipe hand">swipe karo →</div>`),

  // 2. The game
  slide(2, `
    <div class="notes">
      <div class="notes-bar"><span class="notes-back">‹ Notes</span><span class="notes-icons">↶ ↷ ⋯</span></div>
      <div class="notes-body">
        <div class="notes-title">Din 8.</div>
        <div class="notes-text">Dinner pe ek chhota game khelo:</div>
        <div class="notes-quote">“Kya ye garam hai<br>ya thanda?”</div>
      </div>
    </div>
    <svg viewBox="0 0 1080 640" width="1080" height="640" style="position:absolute;top:640px;left:0">
      <circle cx="330" cy="300" r="210" fill="${C.blush}"/>
      <circle cx="750" cy="300" r="210" fill="${C.blueLight}"/>
      ${dalBowl(330, 330, 1.4)}
      ${waterGlass(740, 380, 1.3)}
      <text x="330" y="590" class="svg-label" fill="${C.terra}">GARAM</text>
      <text x="750" y="590" class="svg-label" fill="${C.blue}">THANDA</text>
    </svg>`),

  // 3. Step 1
  slide(3, `
    <h2 class="h-step"><span class="num">1.</span> Chhuo aur bolo</h2>
    <p class="lead">Roti ya dal pe haath rakho aur bolo:</p>
    <div class="pill sage say">${okIcon}<span>“Garam!”</span></div>
    <svg viewBox="0 0 1080 640" width="1080" height="640" style="position:absolute;top:560px;left:0">
      ${table(400, 980)}
      ${roti(380, 400, 1.25)}
      ${dalBowl(720, 388, 1.25)}
      <path d="M-40 150 Q180 150 300 250" stroke="${C.terra}" stroke-width="58" stroke-linecap="round" fill="none"/>
      <ellipse cx="335" cy="272" rx="46" ry="30" fill="${C.skinMom}" transform="rotate(25 335 272)"/>
      ${[0, 1, 2, 3].map(i => `<rect x="${348 + i * 4}" y="${262 + i * 14}" width="58" height="13" rx="6.5" fill="${C.skinMom}" transform="rotate(25 335 272)"/>`).join('')}
      <path d="M300 330 l0 30 M330 335 l0 30 M360 330 l0 30" stroke="${C.terra}" stroke-width="5" stroke-linecap="round" opacity="0.5"/>
      <g font-family="Caveat" font-weight="700" font-size="60" fill="${C.terra}"><text x="470" y="200">garam!</text></g>
    </svg>
    <div class="note-bubble hand">Haath upar se dikhao — bachche ka haath sirf halki garam roti tak.</div>`),

  // 4. Step 2
  slide(4, `
    <h2 class="h-step"><span class="num">2.</span> Choice wala sawaal</h2>
    <p class="lead">Phir bachche se poocho:</p>
    <div class="pill blush say">${xIcon}<span>“Bolo garam! Bolo!”</span></div>
    <div class="pill sage say">${okIcon}<span>“Ye garam hai<br>ya thanda?”</span></div>
    <svg viewBox="0 0 1080 560" width="1080" height="560" style="position:absolute;bottom:0;left:0">
      ${mom(290, 170, { mouth: 'open', arm: 'rest' })}
      ${kid(760, 215, { mouth: 'smile', look: -6 })}
      <g transform="translate(870,60)"><path d="M-70 -50 h140 a30 30 0 0 1 30 30 v60 a30 30 0 0 1 -30 30 h-80 l-30 30 v-30 h-30 a30 30 0 0 1 -30 -30 v-60 a30 30 0 0 1 30 -30z" fill="#fff" stroke="${C.sageDark}" stroke-width="5"/><text x="0" y="22" text-anchor="middle" font-family="Fraunces" font-weight="700" font-size="64" fill="${C.sageDark}">?</text></g>
    </svg>
    <div class="side-note hand">Do options =<br>jawab dena<br>aasaan</div>`),

  // 5. Step 3
  slide(5, `
    <h2 class="h-step"><span class="num">3.</span> Jo bole, dohrao</h2>
    <p class="lead">Bachcha bole <b>“Gaa!”</b> ya <b>“Thanda”</b> — jo bhi bole, usko dohrao:</p>
    <div class="pill blush say">${xIcon}<span>“Galat! Theek se bolo.”</span></div>
    <div class="pill sage say">${okIcon}<span>“Haan, garam hai!”</span></div>
    <svg viewBox="0 0 1080 520" width="1080" height="520" style="position:absolute;bottom:0;left:0">
      ${kid(330, 190, { mouth: 'open', arms: 'up' })}
      <g transform="translate(330,40)"><rect x="-90" y="-46" width="180" height="80" rx="40" fill="#fff" stroke="${C.terra}" stroke-width="5"/><text x="0" y="12" text-anchor="middle" font-family="Caveat" font-weight="700" font-size="52" fill="${C.terra}">Gaa!</text></g>
      ${mom(760, 175, { mouth: 'open', arm: 'rest', look: -6 })}
      <g transform="translate(760,30)"><rect x="-150" y="-46" width="300" height="80" rx="40" fill="${C.sage}"/><text x="0" y="12" text-anchor="middle" font-family="Caveat" font-weight="700" font-size="50" fill="${C.ink}">Haan, garam hai!</text></g>
    </svg>`),

  // 6. Why it works
  slide(6, `
    <h2 class="h-step center">Kyun kaam karta hai?</h2>
    <div class="big-quote">Isse naye words seekhne ka mauka milta hai — <span class="hl">bina pressure ke.</span></div>
    <div class="cards">
      <div class="card"><div class="card-n">1</div><b>Asli cheez, asli word</b><span>Garam roti chhoo kar “garam” yaad rehta hai.</span></div>
      <div class="card"><div class="card-n">2</div><b>Do options, aasaan jawab</b><span>Sawaal mein hi jawab chhupa hai.</span></div>
      <div class="card"><div class="card-n">3</div><b>Dohrana = seekhna</b><span>Baar baar sunkar bachcha khud bolta hai.</span></div>
    </div>
    <div class="tip hand">${heart} Aage try karo: thanda paani, garam chai, thandi ice cream!</div>`),

  // 7. CTA
  slide(7, `
    <h1 class="h-cover cta">Aaj raat<br><span class="brush">try karo!</span></h1>
    <div class="cta-box">
      <svg viewBox="0 0 80 70" width="88" height="78"><path d="M10 5 h60 a8 8 0 0 1 8 8 v34 a8 8 0 0 1 -8 8 h-38 l-16 14 v-14 h-6 a8 8 0 0 1 -8 -8 v-34 a8 8 0 0 1 8 -8z" fill="${C.terra}"/><circle cx="26" cy="30" r="4.5" fill="#fff"/><circle cx="40" cy="30" r="4.5" fill="#fff"/><circle cx="54" cy="30" r="4.5" fill="#fff"/></svg>
      <div>Comment mein batao<br><b>bachche ne kya bola?</b></div>
    </div>
    <div class="cta-box sagebox">
      <svg viewBox="0 0 60 70" width="70" height="80"><path d="M8 4 h44 v62 l-22 -16 l-22 16z" fill="${C.sageDark}"/></svg>
      <div><b>Save karo</b> — dinner pe kaam aayega</div>
    </div>
    <div class="tomorrow">
      <div class="hand tm-small">Kal Din 9 mein ek aur playtime idea…</div>
      <div class="follow">Follow karo</div>
    </div>
    <svg viewBox="0 0 1080 400" width="1080" height="400" style="position:absolute;bottom:0;left:0">
      ${kid(880, 150, { mouth: 'open', arms: 'up' })}
      ${table(330, 1100)}
    </svg>`),
];

const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Fraunces;font-weight:600;src:url('file://${FONTS}/fraunces/files/fraunces-latin-600-normal.woff2')}
@font-face{font-family:Fraunces;font-weight:700;src:url('file://${FONTS}/fraunces/files/fraunces-latin-700-normal.woff2')}
@font-face{font-family:Caveat;font-weight:700;src:url('file://${FONTS}/caveat/files/caveat-latin-700-normal.woff2')}
@font-face{font-family:Nunito;font-weight:600;src:url('file://${FONTS}/nunito/files/nunito-latin-600-normal.woff2')}
@font-face{font-family:Nunito;font-weight:800;src:url('file://${FONTS}/nunito/files/nunito-latin-800-normal.woff2')}
body{margin:0;background:#888}
.slide{position:relative;width:1080px;height:1350px;background:${C.cream};overflow:hidden;font-family:Nunito;color:${C.ink};margin-bottom:20px}
.deco{position:absolute;left:0;top:0}
.badge{position:absolute;top:70px;left:50%;transform:translateX(-50%);background:${C.sage};color:#46602F;font:800 30px Nunito;letter-spacing:4px;padding:12px 34px;border-radius:40px}
.foot{position:absolute;bottom:26px;left:0;right:0;text-align:center;font:700 34px Caveat;color:#8A7A6A;z-index:5}
.hand{font-family:Caveat;font-weight:700}
.h-cover{position:absolute;top:150px;left:0;right:0;text-align:center;font:700 132px/1.05 Fraunces;margin:0}
.brush{display:inline-block;color:${C.terra};background:${C.blush};padding:0 30px;border-radius:24px 60px 30px 50px;transform:rotate(-1.5deg)}
.cover-top .big-pill{position:absolute;top:470px;left:50%;transform:translateX(-50%);font:700 56px Fraunces;white-space:nowrap}
.pill{border-radius:48px;padding:18px 40px}
.sage{background:${C.sage}} .blush{background:${C.blush}}
.big-pill .hand{font-size:58px;color:${C.sageDark};margin-right:10px}
.swipe{position:absolute;right:120px;top:600px;font-size:46px;color:${C.terra};transform:rotate(-4deg)}
.notes{position:absolute;top:170px;left:90px;width:900px;background:#fff;border-radius:18px;box-shadow:0 10px 40px rgba(80,50,20,.15);overflow:hidden}
.notes-bar{display:flex;justify-content:space-between;padding:26px 36px 8px;color:#D9A400;font:600 40px Nunito}
.notes-body{padding:16px 50px 50px}
.notes-title{font:800 60px Nunito;margin-bottom:6px}
.notes-text{font:600 48px/1.3 Nunito}
.notes-quote{margin-top:24px;font:700 76px/1.15 Fraunces;color:${C.terra}}
.svg-label{font:800 54px Nunito;letter-spacing:5px;text-anchor:middle}
.h-step{position:absolute;top:150px;left:90px;right:110px;margin:0;font:700 68px/1.1 Fraunces;white-space:nowrap;background:${C.sage};border-radius:60px;padding:18px 40px;text-align:center}
.h-step.center{text-align:center}
.num{color:${C.terra}}
.lead{position:absolute;top:300px;left:110px;right:130px;font:600 46px/1.3 Nunito;text-align:center;margin:0}
.say{display:flex;align-items:center;gap:30px;font:700 54px/1.15 Fraunces;margin:0 120px 0 90px}
#s3 .say{position:absolute;top:420px;left:0;right:0;justify-content:center;margin:0 auto;width:fit-content}
#s4 .say:nth-of-type(1),#s5 .say:nth-of-type(1){}
#s4 .pill.blush{position:absolute;top:400px;left:0;right:0}
#s4 .pill.sage.say{position:absolute;top:530px;left:0;right:0}
#s5 .lead{top:290px}
#s5 .pill.blush{position:absolute;top:470px;left:0;right:0}
#s5 .pill.sage.say{position:absolute;top:600px;left:0;right:0}
.note-bubble{position:absolute;bottom:80px;z-index:4;left:110px;right:130px;background:#fff;border:4px dashed ${C.terra};border-radius:40px;padding:20px 34px;font-size:46px;text-align:center;color:${C.terra}}
.side-note{position:absolute;bottom:430px;left:470px;font-size:44px;color:${C.sageDark};text-align:center;transform:rotate(-5deg)}
.big-quote{position:absolute;top:285px;left:110px;right:130px;font:700 62px/1.25 Fraunces;text-align:center}
.hl{color:${C.terra}}
.cards{position:absolute;top:570px;left:90px;right:110px;display:flex;flex-direction:column;gap:24px}
.card{background:#fff;border-radius:36px;padding:24px 34px 24px 130px;position:relative;box-shadow:0 6px 24px rgba(80,50,20,.08);font:600 36px/1.3 Nunito}
.card b{display:block;font:700 44px Fraunces;margin-bottom:4px}
.card-n{position:absolute;left:30px;top:50%;transform:translateY(-50%);width:74px;height:74px;border-radius:50%;background:${C.blush};color:${C.terra};font:700 48px/74px Fraunces;text-align:center}
.tip{position:absolute;bottom:80px;left:110px;right:130px;font-size:46px;text-align:center;color:${C.ink};display:flex;align-items:center;justify-content:center;gap:16px}
.h-cover.cta{top:150px}
.cta-box{position:absolute;left:90px;right:110px;display:flex;align-items:center;gap:34px;background:${C.blush};border-radius:44px;padding:26px 40px;font:600 46px/1.25 Nunito}
.cta-box b{font-weight:800}
#s7 .cta-box{top:470px} #s7 .cta-box.sagebox{top:680px;background:${C.sage}}
.tomorrow{position:absolute;top:860px;left:90px;width:560px}
.tm-small{font-size:54px;line-height:1.1}
.follow{display:inline-block;margin-top:20px;background:${C.terra};color:#fff;font:800 50px Nunito;padding:18px 52px;border-radius:50px}
</style></head><body>${slides.join('\n')}</body></html>`;

(async () => {
  const out = path.join(__dirname, 'slides');
  fs.mkdirSync(out, { recursive: true });
  const file = path.join(__dirname, 'slides.html');
  fs.writeFileSync(file, html);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  await page.goto('file://' + file);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  for (let i = 1; i <= slides.length; i++) {
    await page.locator('#s' + i).screenshot({ path: path.join(out, `day08-slide-${i}.png`) });
  }
  await browser.close();
  console.log('done', slides.length);
})();
