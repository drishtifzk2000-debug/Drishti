// Shared drawing kit for the Day 49 edits: paper, drawn mom & child, tags, cards, meters, captions.
// Day 49 reel, built to the user's illustrated reference: a storybook explainer with no presenter on screen.
// Cream paper cards laid out on a board, a coloured tag pill + bold heading, an illustrated mom & child,
// a white info card (counter dots / meters / quotes), a black caption box with coloured keywords,
// dashed-arrow pans from card to card, and a zoom-out of the whole storyboard at the end.
// The mom and child are drawn here in code (no stock art); accents are Microsoft Fluent Emoji (MIT).
// Drishti herself appears in a portrait video card on the left of every story card (added on request).
const W = 1080, H = 1920, FPS = 30, GAP = 240;
const INK = '#1E1B18', CREAM = '#F4F0E8', RED = '#C9473D', ORANGE = '#D9892B', GREEN = '#2F7D5B';
const KY = '#F7C948', KR = '#FF7A6B', KG = '#7FD9A4';
const ctx = document.getElementById('c').getContext('2d');
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const soft = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
const back = x => { x = clamp(x); const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const popIn = (t, t0) => (t < t0 ? 0 : back((t - t0) / 0.3));
function hash(n) { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
function rr(x, y, w, h, r, c = ctx) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

// ---------- emoji ----------
const EMO = {}; let META = {};
async function loadEmoji() {
  META = await (await fetch('assets/emoji.json')).json();
  await Promise.all(Object.keys(META).map(n => new Promise(r => { const im = new Image(); im.onload = () => { EMO[n] = im; r(); }; im.onerror = r; im.src = `assets/${n}.png`; })));
}
function emo(name, x, y, size, t, { rot = 0, alpha = 1, scale = 1 } = {}) {
  const m = META[name], im = EMO[name]; if (!m || !im || scale <= 0.01) return;
  const total = m.durs.reduce((a, b) => a + b, 0); let ms = (t * 1000) % total, i = 0;
  while (i < m.n - 1 && ms >= m.durs[i]) { ms -= m.durs[i]; i++; }
  ctx.save(); ctx.globalAlpha *= alpha; ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale, scale);
  ctx.shadowColor = 'rgba(60,40,20,0.22)'; ctx.shadowBlur = 14; ctx.shadowOffsetY = 6;
  ctx.drawImage(im, (i % m.cols) * 256, Math.floor(i / m.cols) * 256, 256, 256, -size / 2, -size / 2, size, size);
  ctx.restore();
}

// ---------- the drawn characters ----------
// person(): feet at (x, y). pose: { lift (jump height px), tuck (0..1 knees), armL/armR: target points in scene
// coords or null for relaxed, mouth: 'smile'|'open'|'o', look: -1..1 }
const MOM = { h: 600, skin: '#C98B62', hair: '#2B1B14', top: '#3F7D5C', top2: '#2F6247', bottom: '#E8D9C0', shawl: '#EFE4CF', kid: false };
const KID = { h: 400, skin: '#D39A6E', hair: '#24160F', top: '#D9573B', top2: '#B8442C', bottom: '#6E7680', kid: true };
function limb(x1, y1, x2, y2, len, w, col, bend = 0.25) {
  const dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1, k = Math.min(1, len / d);
  const ex = x1 + dx * k, ey = y1 + dy * k;
  const mx = (x1 + ex) / 2 - dy / d * len * bend * 0.3, my = (y1 + ey) / 2 + dx / d * len * bend * 0.3;
  ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo(mx, my, ex, ey); ctx.stroke();
  return [ex, ey];
}
function hand(x, y, r, col) { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill(); }
// where a person's shoulder is (so arms can reach each other)
function shoulder(P, x, y, side, lift = 0) { const h = P.h; return [x + side * h * (P.kid ? 0.15 : 0.13), y - lift - h * (P.kid ? 0.66 : 0.75)]; }
function person(P, x, y, pose = {}) {
  const h = P.h, lift = pose.lift || 0, tuck = pose.tuck || 0, kid = P.kid;
  const fy = y - lift;
  // ground shadow
  ctx.save(); ctx.fillStyle = `rgba(80,60,40,${0.16 * (1 - Math.min(1, lift / 220) * 0.6)})`;
  ctx.beginPath(); ctx.ellipse(x, y + 6, h * 0.2 * (1 - Math.min(0.4, lift / 500)), h * 0.035, 0, 0, 7); ctx.fill(); ctx.restore();
  const hipY = fy - h * (kid ? 0.38 : 0.45), legLen = h * (kid ? 0.38 : 0.45), lw = h * (kid ? 0.085 : 0.07);
  // legs
  [-1, 1].forEach(s => {
    const kx = x + s * h * 0.06 + tuck * h * 0.12, ky = hipY + legLen * (0.5 - 0.15 * tuck);
    const fx = x + s * h * 0.07 + tuck * h * 0.02, fyy = hipY + legLen * (1 - 0.35 * tuck);
    ctx.strokeStyle = P.bottom; ctx.lineWidth = lw; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x + s * h * 0.06, hipY); ctx.lineTo(kx, ky); ctx.lineTo(fx, fyy); ctx.stroke();
    ctx.fillStyle = '#3A2C24'; ctx.beginPath(); ctx.ellipse(fx + h * 0.025, fyy + lw * 0.25, h * 0.05, h * 0.025, 0, 0, 7); ctx.fill();
  });
  // torso
  const shY = fy - h * (kid ? 0.66 : 0.75), tw = h * (kid ? 0.3 : 0.26);
  ctx.fillStyle = P.top;
  if (kid) { rr(x - tw / 2, shY - h * 0.02, tw, hipY - shY + h * 0.06, h * 0.07); ctx.fill(); ctx.fillStyle = P.top2; ctx.fillRect(x - tw / 2 + 6, hipY - h * 0.01, tw - 12, h * 0.04); }
  else {
    ctx.beginPath(); ctx.moveTo(x - tw / 2, shY); ctx.lineTo(x + tw / 2, shY); ctx.lineTo(x + tw * 0.7, fy - h * 0.27); ctx.lineTo(x - tw * 0.7, fy - h * 0.27); ctx.closePath(); ctx.fill();
    ctx.fillStyle = P.top2; ctx.fillRect(x - tw * 0.7, fy - h * 0.3, tw * 1.4, h * 0.03);
    // shawl draped over one shoulder
    ctx.fillStyle = P.shawl; ctx.beginPath(); ctx.moveTo(x - tw / 2 - 4, shY - 4); ctx.lineTo(x - tw * 0.1, shY - 4); ctx.lineTo(x + tw * 0.62, fy - h * 0.36); ctx.lineTo(x + tw * 0.4, fy - h * 0.33); ctx.lineTo(x - tw * 0.55, shY + h * 0.12); ctx.closePath(); ctx.fill();
  }
  // arms
  const aw = h * (kid ? 0.07 : 0.055), alen = h * (kid ? 0.34 : 0.36), hr = h * (kid ? 0.045 : 0.035);
  [['armL', -1], ['armR', 1]].forEach(([k, s]) => {
    const [sx, sy] = shoulder(P, x, y, s, lift);
    if (k === 'armL' && pose.shush) return;
    const tgt = (pose[k] && typeof pose[k] !== 'string') ? pose[k] : [sx + s * h * 0.06, sy + alen];
    ctx.strokeStyle = P.top; const [ex, ey] = limb(sx, sy, tgt[0], tgt[1], alen, aw, P.top, s * 0.4);
    hand(ex, ey, hr, P.skin);
  });
  // neck + head
  const hr2 = h * (kid ? 0.15 : 0.11), hy = shY - hr2 * 0.95;
  ctx.fillStyle = P.skin; ctx.fillRect(x - h * 0.03, shY - hr2 * 0.4, h * 0.06, hr2 * 0.5);
  if (!kid) { ctx.fillStyle = P.hair; ctx.beginPath(); ctx.arc(x - hr2 * 0.85, hy - hr2 * 0.55, hr2 * 0.42, 0, 7); ctx.fill(); }
  ctx.fillStyle = P.skin; ctx.beginPath(); ctx.ellipse(x, hy, hr2 * 0.9, hr2, 0, 0, 7); ctx.fill();
  ctx.fillStyle = P.hair; ctx.beginPath();
  if (kid) { ctx.ellipse(x, hy - hr2 * 0.35, hr2 * 0.98, hr2 * 0.72, 0, Math.PI, 0); ctx.fill(); ctx.beginPath(); ctx.ellipse(x - hr2 * 0.3, hy - hr2 * 0.45, hr2 * 0.55, hr2 * 0.3, 0.3, 0, 7); ctx.fill(); }
  else { ctx.ellipse(x, hy - hr2 * 0.25, hr2 * 0.95, hr2 * 0.85, 0, Math.PI, 0); ctx.fill(); ctx.fillRect(x - hr2 * 0.95, hy - hr2 * 0.3, hr2 * 0.22, hr2 * 1.2); ctx.fillRect(x + hr2 * 0.73, hy - hr2 * 0.3, hr2 * 0.22, hr2 * 1.2); }
  // face
  const lx = (pose.look || 0) * hr2 * 0.15;
  ctx.fillStyle = '#2A1A12'; [-1, 1].forEach(s => { ctx.beginPath(); ctx.ellipse(x + s * hr2 * 0.33 + lx, hy + hr2 * 0.05, hr2 * 0.08, hr2 * 0.11, 0, 0, 7); ctx.fill(); });
  ctx.fillStyle = 'rgba(232,110,100,0.35)'; [-1, 1].forEach(s => { ctx.beginPath(); ctx.arc(x + s * hr2 * 0.52, hy + hr2 * 0.32, hr2 * 0.13, 0, 7); ctx.fill(); });
  ctx.strokeStyle = '#7A2E24'; ctx.fillStyle = '#7A2E24'; ctx.lineWidth = hr2 * 0.07; ctx.lineCap = 'round';
  const m = pose.mouth || 'smile';
  if (m === 'smile') { ctx.beginPath(); ctx.arc(x + lx, hy + hr2 * 0.3, hr2 * 0.22, 0.2, Math.PI - 0.2); ctx.stroke(); }
  else if (m === 'open') { ctx.beginPath(); ctx.ellipse(x + lx, hy + hr2 * 0.42, hr2 * 0.2, hr2 * 0.16, 0, 0, Math.PI); ctx.fill(); }
  else { ctx.beginPath(); ctx.ellipse(x + lx, hy + hr2 * 0.42, hr2 * 0.09, hr2 * 0.12, 0, 0, 7); ctx.fill(); }
  if (!kid) { ctx.fillStyle = '#B5332B'; ctx.beginPath(); ctx.arc(x, hy - hr2 * 0.45, hr2 * 0.05, 0, 7); ctx.fill(); }
  if (pose.shush) { const [sx, sy] = shoulder(P, x, y, -1, lift); const [ex, ey] = limb(sx, sy, x - hr2 * 0.1, hy + hr2 * 0.55, alen, aw, P.top, -0.6);
    ctx.strokeStyle = P.skin; ctx.lineWidth = hr * 0.8; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex + 2, ey - hr2 * 0.5); ctx.stroke(); hand(ex, ey, hr, P.skin); }
}
// jump curve: one hop of `d` seconds starting at t0
function hop(t, t0, hgt = 170, d = 0.55) { const k = (t - t0) / d; return k < 0 || k > 1 ? 0 : hgt * 4 * k * (1 - k); }
// mom (left) and kid (right) holding hands; kid hops by `lift`
function pair(t, cx, gy, { lift = 0, momFree = null, kidFree = null, kidMouth = 'smile', momMouth = 'smile', s = 1 } = {}) {
  const mx = cx - 140, kx = cx + 150;
  const ms = shoulder(MOM, mx, gy, 1), ks = shoulder(KID, kx, gy, -1, lift);
  const hx = (ms[0] + ks[0]) / 2 + 10, hy = Math.min(ms[1] + 170, ks[1] + 95 - lift * 0.15);
  const tuck = clamp(lift / 150);
  person(MOM, mx, gy, { armR: [hx, hy], armL: momFree, shush: momFree === 'shush', mouth: momFree === 'shush' ? 'o' : momMouth, look: 0.6 });
  person(KID, kx, gy, { lift, tuck, armL: [hx + 6, hy + 4], armR: kidFree || (lift > 20 ? [kx + 120, gy - lift - 330] : null), mouth: lift > 20 ? 'open' : kidMouth, look: -0.5 });
}

// ---------- card furniture ----------
let PAPER = null;
function buildPaper() {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const c = cv.getContext('2d');
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#F7F4EE'); g.addColorStop(0.6, '#F2EDE4'); g.addColorStop(1, '#E6E0D5'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  const img = c.getImageData(0, 0, W, H), d = img.data;
  for (let i = 0; i < d.length; i += 4) { const n = (Math.random() - 0.5) * 10; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  c.putImageData(img, 0, 0); PAPER = cv;
}
function blob(x, y, r, col, seed) {
  ctx.save(); ctx.fillStyle = col; ctx.beginPath();
  for (let a = 0; a <= 6.30; a += 0.3) { const rr2 = r * (0.9 + 0.12 * Math.sin(a * 3 + seed) + 0.06 * Math.sin(a * 5 + seed * 2)); const px = x + Math.cos(a) * rr2, py = y + Math.sin(a) * rr2 * 0.85; a === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py); }
  ctx.closePath(); ctx.filter = 'blur(6px)'; ctx.fill(); ctx.restore();
}
function tag(s, col, k = 1) {
  if (k <= 0.01) return; ctx.save(); toBase(); ctx.globalAlpha *= clamp(k); ctx.font = '800 26px Poppins'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const w = ctx.measureText(s).width + 44; ctx.fillStyle = col; rr(W / 2 - w / 2, 288, w, 48, 10); ctx.fill(); ctx.fillStyle = '#fff'; ctx.fillText(s, W / 2, 313); ctx.restore();
}
function heading(lines, k = 1) {
  if (k <= 0.01) return; ctx.save(); toBase(); ctx.globalAlpha *= clamp(k); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = INK;
  lines.forEach((s, i) => { let f = 54; do { ctx.font = `800 ${f}px Poppins`; f -= 2; } while (ctx.measureText(s).width > 940); ctx.fillText(s, W / 2, 395 + i * 64 + 8 * (1 - clamp(k))); });
  ctx.restore();
}
// black caption box; words in CAPS get the keyword colour
function caption(txt, k = 1, kc = KY) {
  if (k <= 0.01) return;
  ctx.save(); toBase(); ctx.globalAlpha *= clamp(k * 1.5); ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  // wrap to 2 lines
  ctx.font = '800 44px Poppins'; const words = txt.split(' '); const lines = [[]]; let lw = 0;
  words.forEach(w => { const ww = ctx.measureText(w + ' ').width; if (lw + ww > 760 && lines[lines.length - 1].length) { lines.push([]); lw = 0; } lines[lines.length - 1].push(w); lw += ww; });
  const widths = lines.map(l => ctx.measureText(l.join(' ')).width), bw = Math.max(...widths) + 64, bh = lines.length * 58 + 34, by = 1500 - bh / 2;
  const s = 0.92 + 0.08 * back(k); ctx.translate(W / 2, 1500); ctx.scale(s, s); ctx.translate(-W / 2, -1500);
  ctx.shadowColor = 'rgba(0,0,0,0.25)'; ctx.shadowBlur = 18; ctx.shadowOffsetY = 6; ctx.fillStyle = '#1D1C1A'; rr(W / 2 - bw / 2, by, bw, bh, 18); ctx.fill(); ctx.shadowColor = 'transparent';
  lines.forEach((l, i) => {
    let x = W / 2 - widths[i] / 2; const y = by + 17 + 29 + i * 58;
    l.forEach(w => { const bare = w.replace(/[^A-Za-z0-9]/g, ''); const key = /\d/.test(bare) || (bare.length >= 2 && bare === bare.toUpperCase()); ctx.fillStyle = key ? kc : '#fff'; ctx.fillText(w, x, y); x += ctx.measureText(w + ' ').width; });
  });
  ctx.restore();
}
function infoCard(y, h, k, fn) {
  if (k <= 0.01) return; ctx.save(); toBase(); ctx.globalAlpha *= clamp(k * 1.4); ctx.translate(0, 20 * (1 - soft(k)));
  ctx.shadowColor = 'rgba(80,60,40,0.16)'; ctx.shadowBlur = 20; ctx.shadowOffsetY = 6; ctx.fillStyle = '#FFFDF9'; rr(140, y, 800, h, 20); ctx.fill(); ctx.shadowColor = 'transparent';
  ctx.strokeStyle = '#E4DED2'; ctx.lineWidth = 2; rr(140, y, 800, h, 20); ctx.stroke(); fn(); ctx.restore();
}
function label(s, col, x, y) { ctx.font = '800 22px Poppins'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = col; ctx.fillText(s, x, y); }
function dots(n, filled, x0, y, r, labels, col = GREEN) {
  for (let i = 0; i < n; i++) {
    const f = clamp(filled - i), cx = x0 + i * (r * 2 + 34);
    ctx.lineWidth = 4; ctx.strokeStyle = f > 0 ? col : '#CFC8BB'; ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx, y, r, 0, 7); ctx.fill(); ctx.stroke();
    if (f > 0) { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(cx, y, r * back(f), 0, 7); ctx.fill(); }
    ctx.fillStyle = f > 0.5 ? '#fff' : '#9A9283'; ctx.font = `800 ${Math.round(r * 0.9)}px Poppins`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(labels ? labels[i] : String(i + 1), cx, y + 2);
  }
}
function meter(lbl, frac, y, col, sub) {
  label(lbl, INK, 180, y); ctx.textAlign = 'right'; ctx.fillStyle = col; ctx.font = '800 22px Poppins'; ctx.fillText(Math.round(frac * 100) + '%', 900, y);
  ctx.fillStyle = '#ECE6DA'; rr(180, y + 22, 720, 20, 10); ctx.fill(); if (frac > 0.01) { ctx.fillStyle = col; rr(180, y + 22, 720 * frac, 20, 10); ctx.fill(); }
  if (sub) { ctx.textAlign = 'left'; ctx.fillStyle = '#8A8274'; ctx.font = '600 20px Poppins'; ctx.fillText(sub, 180, y + 62); }
}
function toBase() { if (BASE) ctx.setTransform(BASE); }
let BASE = null;
function jumpPill(on, k) {
  ctx.save(); ctx.translate(640, 1325); const s = on ? back(clamp(k)) : 1; ctx.scale(s, s); ctx.fillStyle = on ? RED : '#EFE9DD'; rr(-110, -36, 220, 72, 36); ctx.fill();
  ctx.fillStyle = on ? '#fff' : '#B8AFA0'; ctx.font = '800 36px Poppins'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('JUMP!', 0, 2); ctx.restore();
}
function footer() { ctx.save(); toBase(); ctx.font = '700 20px Poppins'; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(60,50,40,0.45)'; ctx.fillText('DRISHTI  ·  SPEECH THERAPIST', W / 2, 1750); ctx.restore(); }
function thought(x, y, txt, k) {
  if (k <= 0.01) return; ctx.save(); ctx.translate(x, y); ctx.scale(back(k), back(k)); ctx.fillStyle = '#fff'; ctx.strokeStyle = '#D8D0C2'; ctx.lineWidth = 3;
  [[-80, 0, 70], [0, -25, 85], [80, 0, 70], [0, 30, 75]].forEach(([a, b, r]) => { ctx.beginPath(); ctx.arc(a, b, r, 0, 7); ctx.fill(); });
  [[-90, 110, 20], [-115, 150, 12]].forEach(([a, b, r]) => { ctx.beginPath(); ctx.arc(a, b, r, 0, 7); ctx.fill(); ctx.stroke(); });
  ctx.fillStyle = INK; ctx.font = '800 46px Poppins'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(txt, 0, 4); ctx.restore();
}
function burst(x, y, t, t0) {
  const a = t - t0; if (a < 0 || a > 0.7) return;
  ctx.save(); ctx.globalAlpha = 1 - a / 0.7; ctx.strokeStyle = '#F2B53A'; ctx.lineWidth = 7; ctx.lineCap = 'round';
  for (let i = 0; i < 10; i++) { const an = i / 10 * 6.283, r1 = 60 + 200 * a, r2 = r1 + 40; ctx.beginPath(); ctx.moveTo(x + Math.cos(an) * r1, y + Math.sin(an) * r1); ctx.lineTo(x + Math.cos(an) * r2, y + Math.sin(an) * r2); ctx.stroke(); }
  ctx.restore();
}
function bigWord(s, x, y, k, col = RED, size = 120) {
  if (k <= 0.01) return; ctx.save(); ctx.translate(x, y); ctx.rotate(-0.05); ctx.scale(back(k), back(k)); ctx.font = `800 ${size}px Poppins`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.lineWidth = 14; ctx.lineJoin = 'round'; ctx.strokeStyle = '#fff'; ctx.strokeText(s, 0, 0); ctx.fillStyle = col; ctx.fillText(s, 0, 0); ctx.restore();
}
const GY = 1150; // ground line of the illustrations
function room(seed) { blob(540, 860, 330, 'rgba(203,219,196,0.55)', seed); blob(820, 640, 120, 'rgba(244,205,178,0.5)', seed + 3); blob(250, 1080, 140, 'rgba(244,224,178,0.45)', seed + 7);
  ctx.fillStyle = 'rgba(120,95,70,0.10)'; ctx.fillRect(120, GY + 8, 840, 4); }
function capAt(t, list) { const c = list.find(c => t >= c[0] && t < c[1]) || (t < list[0][0] ? list[0] : list[list.length - 1]); return [c[2], clamp((t - c[0]) / 0.25), c[3]]; }

