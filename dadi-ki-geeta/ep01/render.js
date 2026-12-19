// Dadi Ki Geeta - Episode 1 renderer (glossy chibi "3D-look" style, segment-card show format).
// window.TL (timeline.json) must be set, then call renderFrame(t).
const f = n => (+n).toFixed(1);
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
const back = k => { k = clamp(k); const c = 1.70158; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const mixPt = (p, q, k) => [lerp(p[0], q[0], k), lerp(p[1], q[1], k)];
const P = pts => pts.map(p => f(p[0]) + ',' + f(p[1])).join(' ');

// ---------- materials ----------
const MAT = {
  skinG: ['#ffd8b5', '#eeb184', '#c07b4e'], skinD: ['#f6caa4', '#dba07a', '#a8693f'],
  kurta: ['#a6dcff', '#3a8ee6', '#1d5aa8'], kurtaY: ['#fff0a6', '#f7bd2c', '#c7820f'],
  paj: ['#ffffff', '#eef1f6', '#b3bdca'], hair: ['#5c5c68', '#1f1f26', '#08080b'], hairG: ['#ffffff', '#dadde3', '#9aa0aa'],
  saree: ['#ef7aa0', '#a8204f', '#5c0d2a'], gold: ['#fff3b0', '#e8b53a', '#9f6c14'], blouse: ['#ffe08a', '#eaa522', '#a66a0e'],
  parrot: ['#b6f27e', '#3fb04a', '#1d6a2a'], wood: ['#e0ac76', '#a8693a', '#6a3d1c'], clay: ['#f4a27a', '#cf6a3d', '#8a3a1c'],
  steel: ['#ffffff', '#c9d2d9', '#7f8c96'], iris: ['#a8743f', '#4a2a12', '#1a0c05'], leaf: ['#9be27a', '#3d9a3a', '#1d5a1e'],
  wall: ['#ffd7c2', '#f6b394', '#d98a6a'],
};
const C = k => MAT[k][1], D = k => MAT[k][2], L = k => MAT[k][0];
const g = k => `url(#m_${k})`;
function defs() {
  let s = '<defs>';
  for (const [k, [a, b, c]] of Object.entries(MAT))
    s += `<radialGradient id="m_${k}" cx="36%" cy="30%" r="78%"><stop offset="0" stop-color="${a}"/><stop offset=".5" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></radialGradient>`;
  s += `<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="9" stdDeviation="8" flood-color="#2b1a40" flood-opacity=".3"/></filter>
   <filter id="blur6"><feGaussianBlur stdDeviation="6"/></filter>
   <radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#fff6c0" stop-opacity=".95"/><stop offset="1" stop-color="#ffcf5a" stop-opacity="0"/></radialGradient>
   <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cc8ff"/><stop offset="1" stop-color="#d9f1ff"/></linearGradient>
   <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#140f3a"/><stop offset="1" stop-color="#4a2a7a"/></linearGradient>
   <linearGradient id="lab" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6f6ff"/><stop offset="1" stop-color="#bfe3fb"/></linearGradient>
   <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9dcc8"/><stop offset="1" stop-color="#c9b59a"/></linearGradient>
   <linearGradient id="page" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff9ea"/><stop offset=".85" stop-color="#f6e7c4"/><stop offset="1" stop-color="#dcc597"/></linearGradient>
   <linearGradient id="page2" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#fff9ea"/><stop offset=".85" stop-color="#f6e7c4"/><stop offset="1" stop-color="#dcc597"/></linearGradient>
   <linearGradient id="recapbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb08a"/><stop offset="1" stop-color="#ff6f9c"/></linearGradient>
  </defs>`;
  return s;
}
// glossy sphere / capsule helpers
const sph = (x, y, r, m) => `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" fill="${g(m)}"/>`;
const shine = (x, y, rx, ry, a = .45) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rx)}" ry="${f(ry)}" fill="#fff" opacity="${a}"/>`;
function cap(a, b, w, m) { // capsule limb segment
  return `<polyline points="${P([a, b])}" stroke="${D(m)}" stroke-width="${w + 3}" stroke-linecap="round" fill="none"/>
   <polyline points="${P([a, b])}" stroke="${C(m)}" stroke-width="${w}" stroke-linecap="round" fill="none"/>
   <polyline points="${P([[a[0] - w * .18, a[1] - w * .18], [b[0] - w * .18, b[1] - w * .18]])}" stroke="${L(m)}" stroke-width="${w * .3}" stroke-linecap="round" fill="none" opacity=".7"/>`;
}
function flame(x, y, s, t, seed = 0) {
  const k = 1 + 0.12 * Math.sin(t * 17 + seed) + 0.06 * Math.sin(t * 29 + seed * 2), w = Math.sin(t * 11 + seed) * 2;
  return `<g transform="translate(${f(x)},${f(y)}) scale(${f(s)},${(s * k).toFixed(3)})">
   <circle cy="-14" r="28" fill="url(#glow)"/>
   <path d="M0,0 C-14,-4 -13,-22 ${f(-3 + w)},-38 C-2,-26 4,-26 3,-20 C9,-24 13,-10 0,0Z" fill="#ff8a1e"/>
   <path d="M0,-2 C-6,-4 -6,-14 ${f(w * .6)},-22 C3,-14 6,-8 0,-2Z" fill="#fff07a"/></g>`;
}
function diya(x, y, s, t) {
  return `<g transform="translate(${f(x)},${f(y)}) scale(${s})"><path d="M-24,-6 Q0,18 24,-6 Z" fill="${g('clay')}"/><ellipse cx="0" cy="-6" rx="24" ry="5" fill="${D('clay')}"/>${flame(15, -7, .5, t, 3)}</g>`;
}
function sparkle(x, y, s, a) {
  return `<path transform="translate(${f(x)},${f(y)}) scale(${s.toFixed(2)})" opacity="${a.toFixed(2)}" d="M0,-10 Q1.5,-1.5 10,0 Q1.5,1.5 0,10 Q-1.5,1.5 -10,0 Q-1.5,-1.5 0,-10Z" fill="#fff8c4"/>`;
}

// ---------- GOLU (chibi) ----------
const GA = {
  rest: {L: [[-46, -86], [-46, -58]], R: [[46, -86], [46, -58]]},
  rub: {L: [[-56, -126], [-22, -168]], R: [[56, -126], [22, -168]]},
  reach: {L: [[-46, -86], [-46, -58]], R: [[80, -108], [118, -100]]},
  eat: {L: [[-42, -80], [-22, -60]], R: [[54, -102], [16, -146]]},
  lap: {L: [[-48, -84], [-30, -58]], R: [[48, -84], [30, -58]]},
  cross: {L: [[-40, -98], [22, -96]], R: [[40, -98], [-22, -94]]},
  wave: {L: [[-46, -86], [-46, -58]], R: [[66, -140], [72, -190]]},
  namaste: {L: [[-34, -104], [-4, -138]], R: [[34, -104], [4, -138]]},
  think: {L: [[-46, -86], [-46, -58]], R: [[44, -100], [16, -140]]},
};
const pose = (a, b, k) => ({L: [mixPt(a.L[0], b.L[0], k), mixPt(a.L[1], b.L[1], k)], R: [mixPt(a.R[0], b.R[0], k), mixPt(a.R[1], b.R[1], k)]});

function golu(x, y, s, o) {
  const m = o.mouth || 0, look = o.look || [0, 0], arms = o.arms || GA.rest, km = o.clean ? 'kurtaY' : 'kurta';
  const dy = o.sit ? 22 : 0, hy = -178 + dy, R = 60;
  let legs = o.sit
    ? `<ellipse cx="0" cy="-20" rx="64" ry="25" fill="${g('paj')}"/>${sph(-46, -9, 12, 'skinG')}${sph(46, -9, 12, 'skinG')}`
    : `${cap([-16, -44], [-16, -14], 22, 'paj')}${cap([16, -44], [16, -14], 22, 'paj')}<ellipse cx="-18" cy="-5" rx="16" ry="8" fill="${g('wood')}"/><ellipse cx="18" cy="-5" rx="16" ry="8" fill="${g('wood')}"/>`;
  // eyes
  let eyes = '';
  for (const sx of [-22, 22]) {
    const ey = hy + 6;
    if (o.blink) { eyes += `<path d="M${sx - 12},${ey} Q${sx},${ey + 8} ${sx + 12},${ey}" stroke="#2b1a10" stroke-width="3.5" fill="none" stroke-linecap="round"/>`; continue; }
    const ry = o.mood === 'wow' ? 18 : 16;
    eyes += `<ellipse cx="${sx}" cy="${ey}" rx="13" ry="${ry}" fill="#fff"/><ellipse cx="${sx}" cy="${ey + 3}" rx="13" ry="${ry - 3}" fill="#e6ecf4" opacity=".6"/>
      <circle cx="${f(sx + look[0])}" cy="${f(ey + 2 + look[1])}" r="10" fill="${g('iris')}"/>
      <circle cx="${f(sx + look[0])}" cy="${f(ey + 2 + look[1])}" r="5" fill="#0d0603"/>
      <circle cx="${f(sx + look[0] + 4)}" cy="${f(ey - 3 + look[1])}" r="3.4" fill="#fff"/><circle cx="${f(sx + look[0] - 3)}" cy="${f(ey + 6 + look[1])}" r="1.6" fill="#fff"/>`;
    if (o.mood === 'sleepy') eyes += `<path d="M${sx - 14},${ey + 1} Q${sx},${ey - 20} ${sx + 14},${ey + 1}Z" fill="${C('skinG')}"/><path d="M${sx - 14},${ey + 1} L${sx + 14},${ey + 1}" stroke="#2b1a10" stroke-width="3" stroke-linecap="round"/>`;
  }
  const by = hy - 16;
  const brows = o.mood === 'pout' ? `<path d="M-34,${by - 4} L-12,${by + 3} M34,${by - 4} L12,${by + 3}" stroke="#1f1f26" stroke-width="4.5" stroke-linecap="round"/>`
    : o.mood === 'sad' ? `<path d="M-32,${by + 2} L-12,${by - 4} M32,${by + 2} L12,${by - 4}" stroke="#1f1f26" stroke-width="4.5" stroke-linecap="round"/>`
    : `<path d="M-32,${by} Q-22,${by - 7} -12,${by} M32,${by} Q22,${by - 7} 12,${by}" stroke="#1f1f26" stroke-width="4.5" fill="none" stroke-linecap="round"/>`;
  const my = hy + 33;
  let mouth;
  if (m > .12) mouth = `<ellipse cx="0" cy="${f(my + 2)}" rx="${f(8 + m * 3)}" ry="${f(3 + m * 9)}" fill="#6e1622"/><ellipse cx="0" cy="${f(my + 5 + m * 4)}" rx="${f(5 + m * 2)}" ry="${f(1.5 + m * 3)}" fill="#ff8a9a"/>`;
  else if (o.mood === 'pout') mouth = `<path d="M-8,${my + 4} Q0,${my - 3} 8,${my + 4}" stroke="#6e1622" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  else if (o.mood === 'sad') mouth = `<path d="M-7,${my + 3} Q0,${my} 7,${my + 3}" stroke="#6e1622" stroke-width="3.5" fill="none" stroke-linecap="round"/>`;
  else if (o.mood === 'wow') mouth = `<ellipse cx="0" cy="${my + 2}" rx="6" ry="7" fill="#6e1622"/>`;
  else mouth = `<path d="M-12,${my - 1} Q0,${my + 13} 12,${my - 1}Z" fill="#6e1622"/><path d="M-6,${my + 5} Q0,${my + 10} 6,${my + 5}" fill="#ff8a9a"/>`;
  const tilak = o.clean ? `<path d="M-6,${hy - 30} L-3,${hy - 12} L3,${hy - 12} L6,${hy - 30}" stroke="#ffcf3a" stroke-width="4.5" fill="none" stroke-linecap="round"/><path d="M0,${hy - 27} L0,${hy - 15}" stroke="#e0262b" stroke-width="3.5" stroke-linecap="round"/>` : '';
  const hair = `<path d="M${-R - 2},${hy + 2} C${-R - 6},${hy - 82} ${R + 6},${hy - 82} ${R + 2},${hy + 2} C${R - 6},${hy - 24} 30,${hy - 40} 12,${hy - 34} L4,${hy - 22} L-6,${hy - 36} L-18,${hy - 24} L-26,${hy - 38} C-44,${hy - 30} ${-R + 6},${hy - 18} ${-R - 2},${hy + 2}Z" fill="${g('hair')}"/>
     <path d="M-30,${hy - 52} Q0,${hy - 66} 30,${hy - 54}" stroke="#9aa6d6" stroke-width="5" fill="none" opacity=".5" stroke-linecap="round"/>
     ${o.clean ? '' : `<path d="M-2,${hy - 60} C-12,${hy - 86} 12,${hy - 92} 8,${hy - 72}" stroke="#1f1f26" stroke-width="7" fill="none" stroke-linecap="round"/>`}`;
  const arm = side => {
    const sh = side === 'L' ? [-36, -116 + dy] : [36, -116 + dy];
    const [e, h] = arms[side], E = [e[0], e[1] + dy], H = [h[0], h[1] + dy];
    return cap(sh, E, 20, km) + cap(E, H, 15, 'skinG') + sph(H[0], H[1], 10, 'skinG');
  };
  let spark = '';
  if (o.clean) for (let i = 0; i < 6; i++) { const a = .5 + .5 * Math.sin((o.t || 0) * 2.4 + i * 1.3); spark += sparkle(Math.cos(i * 1.9) * 82, hy - 20 + Math.sin(i * 2.7) * 66, .8 + .5 * a, a); }
  return `<g transform="translate(${f(x)},${f(y)}) scale(${s})">
   <ellipse cx="0" cy="2" rx="${o.sit ? 74 : 50}" ry="11" fill="#2b1a40" opacity=".18" filter="url(#blur6)"/>
   <g filter="url(#soft)">
    ${legs}
    <path d="M-38,${-118 + dy} Q0,${-130 + dy} 38,${-118 + dy} L50,${-36 + dy * .4} Q0,${-24 + dy * .4} -50,${-36 + dy * .4}Z" fill="${g(km)}"/>
    <path d="M-14,${-122 + dy} L0,${-100 + dy} L14,${-122 + dy}" stroke="${D(km)}" stroke-width="4" fill="none" stroke-linejoin="round"/>
    ${o.clean ? `<path d="M-50,${-40 + dy * .4} Q0,${-28 + dy * .4} 50,${-40 + dy * .4}" stroke="${g('gold')}" stroke-width="6" fill="none"/>` : ''}
    <g transform="rotate(${f(o.tilt || 0)} 0 ${hy + 50})">
      ${sph(-R + 2, hy + 6, 13, 'skinG')}${sph(R - 2, hy + 6, 13, 'skinG')}
      <circle cx="0" cy="${hy}" r="${R}" fill="${g('skinG')}"/>
      ${hair}
      <ellipse cx="-36" cy="${hy + 26}" rx="11" ry="7" fill="#ff7c8a" opacity=".45"/><ellipse cx="36" cy="${hy + 26}" rx="11" ry="7" fill="#ff7c8a" opacity=".45"/>
      ${eyes}${brows}
      <ellipse cx="0" cy="${hy + 20}" rx="5" ry="3.5" fill="${D('skinG')}" opacity=".6"/>
      ${mouth}${tilak}
    </g>
    ${arm('L')}${arm('R')}
   </g>${spark}</g>`;
}

// ---------- DADI (chibi) ----------
const DA = {
  rest: {L: [[-58, -138], [-52, -94]], R: [[58, -138], [52, -94]]},
  stop: {L: [[-58, -138], [-52, -94]], R: [[88, -172], [114, -210]]},
  point: {L: [[-58, -138], [-52, -94]], R: [[84, -168], [82, -222]]},
  explain: {L: [[-58, -138], [-52, -94]], R: [[86, -148], [114, -162]]},
  bless: {L: [[-58, -138], [-52, -94]], R: [[86, -166], [108, -198]]},
  lap: {L: [[-60, -136], [-28, -104]], R: [[60, -136], [28, -104]]},
  wave: {L: [[-58, -138], [-52, -94]], R: [[84, -176], [96, -228]]},
};
function dadi(x, y, s, o) {
  const m = o.mouth || 0, arms = o.arms || DA.rest, sit = !!o.sit, off = sit ? 40 : 0, hy = -262 + off, R = 54;
  const body = sit
    ? `<ellipse cx="0" cy="2" rx="140" ry="13" fill="#2b1a40" opacity=".18" filter="url(#blur6)"/>
       <path d="M-130,0 C-136,-58 -82,-94 -52,-104 L52,-104 C82,-94 136,-58 130,0 Q0,12 -130,0Z" fill="${g('saree')}"/>
       <path d="M-130,-2 Q0,10 130,-2" stroke="${g('gold')}" stroke-width="10" fill="none"/>
       <path d="M-50,${-200 + off} Q0,${-212 + off} 50,${-200 + off} L60,-98 L-60,-98Z" fill="${g('saree')}"/>
       <path d="M-46,${-196 + off} L58,-104" stroke="${D('saree')}" stroke-width="22"/><path d="M-46,${-196 + off} L58,-104" stroke="${g('gold')}" stroke-width="5" transform="translate(-8,6)"/>`
    : `<ellipse cx="0" cy="2" rx="96" ry="12" fill="#2b1a40" opacity=".18" filter="url(#blur6)"/>
       <path d="M-50,-200 Q0,-212 50,-200 C70,-120 82,-50 88,0 Q0,12 -88,0 C-82,-50 -70,-120 -50,-200Z" fill="${g('saree')}"/>
       <path d="M-88,-6 Q0,6 88,-6" stroke="${g('gold')}" stroke-width="12" fill="none"/>
       <path d="M-30,-160 Q-34,-80 -40,-14 M10,-150 Q12,-80 14,-12" stroke="${D('saree')}" stroke-width="3" opacity=".5" fill="none"/>
       <path d="M-46,-196 C-10,-150 40,-110 82,-50" stroke="${D('saree')}" stroke-width="24" fill="none"/>
       <path d="M-52,-188 C-16,-142 34,-102 76,-44" stroke="${g('gold')}" stroke-width="5" fill="none"/>`;
  const eyes = [-20, 20].map(sx => o.blink || o.happy
    ? `<path d="M${sx - 7},${hy + 4} Q${sx},${hy - 4} ${sx + 7},${hy + 4}" stroke="#2b1a10" stroke-width="3.5" fill="none" stroke-linecap="round"/>`
    : `<ellipse cx="${sx + (o.lookX || 0)}" cy="${hy + 2}" rx="5" ry="6.5" fill="#2b1a10"/><circle cx="${sx + (o.lookX || 0) + 2}" cy="${hy}" r="2" fill="#fff"/>`).join('');
  const my = hy + 28;
  const mouth = m > .12 ? `<ellipse cx="0" cy="${f(my + 1)}" rx="${f(7 + m * 3)}" ry="${f(2.5 + m * 7)}" fill="#6e1622"/>`
    : `<path d="M-11,${my - 2} Q0,${my + 9} 11,${my - 2}" stroke="#6e1622" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  const arm = side => {
    const sh = side === 'L' ? [-46, -190 + off] : [46, -190 + off];
    const [e, h] = arms[side], E = [e[0], e[1] + off], H = [h[0], h[1] + off], mid = mixPt(sh, E, .5);
    return cap(sh, mid, 20, 'blouse') + cap(mid, E, 15, 'skinD') + cap(E, H, 14, 'skinD') + sph(H[0], H[1], 10, 'skinD') +
      `<circle cx="${f(lerp(E[0], H[0], .78))}" cy="${f(lerp(E[1], H[1], .78))}" r="8" fill="none" stroke="#2fae5a" stroke-width="3"/><circle cx="${f(lerp(E[0], H[0], .68))}" cy="${f(lerp(E[1], H[1], .68))}" r="8" fill="none" stroke="${C('gold')}" stroke-width="3"/>`;
  };
  let gajra = '';
  for (let i = 0; i < 9; i++) { const a = Math.PI * (1.05 + i * .1); gajra += `<circle cx="${f(Math.cos(a) * 30)}" cy="${f(hy - 56 + Math.sin(a) * 30)}" r="5" fill="#fff"/>`; }
  const sx = o.flip ? -s : s;
  return `<g transform="translate(${f(x)},${f(y)}) scale(${sx},${s})"><g filter="url(#soft)">
    ${body}
    ${sph(0, hy - 58, 28, 'hairG')}${gajra}
    ${sph(-R + 2, hy + 8, 11, 'skinD')}${sph(R - 2, hy + 8, 11, 'skinD')}
    <circle cx="0" cy="${hy}" r="${R}" fill="${g('skinD')}"/>
    <path d="M${-R - 1},${hy + 4} C${-R - 4},${hy - 70} ${R + 4},${hy - 70} ${R + 1},${hy + 4} C${R - 8},${hy - 30} 12,${hy - 40} 0,${hy - 32} C-12,${hy - 40} ${-R + 8},${hy - 30} ${-R - 1},${hy + 4}Z" fill="${g('hairG')}"/>
    <path d="M0,${hy - 50} L0,${hy - 33}" stroke="#e0262b" stroke-width="3"/>
    <circle cx="0" cy="${hy - 20}" r="5.5" fill="#e0262b"/>
    <ellipse cx="-34" cy="${hy + 22}" rx="9" ry="6" fill="#ff7c8a" opacity=".35"/><ellipse cx="34" cy="${hy + 22}" rx="9" ry="6" fill="#ff7c8a" opacity=".35"/>
    ${eyes}
    <circle cx="-20" cy="${hy + 2}" r="15" fill="#dff3ff" fill-opacity=".25" stroke="${C('gold')}" stroke-width="3.5"/><circle cx="20" cy="${hy + 2}" r="15" fill="#dff3ff" fill-opacity=".25" stroke="${C('gold')}" stroke-width="3.5"/>
    <path d="M-26,${hy - 6} l7,-4 M14,${hy - 6} l7,-4" stroke="#fff" stroke-width="2.5" stroke-linecap="round" opacity=".8"/>
    <path d="M-5,${hy + 1} Q0,${hy - 3} 5,${hy + 1}" stroke="${C('gold')}" stroke-width="3" fill="none"/>
    <ellipse cx="0" cy="${hy + 17}" rx="5" ry="4" fill="${D('skinD')}" opacity=".6"/>
    ${mouth}
    ${sph(-R + 2, hy + 24, 5, 'gold')}${sph(R - 2, hy + 24, 5, 'gold')}
    ${arm('L')}${arm('R')}
  </g></g>`;
}

// ---------- MITHU ----------
function mithu(x, y, s, o) {
  const m = o.mouth || 0, flap = o.flap || 0;
  return `<g transform="translate(${f(x)},${f(y)}) scale(${s})" filter="url(#soft)">
    <path d="M-4,-24 C-14,14 -22,44 -26,70" stroke="#2fa0c8" stroke-width="9" stroke-linecap="round" fill="none"/>
    <path d="M4,-22 C0,16 -4,44 -4,72" stroke="#ff6f3c" stroke-width="7" stroke-linecap="round" fill="none"/>
    <ellipse cx="0" cy="-44" rx="23" ry="31" fill="${g('parrot')}" transform="rotate(-10 0 -44)"/>
    <ellipse cx="4" cy="-36" rx="12" ry="18" fill="#e9ff9a" opacity=".55"/>
    <g transform="rotate(${f(-8 - flap * 60)} -10 -60)"><path d="M-10,-62 C-38,-56 -40,-18 -22,-4 C-14,-26 -6,-42 -10,-62Z" fill="${g('parrot')}"/><path d="M-30,-20 l10,-6 M-32,-30 l12,-6" stroke="${D('parrot')}" stroke-width="3"/></g>
    <circle cx="6" cy="-82" r="20" fill="${g('parrot')}"/>
    <path d="M-12,-70 Q6,-58 22,-72" stroke="#ff5d8f" stroke-width="4" fill="none"/>
    <circle cx="12" cy="-86" r="7" fill="#fff"/><circle cx="14" cy="-86" r="4" fill="#1a0c05"/><circle cx="15.5" cy="-88" r="1.6" fill="#fff"/>
    <g transform="rotate(${f(m * 30)} 22 -78)"><path d="M22,-78 Q32,-74 28,-66 Q26,-72 20,-74Z" fill="#b8241d"/></g>
    <path d="M20,-92 Q40,-90 34,-70 Q32,-77 22,-78Z" fill="#ff4a3a"/><path d="M24,-89 Q32,-88 33,-82" stroke="#fff" stroke-width="2" opacity=".6" fill="none"/>
    <path d="M-8,-16 l-4,10 M6,-16 l2,10" stroke="#f0a030" stroke-width="5" stroke-linecap="round"/></g>`;
}

// ---------- sets ----------
function aangan(t, o = {}) {
  let tiles = '';
  for (let i = -4; i <= 10; i++) tiles += `<line x1="${270 + i * 60}" y1="640" x2="${270 + i * 130}" y2="960" stroke="#b39a7c" stroke-width="2" opacity=".6"/>`;
  for (const yy of [690, 760, 850]) tiles += `<line x1="0" y1="${yy}" x2="540" y2="${yy}" stroke="#b39a7c" stroke-width="2" opacity=".5"/>`;
  let toran = '';
  for (let i = 0; i < 12; i++) { const xx = 20 + i * 46, sag = Math.sin(i / 11 * Math.PI) * 26;
    toran += `<path transform="translate(${xx},${f(84 + sag)}) rotate(${f(Math.sin(t * 1.5 + i) * 6)})" d="M0,0 Q10,22 0,44 Q-10,22 0,0Z" fill="${g('leaf')}"/>${sph(xx + 23, 86 + Math.sin((i + .5) / 11 * Math.PI) * 26, 9, 'blouse')}`; }
  const clouds = [0, 1].map(i => { const cx = ((t * 6 + i * 300) % 700) - 80; return `<g opacity=".9"><ellipse cx="${f(cx)}" cy="${150 + i * 40}" rx="46" ry="18" fill="#fff"/><ellipse cx="${f(cx + 30)}" cy="${140 + i * 40}" rx="30" ry="20" fill="#fff"/></g>`; }).join('');
  return `<rect width="540" height="420" fill="url(#sky)"/>${clouds}
   <circle cx="470" cy="170" r="34" fill="#fff3a0"/><circle cx="470" cy="170" r="52" fill="#fff3a0" opacity=".3"/>
   <rect y="250" width="540" height="400" fill="${g('wall')}"/>
   <rect y="250" width="540" height="18" fill="${D('wall')}" opacity=".5"/>
   <path d="M300,650 L300,420 Q370,340 440,420 L440,650Z" fill="#2f7fb5"/><path d="M312,650 L312,424 Q370,356 428,424 L428,650Z" fill="#3d97d1"/>
   <line x1="370" y1="380" x2="370" y2="650" stroke="#2a6a98" stroke-width="4"/>${sph(358, 540, 5, 'gold')}${sph(382, 540, 5, 'gold')}
   <path d="M30,330 L30,450 Q90,420 150,450 L150,330 Q90,300 30,330Z" fill="#ffe9d8" opacity=".6"/>
   <rect y="640" width="540" height="320" fill="url(#floor)"/>${tiles}
   <path d="M0,90 Q270,140 540,90" stroke="#c97b2a" stroke-width="4" fill="none"/>${toran}
   ${tulsi(95, 700, t, o.diya, o.glow || 0)}`;
}
function tulsi(x, y, t, withDiya, glow) {
  let leaves = '';
  for (let i = 0; i < 16; i++) { const a = i * 2.4, r = 10 + (i % 5) * 9, lx = Math.cos(a) * r, ly = -190 - (i * 7) % 70 + Math.sin(a) * 10;
    leaves += `<ellipse cx="${f(lx)}" cy="${f(ly + Math.sin(t * 2 + i) * 1.5)}" rx="11" ry="6" fill="${g('leaf')}" transform="rotate(${f(a * 30)} ${f(lx)} ${f(ly)})"/>`; }
  return `<g transform="translate(${x},${y})" filter="url(#soft)">
    ${glow > 0 ? `<circle cx="0" cy="-90" r="${f(110 + 6 * Math.sin(t * 3))}" fill="url(#glow)" opacity="${glow.toFixed(2)}"/>` : ''}
    <path d="M0,-130 L0,-200" stroke="#5a7a2a" stroke-width="5"/>${leaves}
    <rect x="-58" y="-134" width="116" height="18" rx="4" fill="${g('clay')}"/>
    <path d="M-48,-116 L48,-116 L56,0 L-56,0Z" fill="${g('clay')}"/>
    <path d="M-20,-90 Q0,-110 20,-90 L20,-50 L-20,-50Z" fill="${D('clay')}"/>
    <text x="0" y="-62" text-anchor="middle" font-family="Noto Sans Devanagari" font-weight="800" font-size="22" fill="#ffe08a">ॐ</text>
    <path d="M-56,-20 L56,-20" stroke="#fff" stroke-width="4" stroke-dasharray="3 9" stroke-linecap="round" opacity=".8"/>
    ${withDiya ? diya(0, -136, .8, t) : ''}</g>`;
}
function chowki(x, y, eaten = 0, tulsiLeaf = false) {
  const n = Math.max(0, 3 - Math.floor(eaten * 3));
  let par = '';
  for (let i = 0; i < n; i++) par += `<ellipse cx="${-14 + i * 8}" cy="${-14 - i * 4}" rx="30" ry="10" fill="${g('blouse')}"/><circle cx="${-20 + i * 8}" cy="${-16 - i * 4}" r="2.5" fill="#9a5a20"/><circle cx="${-2 + i * 8}" cy="${-12 - i * 4}" r="2" fill="#9a5a20"/>`;
  return `<g transform="translate(${x},${y})" filter="url(#soft)">
    <rect x="-80" y="0" width="160" height="18" rx="6" fill="${g('wood')}"/>
    <rect x="-70" y="16" width="14" height="32" rx="4" fill="${g('wood')}"/><rect x="56" y="16" width="14" height="32" rx="4" fill="${g('wood')}"/>
    <ellipse cx="0" cy="-4" rx="64" ry="15" fill="${g('steel')}"/><ellipse cx="0" cy="-6" rx="52" ry="10" fill="#e8eef2"/>
    ${par}<ellipse cx="40" cy="-12" rx="14" ry="6" fill="${g('kurtaY')}"/>
    ${tulsiLeaf ? `<ellipse cx="-30" cy="-30" rx="8" ry="4.5" fill="${g('leaf')}"/>` : ''}</g>`;
}

// ---------- timeline helpers ----------
let TL, ANCH;
const lineAt = t => TL.lines.find(l => t >= l.start && t <= l.start + l.dur);
function envFor(who, t) { const l = lineAt(t); if (!l || l.who !== who) return 0; return l.env[Math.floor((t - l.start) * TL.fps)] || 0; }
const blinkAt = (t, seed) => (t + seed) % 3.4 < .13;
const cardStart = s => TL.cards[s - 1];
function sceneOf(t) { let s = 0; for (let k = 1; k <= 5; k++) if (t >= cardStart(k) + .3) s = k; return s; }
// scene-space anchor -> screen (accounts for camera zoom)
let Z = 1;
const scr = (x, y) => [270 + (x - 270) * Z, 600 + (y - 600) * Z];

// ---------- scenes ----------
function scene1(t) {
  const Ls = TL.lines, gT = envFor('golu', t), dT = envFor('dadi', t), mT = envFor('mithu', t);
  let arms = GA.rub, mood = 'sleepy', look = [0, 0];
  const t0 = cardStart(1) + .3;
  if (t > Ls[0].start - .5) { arms = pose(GA.rub, GA.reach, ease((t - Ls[0].start + .5) / .5)); mood = 'wow'; look = [4, 1]; }
  if (t > Ls[1].start - .2) look = [-5, -5];
  if (t > Ls[2].start) { arms = pose(GA.reach, GA.rest, ease((t - Ls[2].start - .4) / .4)); look = [5, -3]; }
  if (t > Ls[3].start - .2) { arms = pose(GA.rest, GA.cross, ease((t - Ls[3].start + .2) / .35)); mood = 'pout'; look = [5, -2]; }
  const enter = ease((t - (Ls[1].start - .2)) / 1.6), dx = lerp(640, 440, enter), bob = enter > 0 && enter < 1 ? Math.abs(Math.sin(t * 9)) * 6 : 0;
  let dA = DA.rest;
  if (t > Ls[2].start - .1) dA = pose(DA.rest, DA.stop, ease((t - Ls[2].start + .1) / .3));
  if (t > Ls[3].start) dA = pose(DA.stop, DA.explain, ease((t - Ls[3].start) / .4));
  const flap = mT > 0 ? Math.abs(Math.sin(t * 14)) : 0;
  ANCH = {golu: [230, 860 - 1.12 * 268, 'up'], dadi: [dx, 880 - 1.0 * 350, 'up'], mithu: [100, 566 - 100, 'up']};
  return aangan(t) +
    dadi(dx, 880 - bob, 1.0, {flip: true, mouth: dT, arms: dA, blink: blinkAt(t, 1.1), lookX: 3}) +
    chowki(360, 805) + mithu(100, 566, .9, {mouth: mT, flap}) +
    golu(230, 860, 1.12, {sit: true, mouth: gT, arms, mood, look, blink: mood !== 'sleepy' && blinkAt(t, .4), tilt: mood === 'pout' ? 7 : Math.sin(t * 1.6) * 2});
}

function scene2(t) {
  const Ls = TL.lines, dT = envFor('dadi', t), gT = envFor('golu', t);
  let out = `<rect width="540" height="960" fill="url(#night)"/>`;
  for (let i = 0; i < 40; i++) { const sx = (i * 137) % 540, sy = (i * 89) % 600 + 20, a = .4 + .6 * Math.abs(Math.sin(t * 1.5 + i)); out += `<circle cx="${sx}" cy="${sy}" r="${1 + (i % 3)}" fill="#fff" opacity="${a.toFixed(2)}"/>`; }
  out += `<ellipse cx="270" cy="900" rx="420" ry="140" fill="#2d1d5c"/><ellipse cx="270" cy="880" rx="260" ry="60" fill="#ffcf5a" opacity=".12" filter="url(#blur6)"/>`;
  // storybook
  const open = ease((t - cardStart(2) - .3) / .8);
  const bx = 270, by = 300;
  const pageW = 205 * open;
  out += `<g filter="url(#soft)"><circle cx="${bx}" cy="${by}" r="${f(200 * open)}" fill="url(#glow)" opacity=".55"/>
    <path d="M${bx - pageW - 10},${by - 120} L${bx + pageW + 10},${by - 120} L${bx + pageW + 10},${by + 130} L${bx - pageW - 10},${by + 130}Z" fill="#7a2a4a" rx="10"/>
    <path d="M${bx},${by - 112} Q${f(bx - pageW / 2)},${by - 128} ${f(bx - pageW)},${by - 112} L${f(bx - pageW)},${by + 120} Q${f(bx - pageW / 2)},${by + 106} ${bx},${by + 122}Z" fill="url(#page)"/>
    <path d="M${bx},${by - 112} Q${f(bx + pageW / 2)},${by - 128} ${f(bx + pageW)},${by - 112} L${f(bx + pageW)},${by + 120} Q${f(bx + pageW / 2)},${by + 106} ${bx},${by + 122}Z" fill="url(#page2)"/>
    <line x1="${bx}" y1="${by - 112}" x2="${bx}" y2="${by + 122}" stroke="#c9a46a" stroke-width="3"/></g>`;
  if (open > .95) {
    const tx = (x, y, s, txt, col = '#5c1030', fam = 'Noto Serif Devanagari', k = 1) => `<text x="${x}" y="${y}" text-anchor="middle" font-family="${fam}" font-weight="800" font-size="${s}" fill="${col}" opacity="${f(k)}">${txt}</text>`;
    out += `<g transform="translate(${bx},${by - 150})"><path d="M-110,-20 L110,-20 L96,0 L110,20 L-110,20 L-96,0Z" fill="${C('gold')}"/>${tx(0, 9, 20, 'श्रीमद्भगवद्गीता · 3.13', '#5c1030', 'Noto Sans Devanagari')}</g>`;
    if (t < Ls[6].start) {
      const k = ease((t - Ls[4].start) / .5);
      out += tx(bx - 102, by - 30, 58, '🍛', '#000', 'Noto Color Emoji', k) + tx(bx - 102, by + 50, 26, 'भोजन', '#5c1030', 'Noto Sans Devanagari', k);
      out += tx(bx + 102, by + 60, 26, 'यज्ञ', '#5c1030', 'Noto Sans Devanagari', k) + flame(bx + 102, by + 10, 1.4 * k, t, 1);
      out += tx(bx, by + 14, 40, '=', '#a8204f', 'Noto Sans Devanagari', k);
    } else if (t < Ls[7].start) {
      const k = ease((t - Ls[6].start) / .5);
      out += tx(bx - 102, by - 22, 27, 'यज्ञशिष्टा-', '#a8204f', undefined, k) + tx(bx - 102, by + 18, 27, 'शिनः सन्तो', '#a8204f', undefined, k);
      out += tx(bx + 102, by - 22, 27, 'मुच्यन्ते सर्व-', '#a8204f', undefined, k) + tx(bx + 102, by + 18, 27, 'किल्बिषैः ।', '#a8204f', undefined, k);
      out += `<path d="M${bx - 150},${by + 60} q30,-12 60,0 t60,0" stroke="${C('gold')}" stroke-width="3" fill="none"/><path d="M${bx + 30},${by + 60} q30,-12 60,0 t60,0" stroke="${C('gold')}" stroke-width="3" fill="none"/>`;
    } else if (t < Ls[8].start) {
      const k = ease((t - Ls[7].start) / .5), k2 = ease((t - Ls[7].start - 2.4) / .5);
      out += tx(bx - 102, by - 18, 54, '🙏', '#000', 'Noto Color Emoji', k) + tx(bx - 102, by + 50, 24, 'अर्पण', '#5c1030', 'Noto Sans Devanagari', k);
      out += tx(bx + 102, by - 18, 54, '🍲', '#000', 'Noto Color Emoji', k2) + tx(bx + 102, by + 50, 24, 'प्रसाद', '#5c1030', 'Noto Sans Devanagari', k2);
      out += tx(bx, by + 10, 34, '➜', '#a8204f', 'Noto Sans Devanagari', k2);
    } else {
      const k = ease((t - Ls[8].start) / .5);
      out += flame(bx - 102, by + 30, 1.9 * k, t, 2) + tx(bx - 102, by + 70, 24, 'यज्ञ', '#5c1030', 'Noto Sans Devanagari', k);
      out += tx(bx + 102, by + 30, 90, '?', '#a8204f', 'Noto Sans Devanagari', k) + tx(bx + 102, by + 70, 22, 'गंदे होकर?', '#5c1030', 'Noto Sans Devanagari', k);
    }
  }
  let dA = DA.lap;
  if (t >= Ls[5].start && t < Ls[7].start) dA = pose(DA.lap, DA.point, ease((t - Ls[5].start) / .4));
  else if (t >= Ls[7].start && t < Ls[9].start) dA = DA.explain;
  const nod = t >= Ls[9].start && t < Ls[9].start + 1.2 ? Math.sin((t - Ls[9].start) * 14) * 8 : Math.sin(t * 1.4) * 2;
  ANCH = {dadi: [355, 915 - 336, 'up'], golu: [165, 915 - 260, 'up']};
  out += dadi(355, 915, 1.0, {sit: true, mouth: dT, arms: dA, blink: blinkAt(t, .3), lookX: -3});
  out += golu(165, 915, .98, {sit: true, mouth: gT, arms: GA.lap, mood: t >= Ls[8].start ? 'sad' : 'smile', look: [6, -4], blink: blinkAt(t, 1.7), tilt: nod});
  return out;
}

function chip(x, y, txt, a, bg = '#ffffff', col = '#2b1a40') {
  if (a <= .01) return '';
  const w = txt.length * 15 + 40;
  return `<g transform="translate(${x},${y}) scale(${f(.6 + .4 * back(a))})" opacity="${f(clamp(a))}" filter="url(#soft)">
    <rect x="${-w / 2}" y="-26" width="${w}" height="52" rx="26" fill="${bg}"/>
    <text x="0" y="10" text-anchor="middle" font-family="Noto Sans Devanagari, Noto Color Emoji" font-weight="800" font-size="26" fill="${col}">${txt}</text></g>`;
}
function scene3(t) {
  const Ls = TL.lines, dT = envFor('dadi', t), l10 = Ls[10], l11 = Ls[11], l12 = Ls[12];
  let out = `<rect width="540" height="960" fill="url(#lab)"/>`;
  for (let i = 0; i <= 540; i += 36) out += `<line x1="${i}" y1="0" x2="${i}" y2="960" stroke="#8cc8ef" stroke-width="1" opacity=".5"/>`;
  for (let i = 0; i <= 960; i += 36) out += `<line x1="0" y1="${i}" x2="540" y2="${i}" stroke="#8cc8ef" stroke-width="1" opacity=".5"/>`;
  out += `<ellipse cx="320" cy="880" rx="200" ry="40" fill="#9fd2f2" opacity=".6"/>`;
  const mv = ease((t - l12.start) / .6);
  const gx = lerp(330, 445, mv), gs = lerp(1.3, .9, mv);
  const half = l11.start + l11.dur * .45;
  let mood = 'sad';
  if (t < l11.start + .6) {
    const a = t < l11.start ? 1 : 1 - (t - l11.start) / .6;
    for (let i = 0; i < 5; i++) { const ph = (t * .8 + i * .2) % 1, xx = gx - 90 + i * 45, yy = 640 - ph * 140;
      out += `<path d="M${xx},${f(yy)} q10,-12 0,-24 q-10,-12 0,-24" stroke="#ff7a2f" stroke-width="6" fill="none" stroke-linecap="round" opacity="${f(a * (1 - ph))}"/>`; }
    for (let i = 0; i < 4; i++) { const ph = (t * .9 + i * .27) % 1;
      out += `<path transform="translate(${gx - 50 + i * 32},${f(590 + ph * 60)})" d="M0,-12 Q8,0 0,7 Q-8,0 0,-12Z" fill="#5cc4ff" opacity="${f(a * (1 - ph * .6))}"/>`; }
    out += chip(120, 470, 'गर्मी 🔥', a * ease((t - l10.start - 1.5) / .4), '#ffe2cc', '#b5481a') + chip(120, 550, 'पसीना 💧', a * ease((t - l10.start - 2.6) / .4), '#d8f0ff', '#1d5aa8');
    out += chip(120, 630, 'रात भर 🌙', a * ease((t - l10.start - .8) / .4), '#ece2ff', '#4a2a7a');
  }
  if (t >= l11.start && t < half + .8) {
    const a = t < half ? ease((t - l11.start) / .3) : 1 - ease((t - half) / .8);
    out += `<g opacity="${f(a)}"><rect x="${gx - 44}" y="420" width="88" height="22" rx="11" fill="${g('steel')}"/>`;
    for (let i = 0; i < 16; i++) { const ph = (t * 1.6 + i * .063) % 1;
      out += `<line x1="${gx - 36 + (i % 8) * 10}" y1="${f(450 + ph * 260)}" x2="${gx - 38 + (i % 8) * 10}" y2="${f(468 + ph * 260)}" stroke="#4fb8ff" stroke-width="4" stroke-linecap="round"/>`; }
    out += `</g>` + chip(120, 480, 'ठंडा ❄️', a * ease((t - l11.start - 1.2) / .4), '#d8f0ff', '#1d5aa8') + chip(120, 560, 'हल्का 🪶', a * ease((t - l11.start - 2) / .4), '#e6ffe0', '#2a7a2a');
  }
  if (t >= l11.start) mood = 'smile';
  if (t >= half && t < l12.start + .4) {
    const a = ease((t - half) / .4) * (t > l12.start ? 1 - (t - l12.start) / .4 : 1), grow = .6 + .9 * ease((t - half - .5) / 1.8);
    out += `<g opacity="${f(a)}" transform="translate(130,560)" filter="url(#soft)"><circle r="78" fill="#fff"/><circle r="70" fill="#ffe9de"/>
      <path d="M-40,-30 C-58,10 -34,56 8,50 C48,46 54,0 32,-24 C16,-42 -24,-48 -40,-30Z" fill="#ffb9a0"/>${flame(0, 34, grow * 2.2, t, 5)}</g>` + chip(130, 680, 'जठराग्नि 🔥', a, '#fff1c4', '#b5481a');
  }
  if (t >= l12.start + .8) {
    const k1 = ease((t - l12.start - .8) / .4), k2 = ease((t - (l12.start + l12.dur * .55)) / .4);
    out += rule(215, 530, '🍛 ➜ 🚿', 'खाकर नहाना', '❌', '#ff5d6c', k1) + rule(215, 695, '🚿 ➜ 🍛', 'नहाकर खाना', '✅', '#2fae5a', k2);
    if (t > l12.start + 1.5) out += chip(130, 200, '🌿 आयुर्वेद', ease((t - l12.start - 1.5) / .4), '#e6ffe0', '#2a7a2a');
  }
  out += golu(gx, 860, gs, {arms: t < l11.start ? GA.rest : GA.wave, mood, blink: blinkAt(t, .8), clean: t > half, t});
  // presenter bubble-cam (Dadi)
  out += `<g filter="url(#soft)"><circle cx="440" cy="190" r="74" fill="#fff"/><circle cx="440" cy="190" r="66" fill="#ffd7c2"/></g>
    <clipPath id="cam"><circle cx="440" cy="190" r="66"/></clipPath>
    <g clip-path="url(#cam)">${dadi(440, 400, .72, {mouth: dT, arms: DA.point, blink: blinkAt(t, 2.1), lookX: -3, flip: true})}</g>
    <circle cx="440" cy="190" r="70" fill="none" stroke="#ff5d8f" stroke-width="5"/>
    <rect x="398" y="252" width="84" height="26" rx="13" fill="#ff5d8f"/><text x="440" y="271" text-anchor="middle" font-family="Noto Sans Devanagari" font-weight="800" font-size="16" fill="#fff">दादी</text>`;
  ANCH = {dadi: [440, 282, 'down'], golu: [gx, 860 - gs * 268, 'up']};
  return out;
}
function rule(x, y, icons, label, mark, col, k) {
  if (k <= 0) return '';
  return `<g transform="translate(${x},${y}) scale(${f(.6 + .4 * back(k))})" opacity="${f(clamp(k))}" filter="url(#soft)">
    <rect x="-160" y="-66" width="320" height="132" rx="24" fill="#fff"/><rect x="-160" y="-66" width="14" height="132" rx="7" fill="${col}"/>
    <text x="0" y="-6" text-anchor="middle" font-size="42" font-family="Noto Color Emoji">${icons}</text>
    <text x="-14" y="46" text-anchor="middle" font-family="Noto Sans Devanagari" font-weight="800" font-size="27" fill="#2b1a40">${label}</text>
    <text x="112" y="46" text-anchor="middle" font-size="32" font-family="Noto Color Emoji">${mark}</text></g>`;
}

function scene4(t) {
  const Ls = TL.lines, gT = envFor('golu', t), dT = envFor('dadi', t), mT = envFor('mithu', t);
  const bhog = t >= Ls[14].start - .2, glow = bhog ? ease((t - Ls[14].start + .2) / .6) : 0;
  const cyc = (t * .9) % 1;
  let arms = GA.rest;
  if (gT === 0 && !bhog) arms = pose(GA.reach, GA.eat, ease(cyc < .5 ? cyc * 2 : 2 - cyc * 2));
  if (bhog) arms = pose(GA.rest, GA.namaste, ease((t - Ls[14].start) / .4));
  const eaten = clamp((t - cardStart(4)) / 10) * .6, flap = mT > 0 ? Math.abs(Math.sin(t * 14)) : 0;
  ANCH = {golu: [230, 860 - 1.12 * 268, 'up'], dadi: [440, 880 - 350, 'up'], mithu: [100, 566 - 100, 'up']};
  return aangan(t, {diya: true, glow}) +
    dadi(440, 880, 1.0, {flip: true, mouth: dT, arms: bhog ? DA.bless : DA.rest, blink: blinkAt(t, 1.4), happy: !dT && !bhog, lookX: 3}) +
    chowki(360, 805, eaten, true) + mithu(100, 566, .9, {mouth: mT, flap}) +
    golu(230, 860, 1.12, {sit: true, mouth: gT, arms, mood: 'smile', look: bhog ? [-6, -4] : [4, 2], blink: blinkAt(t, .5), clean: true, t, tilt: Math.sin(t * 2) * 3});
}

function scene5(t) {
  const s0 = cardStart(5) + .3;
  let out = `<rect width="540" height="960" fill="url(#recapbg)"/>`;
  for (let i = 0; i < 16; i++) { const px = (i * 41 + t * 18) % 560 - 10, py = (i * 97 + t * 40) % 960;
    out += `<ellipse cx="${f(px)}" cy="${f(py)}" rx="7" ry="4" fill="${i % 2 ? '#fff3a0' : '#ffffff'}" opacity=".5" transform="rotate(${f(t * 50 + i * 30)} ${f(px)} ${f(py)})"/>`; }
  ANCH = {dadi: [150, 930 - .8 * 350, 'up']};
  out += dadi(150, 930, .8, {mouth: envFor('dadi', t), arms: DA.wave, blink: blinkAt(t, .2), happy: envFor('dadi', t) === 0});
  out += golu(330, 925, .9, {arms: GA.wave, mood: 'smile', clean: true, t, blink: blinkAt(t, 1), tilt: Math.sin(t * 3) * 4});
  out += `<rect x="400" y="836" width="110" height="12" rx="6" fill="${g('wood')}"/>` + mithu(455, 838, .85, {flap: Math.abs(Math.sin(t * 6)) * .6});
  return out;
}

// ---------- HTML overlays ----------
const WHO = {dadi: ['दादी', '#a8204f'], golu: ['गोलू', '#1d5aa8'], mithu: ['मिठू', '#2a8a3a']};
function chunks(line) {
  const words = line.text.split(' '), out = []; let cur = [];
  for (const w of words) { cur.push(w); const len = cur.join(' ').length; if (len >= 24 || (/[।?!,]$/.test(w) && len >= 12)) { out.push(cur); cur = []; } }
  if (cur.length) out.push(cur);
  const total = out.reduce((a, c) => a + c.join(' ').length, 0); let acc = 0;
  return out.map(c => { const st = acc / total; acc += c.join(' ').length; return {words: c, st, en: acc / total}; });
}
function bubble(t, s) {
  const el = document.getElementById('bub');
  const l = TL.lines.find(l => t >= l.start - .05 && t <= l.start + l.dur + .3);
  if (!l || !ANCH || !ANCH[l.who] || s === 0) { el.style.display = 'none'; return; }
  const p = clamp((t - l.start) / l.dur), cs = chunks(l), c = cs.find(c => p >= c.st && p < c.en) || cs[cs.length - 1];
  const [nm, col] = WHO[l.who];
  let [ax, ay, dir] = ANCH[l.who];
  [ax, ay] = scr(ax, ay);
  const cx = clamp(ax, 200, 340);
  const pop = back((t - l.start + .05) / .25);
  el.style.display = 'block';
  el.style.left = cx + 'px';
  el.style.border = `4px solid ${col}`;
  el.style.transformOrigin = dir === 'up' ? `${50 + (ax - cx) / 3.6}% 100%` : `${50 + (ax - cx) / 3.6}% 0%`;
  el.style.transform = `translateX(-50%) scale(${(.5 + .5 * pop).toFixed(3)})`;
  const html = c.words.map(w => l.hl.includes(w) ? `<span class="h">${w}</span>` : w).join(' ');
  const tailX = `calc(50% + ${clamp(ax - cx, -60, 60)}px)`;
  const tail = dir === 'up'
    ? `<div class="tail" style="left:${tailX};bottom:-15px;border-right:4px solid ${col};border-bottom:4px solid ${col}"></div>`
    : `<div class="tail" style="left:${tailX};top:-15px;border-left:4px solid ${col};border-top:4px solid ${col}"></div>`;
  el.innerHTML = `<span class="nm" style="background:${col}">${nm}</span>${tail}<span style="position:relative">${html}</span>`;
  if (dir === 'up') { el.style.top = ''; el.style.bottom = (960 - ay + 22) + 'px'; }
  else { el.style.bottom = ''; el.style.top = (ay + 22) + 'px'; }
}
const CARDS = [['❓', 'सवाल', '#ff5d8f'], ['📜', 'शास्त्र क्या कहते हैं?', '#7a3ad1'], ['🔬', 'विज्ञान क्या कहता है?', '#1d8fd1'], ['😋', 'नतीजा', '#f08a1c'], ['✨', 'आज की सीख', '#2fae5a']];
function card(t) {
  const el = document.getElementById('card');
  for (let k = 1; k <= 5; k++) {
    const c0 = cardStart(k), d = t - c0;
    if (d >= 0 && d < 1.45) {
      const [ic, lb, col] = CARDS[k - 1];
      const x = d < .3 ? (1 - ease(d / .3)) * 620 : d > 1.15 ? -ease((d - 1.15) / .3) * 620 : 0;
      el.style.display = 'block';
      el.innerHTML = `<div style="position:absolute;inset:-80px;transform:translateX(${x.toFixed(1)}px) skewX(-8deg);background:${col};
         background-image:repeating-linear-gradient(135deg,rgba(255,255,255,.12) 0 22px,transparent 22px 44px)"></div>
        <div style="position:absolute;left:0;right:0;top:330px;transform:translateX(${(x * 1.3).toFixed(1)}px)">
          <div style="font:110px 'Noto Color Emoji'">${ic}</div>
          <div style="font:800 15px 'Noto Sans Devanagari';opacity:.85;margin-top:10px;letter-spacing:1px">भाग ${k} / 5</div>
          <div style="font:800 44px/1.25 'Noto Sans Devanagari';text-shadow:0 4px 0 rgba(0,0,0,.18);margin-top:4px">${lb}</div></div>`;
      return;
    }
  }
  el.style.display = 'none';
}
function intro(t) {
  const el = document.getElementById('intro');
  if (t >= cardStart(1) + .3) { el.style.display = 'none'; return false; }
  const k = back(t / .7), k2 = ease((t - .7) / .4), k3 = ease((t - 1.1) / .4);
  el.style.display = 'block';
  el.innerHTML = `<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,#6a3ad1,#20184a 70%)"></div>
    <div style="position:absolute;left:0;right:0;top:250px;transform:scale(${k.toFixed(3)})">
      <div style="width:170px;height:170px;margin:0 auto;border-radius:50%;background:radial-gradient(circle at 36% 30%,#fff3b0,#e8b53a 55%,#9f6c14);box-shadow:0 12px 30px rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center">
        <svg style="position:static" width="110" height="130" viewBox="-55 -65 110 130"><path d="M0,60 C-4,20 -2,-20 0,-50" stroke="#2a6a2a" stroke-width="4" fill="none"/>
          <ellipse cx="0" cy="-22" rx="34" ry="44" fill="#2fae5a"/><ellipse cx="0" cy="-18" rx="22" ry="30" fill="#1d8fd1"/><ellipse cx="0" cy="-14" rx="13" ry="18" fill="#f2c14e"/><ellipse cx="0" cy="-12" rx="7" ry="10" fill="#20184a"/></svg></div>
      <div style="font:800 60px/1.2 'Noto Sans Devanagari';color:#fff;margin-top:18px;text-shadow:0 3px 0 #ff5d8f,0 6px 0 #a8204f,0 10px 18px rgba(0,0,0,.4)">दादी की गीता</div></div>
    <div style="position:absolute;left:0;right:0;top:560px;opacity:${k2.toFixed(2)}"><span style="display:inline-block;padding:6px 18px;border-radius:20px;background:#ff5d8f;font:800 18px 'Noto Sans Devanagari'">एपिसोड 1</span></div>
    <div style="position:absolute;left:0;right:0;top:610px;opacity:${k3.toFixed(2)};font:800 32px 'Noto Sans Devanagari';color:#ffd86b">बिना नहाए खाना क्यों नहीं? 🤔</div>`;
  return true;
}
function recap(t, s) {
  const el = document.getElementById('recap');
  if (s !== 5) { el.style.display = 'none'; return; }
  const s0 = cardStart(5) + .3;
  const items = [['🚿', 'पहले स्नान'], ['🪔', 'फिर भगवान को भोग'], ['🍛', 'फिर प्रसाद रूप में भोजन']];
  let rows = '';
  items.forEach(([e, w], i) => {
    const k = back((t - s0 - .3 - i * .7) / .4), tick = t > s0 + .7 + i * .7;
    rows += `<div style="display:flex;align-items:center;gap:14px;margin:14px auto;width:420px;padding:12px 18px;border-radius:22px;background:#fff;color:#2b1a40;
      box-shadow:0 8px 18px rgba(80,10,40,.25);transform:scale(${clamp(.5 + .5 * k, 0, 1.2).toFixed(3)});opacity:${clamp(k).toFixed(2)}">
      <span style="font:34px 'Noto Color Emoji'">${e}</span><span style="flex:1;text-align:left;font:800 26px 'Noto Sans Devanagari'">${w}</span>
      <span style="font:30px 'Noto Color Emoji'">${tick ? '✅' : '⬜'}</span></div>`;
  });
  const kc = ease((t - s0 - 3) / .5);
  el.style.display = 'block';
  el.innerHTML = `<div style="position:absolute;left:0;right:0;top:62px;font:800 40px 'Noto Sans Devanagari';text-shadow:0 3px 0 rgba(120,20,60,.35)">✨ आज की सीख</div>
    <div style="position:absolute;left:0;right:0;top:120px">${rows}</div>
    <div style="position:absolute;left:0;right:0;top:400px;opacity:${kc.toFixed(2)}">
      <div style="display:inline-block;padding:10px 24px;border-radius:30px;background:#20184a;font:800 22px 'Noto Sans Devanagari';color:#ffd86b">Follow करें · Radhakrishna Drishtikon 🌺</div>
      <div style="margin-top:12px;font:700 19px 'Noto Sans Devanagari'">अगला एपिसोड: बिना नहाए पूजा क्यों नहीं? 🙏</div></div>`;
}

window.renderFrame = function (t) {
  TL = window.TL; ANCH = null;
  const s = sceneOf(t);
  const local = s ? t - cardStart(s) : t;
  Z = s === 5 || s === 0 ? 1 : 1 + Math.min(local, 25) * .002;
  let body = s === 0 ? '' : [null, scene1, scene2, scene3, scene4, scene5][s](t);
  const fadeOut = t > TL.total - .6 ? (t - (TL.total - .6)) / .6 : 0;
  document.getElementById('svg').innerHTML = defs() + `<g transform="translate(270,600) scale(${Z.toFixed(4)}) translate(-270,-600)">${body}</g>` +
    `<rect width="540" height="960" fill="#000" opacity="${fadeOut.toFixed(3)}"/>`;
  intro(t);
  card(t);
  recap(t, s);
  bubble(t, s);
  document.getElementById('chip').innerHTML = s === 0 ? '' : `🦚 दादी की गीता <b>EP 1</b>`;
  document.getElementById('chip').style.display = s === 0 ? 'none' : 'flex';
  // progress bar with segment markers
  const pr = document.getElementById('prog');
  pr.style.display = s === 0 ? 'none' : 'block';
  pr.style.opacity = s === 3 ? '.9' : '1';
  pr.innerHTML = `<i style="width:${(t / TL.total * 100).toFixed(2)}%"></i>` + TL.cards.map(c => `<s style="left:${(c / TL.total * 100).toFixed(2)}%;${t >= c ? 'background:#ff5d8f' : ''}"></s>`).join('');
  document.getElementById('stage').style.opacity = 1;
};
