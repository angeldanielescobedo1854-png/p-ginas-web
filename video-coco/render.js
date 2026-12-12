// Uso: HTML=escenas-scroll.html node render.js <salida_dir> [fps] [t1,t2,...]
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const out = process.argv[2], fps = +(process.argv[3]||30), only = process.argv[4];
  fs.mkdirSync(out, {recursive:true});
  const b = await chromium.launch({args:['--force-color-profile=srgb','--font-render-hinting=none']});
  const p = await b.newPage({viewport:{width:1920,height:1080}, deviceScaleFactor:1});
  p.on('pageerror', e => console.error('ERR', e.message));
  await p.goto('file://' + path.resolve(__dirname, process.env.HTML || 'escenas.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => window.READY || null);
  await p.waitForTimeout(500);
  const times = only ? only.split(',').map(Number) : Array.from({length: Math.round(18*fps)}, (_,i) => i/fps);
  const t0 = Date.now();
  for (let i=0;i<times.length;i++){
    const t = times[i], f = Math.round(t*fps);
    await p.evaluate(([t,f]) => render(t,f), [t,f]);
    await p.screenshot({path: path.join(out, only ? `t_${t.toFixed(2)}.png` : `f_${String(i).padStart(4,'0')}.png`), type:'png'});
    if (i%60===0) console.log(i, ((Date.now()-t0)/1000).toFixed(1)+'s');
  }
  await b.close();
})();
