// node render.js <framesDir> <voice.wav> <out.mp4> [stills t1 t2 ...]
const http = require('http'), fs = require('fs'), path = require('path');
const { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const [framesDir, voice, outFile, mode, ...stillTimes] = process.argv.slice(2);
const FONTS = path.resolve(__dirname, '../../node_modules/@fontsource');
const TYPES = { '.html': 'text/html', '.jpg': 'image/jpeg', '.png': 'image/png', '.json': 'application/json', '.js': 'text/javascript', '.woff2': 'font/woff2' };

const srv = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  let p = u.startsWith('/frames/') ? path.join(framesDir, u.slice(8)) : u.startsWith('/fonts/') ? path.join(FONTS, u.slice(7)) : path.join(__dirname, u);
  if (!fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1080), height: +(process.env.VH || 1920) } });
  page.on('pageerror', e => console.error('pageerror', e.message));
  await page.goto(`http://127.0.0.1:${srv.address().port}/${process.env.PAGE || "edit.html"}`);
  await page.waitForFunction(() => window.ready === true);
  const n = +(process.env.N || fs.readdirSync(framesDir).filter(f => f.endsWith('.jpg')).length);   // N: total output frames when the page reuses source frames (preview)
  if (mode === 'stills') {
    for (const s of stillTimes) {
      const d = await page.evaluate(i => window.drawFrame(i), Math.round(parseFloat(s) * 30));
      fs.writeFileSync(path.join(path.dirname(outFile), `still_${s}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
    }
  } else {
    const silent = outFile.replace(/\.mp4$/, '_silent.mp4');
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) {
      const d = await page.evaluate(i => window.drawFrame(i), i);
      if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log('frame', i, '/', n);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log('video frames done');
  }
  await browser.close(); srv.close();
})();
