import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = path.resolve('.');
const types = { '.html':'text/html', '.js':'text/javascript', '.png':'image/png', '.jpg':'image/jpeg', '.woff2':'font/woff2', '.json':'application/json' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); return; } s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); s.end(d); }); });
const port = 8000 + Number(process.env.WORKER || 0);
await new Promise(r => srv.listen(port, r));
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on('console', m => console.log('[page]', m.text())); page.on('pageerror', e => console.log('[err]', e.message));
await page.goto(`http://localhost:${port}/index.html`);
await page.waitForFunction(() => window.ready); await page.evaluate(() => window.ready);
const mode = process.argv[2];
if (mode === 'preview') {
  fs.mkdirSync('preview', { recursive: true });
  for (const t of process.argv.slice(3).map(Number)) {
    const t0 = Date.now(); await page.evaluate(t => window.renderAt(t), t);
    await page.screenshot({ path: `preview/t${t.toFixed(2)}.jpg`, type: 'jpeg', quality: 85 });
    console.log('t', t, Date.now() - t0, 'ms');
  }
} else {
  const fps = 30, total = Math.round(19 * fps), W = Number(process.env.WORKERS || 1), id = Number(process.env.WORKER || 0);
  fs.mkdirSync('frames', { recursive: true });
  for (let i = id; i < total; i += W) {
    const f = `frames/f${String(i).padStart(4, '0')}.jpg`; if (fs.existsSync(f)) continue;
    await page.evaluate(t => window.renderAt(t), i / fps);
    await page.screenshot({ path: f, type: 'jpeg', quality: 95 });
    if (i % 30 === id) console.log('frame', i);
  }
}
await browser.close(); srv.close();
