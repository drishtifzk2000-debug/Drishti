// Screenshots every .slide in each dinNN.html to dinNN/slide-K.png at exactly 1080x1350.
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
(async () => {
  const dir = __dirname; const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  for (const f of fs.readdirSync(dir).filter(x => /^din\d+\.html$/.test(x)).sort()) {
    const day = f.replace('.html', ''); const out = path.join(dir, day); fs.mkdirSync(out, { recursive: true });
    await p.goto('file://' + path.join(dir, f)); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
    const slides = await p.$$('.page');
    for (let i = 0; i < slides.length; i++) {
      const over = await slides[i].evaluate(e => { const m = e.querySelector('.body'); return m.scrollHeight > m.clientHeight + 2 ? m.scrollHeight - m.clientHeight : 0; });
      if (over) console.log('OVERFLOW', day, i + 1, over + 'px');
      await slides[i].screenshot({ path: path.join(out, `page-${i + 1}.png`) });
    }
    console.log(day, slides.length, 'slides');
  }
  await b.close();
})();
