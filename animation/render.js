// Renders scene.html to video frames with headless Chromium.
//   node render.js stills 5 70 200 ...   → PNG previews at those seconds (output/still_<t>.jpg)
//   node render.js video [workers] [fps] [from] [to] → output/video_silent.mp4
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { chromium } = require('playwright');

const ROOT = __dirname;
const OUT = path.join(ROOT, 'output');
fs.mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };

function serve() {
  return new Promise(res => {
    const srv = http.createServer((req, resp) => {
      const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { resp.writeHead(404); return resp.end(); }
      resp.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
      fs.createReadStream(p).pipe(resp);
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

async function openPage(browser, port) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('pageerror', e => console.error('pageerror', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/scene.html`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
  return page;
}
const grab = (page, t) => page.evaluate(t => { window.renderAt(t); return document.getElementById('out').toDataURL('image/jpeg', 0.92); }, t);

(async () => {
  const [mode, ...args] = process.argv.slice(2);
  const srv = await serve(); const port = srv.address().port;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

  if (mode === 'stills') {
    const page = await openPage(browser, port);
    for (const a of args) {
      const t = parseFloat(a); const d = await grab(page, t);
      fs.writeFileSync(path.join(OUT, `still_${a}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
      console.log('still', a);
    }
  } else if (mode === 'video') {
    const workers = parseInt(args[0] || '4'); const fps = parseInt(args[1] || '24');
    const page0 = await openPage(browser, port);
    const total = await page0.evaluate(() => window.TOTAL); await page0.close();
    const from = parseFloat(args[2] || '0'), to = Math.min(total, parseFloat(args[3] || total));
    const nFrames = Math.round((to - from) * fps);
    const per = Math.ceil(nFrames / workers);
    const t0 = Date.now(); let done = 0;
    const parts = [];
    await Promise.all([...Array(workers).keys()].map(async w => {
      const a = w * per, b = Math.min(nFrames, a + per); if (a >= b) return;
      const file = path.join(OUT, `part_${w}.mp4`); parts[w] = file;
      const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', file], { stdio: ['pipe', 'inherit', 'inherit'] });
      const page = await openPage(browser, port);
      for (let f = a; f < b; f++) {
        const d = await grab(page, from + f / fps);
        const buf = Buffer.from(d.split(',')[1], 'base64');
        if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
        done++;
        if (done % 240 === 0) { const s = (Date.now() - t0) / 1000; console.log(`${done}/${nFrames} frames, ${(done / s).toFixed(1)} fps, eta ${((nFrames - done) / (done / s) / 60).toFixed(1)} min`); }
      }
      ff.stdin.end(); await new Promise(r => ff.on('close', r)); await page.close();
    }));
    const list = path.join(OUT, 'parts.txt');
    fs.writeFileSync(list, parts.filter(Boolean).map(p => `file '${p}'`).join('\n'));
    await new Promise(r => spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', path.join(OUT, 'video_silent.mp4')], { stdio: 'inherit' }).on('close', r));
    parts.filter(Boolean).forEach(p => fs.unlinkSync(p)); fs.unlinkSync(list);
    console.log('video done in', ((Date.now() - t0) / 60000).toFixed(1), 'min');
  }
  await browser.close(); srv.close();
})();
