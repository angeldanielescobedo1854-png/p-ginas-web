// Uso:
//   node render.js preview 0.5 4.6 7 ...   -> PNG sueltos en ./preview/
//   node render.js cues                     -> cues.json (marcas de sonido)
//   node render.js video [fps]              -> frames por tubería a FFmpeg -> out/video.mp4 (sin audio)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

(async () => {
  const [mode, ...args] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 600, height: 1000 } });
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  await page.goto('file://' + path.join(__dirname, 'scene.html'));
  await page.evaluate(() => window.ready);
  const grab = async t => {
    const url = await page.evaluate(t => { window.render(t); return document.getElementById('c').toDataURL('image/png'); }, t);
    return Buffer.from(url.split(',')[1], 'base64');
  };
  if (mode === 'preview') {
    fs.mkdirSync(path.join(__dirname, 'preview'), { recursive: true });
    for (const a of args) fs.writeFileSync(path.join(__dirname, 'preview', `f_${(+a).toFixed(2).padStart(6, '0')}.png`), await grab(+a));
  } else if (mode === 'cues') {
    const cues = await page.evaluate(() => window.getCues());
    fs.writeFileSync(path.join(__dirname, 'cues.json'), JSON.stringify(cues, null, 1));
    console.log(JSON.stringify(cues));
  } else if (mode === 'video') {
    const fps = +(args[0] || 60), total = Math.round(40 * fps);
    fs.mkdirSync(path.join(__dirname, 'out'), { recursive: true });
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(__dirname, 'out', 'video.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now();
    for (let i = 0; i < total; i++) {
      const png = await grab(i / fps);
      if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 120 === 0) console.log(`frame ${i}/${total}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
    console.log('video listo', ((Date.now() - t0) / 1000).toFixed(0) + 's');
  }
  await browser.close();
})();
