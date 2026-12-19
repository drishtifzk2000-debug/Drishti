// Usage: node render_video.js <build_dir> [--stills t1,t2,...]
// Renders scene.html frame-by-frame with Playwright and pipes JPEG frames to ffmpeg.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');

(async () => {
  const build = process.argv[2];
  const stillsArg = process.argv.indexOf('--stills');
  const TL = JSON.parse(fs.readFileSync(path.join(build, 'timeline.json'), 'utf8'));
  for (const l of TL.lines) l.env = l.env; // keep envelopes
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
  await page.goto('file://' + path.join(__dirname, 'scene.html'));
  await page.evaluate(tl => { window.TL = tl; }, TL);
  await page.evaluate(() => document.fonts.ready);
  const stage = await page.$('#stage');

  if (stillsArg > 0) {
    const times = process.argv[stillsArg + 1].split(',').map(Number);
    for (const t of times) {
      await page.evaluate(t => window.renderFrame(t), t);
      await stage.screenshot({ path: path.join(build, `still_${t.toFixed(2)}.png`) });
    }
    await browser.close();
    return;
  }

  const fps = TL.fps, n = Math.ceil(TL.total * fps);
  const out = path.join(build, 'video_noaudio.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    await page.evaluate(t => window.renderFrame(t), i / fps);
    const buf = await stage.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.log(`frame ${i}/${n} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log('done', out);
})();
