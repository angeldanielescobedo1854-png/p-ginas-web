// Video de Cocó Beauty Shop · Scroll. render(t) dibuja el cuadro exacto del segundo t.
(function(){
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const el = id => document.getElementById(id);
const cl = (v,a=0,b=1) => Math.min(b, Math.max(a, v));
const P = (t,a,b) => cl((t-a)/(b-a));
const lerp = (a,b,x) => a + (b-a)*x;
const E = {
  o3: x => 1 - Math.pow(1-x,3), o5: x => 1 - Math.pow(1-x,5), i3: x => x*x*x,
  io3: x => x < .5 ? 4*x*x*x : 1 - Math.pow(-2*x+2,3)/2,
  back: x => { const c1=1.9, c3=c1+1; return 1 + c3*Math.pow(x-1,3) + c1*Math.pow(x-1,2); },
  expoIn: x => x === 0 ? 0 : Math.pow(2, 10*x - 10),
};
function T(e, o){
  if (!e) return;
  const op = o.op === undefined ? 1 : o.op;
  e.style.transform = `translate3d(${o.x||0}px,${o.y||0}px,${o.z||0}px) rotateX(${o.rx||0}deg) rotateY(${o.ry||0}deg) rotateZ(${o.rz||0}deg) scale(${o.s===undefined?1:o.s})`;
  e.style.opacity = op;
  e.style.filter = o.blur > .05 ? `blur(${o.blur.toFixed(2)}px)` : 'none';
  e.style.visibility = op <= .002 ? 'hidden' : 'visible';
}
const show = (e, on) => { e.style.display = on ? '' : 'none'; };

// ---------- palabras ----------
function split(root){
  const walk = node => Array.from(node.childNodes).forEach(n => {
    if (n.nodeType === 3){
      const f = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach(p => {
        if (!p) return;
        if (/^\s+$/.test(p)) { f.appendChild(document.createTextNode(' ')); return; }
        const w = document.createElement('span'); w.className = 'w';
        const i = document.createElement('i'); i.textContent = p; w.appendChild(i); f.appendChild(w);
      });
      n.replaceWith(f);
    } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
  });
  walk(root);
  root.querySelectorAll('.w>i').forEach(i => { const tx = i.textContent; i.textContent = ''; Array.from(tx).forEach(c => { const s = document.createElement('span'); s.className = 'ch'; s.textContent = c; i.appendChild(s); }); });
  return Array.from(root.querySelectorAll('.ch'));
}
const W = {}; ['s2h','s3h','s4h','s5h','s6h'].forEach(id => W[id] = split(el(id)));
function words(list, t, start, stag, dur, y=115){
  // letras: aparecen una a una con desenfoque, subida suave y escala, sin recortes
  const st = stag * .28;
  list.forEach((c,i) => {
    const k = P(t, start + i*st, start + i*st + dur*1.1), e = E.o3(k);
    c.style.opacity = e.toFixed(3);
    c.style.transform = `translateY(${lerp(.32,0,E.o5(k))}em) scale(${lerp(1.25,1,E.o5(k))})`;
    c.style.filter = k < 1 ? `blur(${lerp(10,0,e).toFixed(2)}px)` : 'none';
  });
}

// ---------- cubos de fotos ----------
const BA = Array.from({length:12}, (_,i) => `scroll/ba/ba${String(i+1).padStart(2,'0')}.jpg`);
function cube(node, size, imgs){
  const h = size/2;
  const tf = [`rotateY(0deg)`,`rotateY(90deg)`,`rotateY(180deg)`,`rotateY(-90deg)`,`rotateX(90deg)`,`rotateX(-90deg)`];
  tf.forEach((r,i) => { const f = document.createElement('div'); f.className = 'f'; f.style.backgroundImage = `url(${imgs[i%imgs.length]})`; f.style.transform = `${r} translateZ(${h}px)`; node.appendChild(f); });
}
el('bigCard').style.backgroundImage = `url(${BA[3]})`;
const GAL = [BA[1],BA[4],BA[7],BA[10],BA[8]], GS = [];
GAL.forEach(src => { const d = document.createElement('div'); d.style.backgroundImage = `url(${src})`; el('galStrip').appendChild(d); GS.push(d); });
const GD = GAL.map(() => { const i = document.createElement('i'); el('galDots').appendChild(i); return i; });

// ---------- carrusel ----------
const LABELS = ["Oil Capilar","Japonés Tradicional","Baby Plus","Quetzalli","Cocoplex","Ultra Encerado","Japonés Progresivo","Karité","Óleo","Brasileño","Vitaminado","Infinity Brasileño"];
const reel = el('reel'); const CARDS = [];
for (let i=0;i<12;i++){
  const c = document.createElement('div'); c.className = 'card'; c.style.backgroundImage = `url(${BA[i]})`;
  c.innerHTML = `<span class="lbl">${LABELS[i]}</span>`; reel.appendChild(c); CARDS.push(c);
}

// ---------- calendario ----------
(function(){
  let h = ['Lun','Mar','Mié','Jue','Vie','Sáb','Dom'].map(d => `<div class="dw">${d}</div>`).join('') + '<div class="d"></div>';
  for (let d=1; d<=31; d++) h += `<div class="d${d<12?' off':''}" ${d===15?'id="d15"':''}>${d===15?'<span class="sel" id="sel15"></span>':''}<span>${d}</span></div>`;
  el('g7').innerHTML = h;
})();
function offsetIn(e, root){ let x=0,y=0,n=e; while (n && n !== root){ x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; } return {x,y,w:e.offsetWidth,h:e.offsetHeight}; }
let TAPS = null;
function taps(){
  if (TAPS) return TAPS; const root = $('.bk');
  TAPS = ['d15','tB','cBtn'].map(id => { const o = offsetIn(el(id), root); return [o.x + o.w/2, o.y + o.h/2]; });
  return TAPS;
}

// ---------- recursos ----------
const SPIN = Array.from({length:88}, (_,i) => { const im = new Image(); im.src = `scroll/spin/f${String(i).padStart(2,'0')}.webp`; return im; });
window.READY = Promise.all(SPIN.map(im => im.decode ? im.decode().catch(()=>{}) : Promise.resolve()));
const spinCtx = el('spin').getContext('2d');
const bg = el('bg').getContext('2d'), fx = el('fx').getContext('2d');
let seed = 11; const rnd = () => (seed = (seed*16807) % 2147483647) / 2147483647;
const PART = Array.from({length:150}, () => ({x:rnd(), y:rnd(), s:rnd()*.05+.015, r:rnd()*2.2+.5, f:rnd()*6.28, d:rnd()*.03-.015, big:rnd()<.12}));
const BURSTS = [{t:1.55,x:960,y:470,n:34,sp:560},{t:14.52,x:1400,y:430,n:26,sp:380},{t:15.5,x:960,y:420,n:46,sp:900}];
const BR = BURSTS.map(b => Array.from({length:b.n}, () => ({a:rnd()*6.283, v:(rnd()*.7+.3)*b.sp, r:rnd()*2.5+1.2, star:rnd()<.35})));
const chk = el('chk'), chkLen = chk.getTotalLength(); chk.style.strokeDasharray = chkLen;
const n1a = el('n1a').querySelector('path'), n1aLen = n1a.getTotalLength(); n1a.style.strokeDasharray = n1aLen;
const grain = el('grain').getContext('2d'), gImg = grain.createImageData(1000,580);
const oroStyle = document.createElement('style'); document.head.appendChild(oroStyle);

function star(c, x, y, r, a){
  c.save(); c.globalAlpha = a; c.translate(x,y);
  const g = c.createRadialGradient(0,0,0,0,0,r*3); g.addColorStop(0,'rgba(255,248,225,1)'); g.addColorStop(1,'rgba(246,220,147,0)');
  c.fillStyle = g; c.beginPath(); c.arc(0,0,r*3,0,6.283); c.fill(); c.fillStyle = '#fff8e1';
  for (let k=0;k<2;k++){ c.rotate(Math.PI/2*k); c.beginPath(); c.moveTo(-r*6,0); c.lineTo(0,-r*.5); c.lineTo(r*6,0); c.lineTo(0,r*.5); c.closePath(); c.fill(); }
  c.restore();
}
function blob(c,x,y,r,col,a){ if (a<=0) return; const g = c.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,`rgba(${col},${a})`); g.addColorStop(1,`rgba(${col},0)`); c.fillStyle = g; c.fillRect(x-r,y-r,2*r,2*r); }

function drawBg(t){
  bg.globalCompositeOperation = 'source-over'; bg.fillStyle = '#0b0908'; bg.fillRect(0,0,1920,1080);
  bg.globalCompositeOperation = 'lighter';
  const s1 = P(t,0,1.2) * (1 - P(t,2.7,3.1));
  blob(bg, 960, 480, 900, '217,164,65', .22*E.o3(s1));
  const on = P(t,2.9,3.4);
  blob(bg, 1450 + 160*Math.sin(t*.45), 300 + 120*Math.cos(t*.37), 820, '217,164,65', .18*on);
  blob(bg, 380 + 140*Math.cos(t*.41), 880, 700, '158,18,24', .14*on);
  // espresso cálido del carrusel
  const r4 = P(t,9.6,10.2) * (1 - P(t,12.8,13.3));
  blob(bg, 960, 380, 1200, '64,46,30', .55*r4);
  // haces de luz para agenda y cierre
  const rays = P(t,12.9,13.6);
  if (rays > 0){
    bg.save(); bg.translate(1350 - P(t,15.2,15.6)*390, -160);
    for (let i=0;i<7;i++){
      bg.save(); bg.rotate(-0.55 + i*0.18 + Math.sin(t*.6+i)*.05);
      const g = bg.createLinearGradient(0,0,0,1500); g.addColorStop(0,`rgba(246,220,147,${.10*rays})`); g.addColorStop(1,'rgba(246,220,147,0)');
      bg.fillStyle = g; bg.beginPath(); bg.moveTo(-8,0); bg.lineTo(8,0); bg.lineTo(70+i*6,1500); bg.lineTo(-70-i*6,1500); bg.closePath(); bg.fill(); bg.restore();
    }
    bg.restore();
  }
}

function creamState(t){
  const o = E.io3(P(t,6.08,6.62)), c = E.io3(P(t,9.62,10.12));
  const x = c > 0 ? 960 : 1440, y = 540;
  const r = o * 2300 * (1 - c) + (c > 0 ? 0 : 0);
  const edge = P(t,6.08,6.18)*(1-P(t,6.5,6.65)) + P(t,9.62,9.7)*(1-P(t,10.02,10.12));
  return {x, y, r: c > 0 ? lerp(1250, 0, c) : r, edge};
}

function drawFx(t){
  fx.clearRect(0,0,1920,1080); fx.globalCompositeOperation = 'lighter';
  const cs = creamState(t);
  if (cs.edge > 0 && cs.r > 2){
    fx.strokeStyle = `rgba(246,220,147,${.9*cs.edge})`; fx.lineWidth = 4; fx.beginPath(); fx.arc(cs.x,cs.y,cs.r,0,6.283); fx.stroke();
    fx.strokeStyle = `rgba(246,220,147,${.35*cs.edge})`; fx.lineWidth = 1.5; fx.beginPath(); fx.arc(cs.x,cs.y,cs.r+26,0,6.283); fx.stroke();
  }
  const dim = 1 - .85*(P(t,6.3,6.7)*(1-P(t,9.8,10.1)));
  PART.forEach(p => {
    const y = ((p.y - p.s*t) % 1 + 1) % 1, x = ((p.x + p.d*t + .02*Math.sin(t*.7+p.f)) % 1 + 1) % 1;
    const tw = (.35 + .65*Math.abs(Math.sin(t*1.6 + p.f))) * dim, X = x*1920, Y = y*1080;
    if (p.big){ blob(fx, X, Y, p.r*9, '246,220,147', .16*tw); }
    else { fx.fillStyle = `rgba(246,220,147,${.7*tw})`; fx.beginPath(); fx.arc(X,Y,p.r*.8,0,6.283); fx.fill(); }
  });
  BURSTS.forEach((b,k) => {
    const lt = t - b.t; if (lt < 0 || lt > 1.4) return;
    BR[k].forEach(q => {
      const d = q.v * E.o3(Math.min(1, lt/1.1)), a = 1 - lt/1.4;
      const x = b.x + Math.cos(q.a)*d, y = b.y + Math.sin(q.a)*d*.75 + 40*lt*lt;
      if (q.star) star(fx, x, y, q.r, a); else { fx.fillStyle = `rgba(255,236,180,${a})`; fx.beginPath(); fx.arc(x,y,q.r,0,6.283); fx.fill(); }
    });
  });
  fx.globalCompositeOperation = 'source-over';
}
function drawGrain(f){
  const d = gImg.data; let s = (f*9301 + 49297) % 233280;
  for (let i=0;i<d.length;i+=4){ s = (s*9301 + 49297) % 233280; const v = (s/233280)*255; d[i]=d[i+1]=d[i+2]=v; d[i+3]=255; }
  grain.putImageData(gImg,0,0);
}
function glare(ph, ry){ ph.querySelectorAll('.glare').forEach(g => g.style.setProperty('--g', (55 - ry*1.6) + '%')); }
const S = {s1:el('s1'), s2:el('s2'), s3:el('s3'), s4:el('s4'), s5:el('s5'), s6:el('s6')};
const r2 = $$('#ph2 .r2'), c6 = $$('.c6'), TABS = $$('#tabs span');
const CMD = 'Cabello lacio por meses, sin plancha diaria';

window.render = function(t, frame){
  let sx = 0, sy = 0;
  [3.0, 10.0, 15.5].forEach(h => { const d = t - h; if (d >= 0 && d < .45){ const a = 9*(1-d/.45); sx += a*Math.sin(d*70); sy += a*.6*Math.cos(d*55); } });
  Object.values(S).forEach(s => s.style.transform = `translate(${sx}px,${sy}px)`);
  oroStyle.textContent = `.cta,.mcta{background-position:${(100 - ((t*40) % 100)).toFixed(1)}% 0} .oro-t{background-position:${(100 - ((t*22) % 100)).toFixed(1)}% 0}`;
  drawBg(t); drawFx(t); drawGrain(frame||0);
  el('grain').style.transform = `translate(${(frame*13)%40-20}px,${(frame*7)%40-20}px)`;
  const fl = Math.max(Math.exp(-Math.pow((t-3.0)/.09,2))*.85, Math.exp(-Math.pow((t-10.02)/.08,2))*.3, Math.exp(-Math.pow((t-15.5)/.1,2))*.95);
  el('flash').style.opacity = fl.toFixed(3);

  // crema
  const cs = creamState(t), clip = `circle(${cs.r.toFixed(1)}px at ${cs.x}px ${cs.y}px)`;
  const creamOn = cs.r > 1; show(el('cream'), creamOn); el('cream').style.clipPath = clip;

  // ===== 1 =====
  show(S.s1, t < 3.25);
  if (t < 3.25){
    const rv = E.io3(P(t,.15,1.35));
    el('s1img').style.opacity = E.o3(rv).toFixed(3);
    const ex = E.expoIn(P(t,2.62,3.08));
    T(el('s1logo'), {s: lerp(1.22,1,E.o5(P(t,.1,1.6))) * lerp(1,1.03,P(t,1.6,2.6)) * (1 + ex*3), blur: lerp(22,0,E.o3(P(t,.15,1.3))) + ex*16, op: 1 - P(t,2.88,3.08)});
    el('s1shine').style.backgroundPosition = (100 - 100*E.io3(P(t,1.45,2.15))) + '% 0';
    const k = E.o3(P(t,1.1,1.8)); T(el('s1k'), {op: k*(1-P(t,2.6,2.85)), y: lerp(16,0,k)}); el('s1k').style.letterSpacing = lerp(.9,.36,k)+'em';
    const lc = E.o3(P(t,1.5,2.1)); T(el('s1loc'), {op: lc*(1-P(t,2.6,2.85)), y: lerp(16,0,lc)});
    const bd = P(t,.9,1.4); T(el('s1badge'), {op: E.o3(P(t,.9,1.05))*(1-P(t,2.6,2.9)), s: lerp(.3,1,E.back(bd)), rz: 0});
    el('s1badge').querySelector('svg').style.transform = `rotate(${t*30}deg)`;
  }

  // ===== 2 =====
  const on2 = t > 2.92 && t < 6.75; show(S.s2, on2);
  if (on2){
    const lt = t - 3;
    const en = E.o5(P(lt,0,1.05)), ex = E.io3(P(lt,3.1,3.6));
    const ry = lerp(-70,-18,en) + 5*Math.sin(lt*1.2)*en;
    T(el('ph2'), {x: lerp(760,0,en), y: 12*Math.sin(lt*1.7) + lerp(160,0,en), z: lerp(-1000,0,en) + ex*400, ry, rx: lerp(22,6,en), rz: lerp(10,-2,en)});
    glare(el('ph2'), ry);
    r2.forEach((r,i) => { const k = E.o5(P(lt,.25+i*.1,.85+i*.1)); r.style.opacity = k; r.style.translate = `0 ${lerp(24,0,k)}px`; });
    // galería: cada foto se desliza a la siguiente con zoom lento
    const gp = Math.max(0, lt - .6) / .62, gi = Math.floor(gp), gf = E.io3(cl((gp - gi) / .45));
    GS.forEach((d,i) => { const rel = i - gi - gf; d.style.transform = `translateX(${rel*100}%) scale(${1.12 - .08*cl(1-Math.abs(rel))})`; d.style.opacity = Math.abs(rel) < 1.01 ? 1 : 0; });
    GD.forEach((d,i) => { const on = cl(1 - Math.abs(i - gi - gf)); d.style.width = (6 + 12*on) + 'px'; d.style.background = on > .5 ? '#d9a441' : 'rgba(255,255,255,.55)'; });
    const k = E.o5(P(lt,.15,.6)); T(el('s2k'), {op: k, x: lerp(-40,0,k)}); el('s2k').style.letterSpacing = lerp(.7,.36,k)+'em';
    words(W.s2h, lt, .28, .09, .7);
    const c = P(lt,1.05,1.5); T(el('s2cta'), {op: E.o3(P(lt,1.05,1.2)), s: lerp(.4,1,E.back(c))});
    el('s2line').style.transform = `scaleX(${E.io3(P(lt,1.3,2.0))})`;
    const tx = E.i3(P(lt,3.0,3.45)); T(el('s2text'), {x: -tx*160, op: 1 - tx, blur: tx*10});
    const cb = E.o5(P(lt,.7,1.5));
    T(el('bigCard'), {op: cb*(1-tx), x: lerp(-120,0,cb), y: 12*Math.sin(lt*1.5) - tx*80, s: lerp(.85,1,cb)});
  }

  // ===== 3 =====
  const on3 = creamOn; show(S.s3, on3); S.s3.style.clipPath = clip;
  if (on3){
    const lt = t - 6.5;
    const fi = ((Math.floor((t - 6.3)*26) % 88) + 88) % 88;
    spinCtx.fillStyle = '#fff'; spinCtx.fillRect(0,0,711,749); spinCtx.drawImage(SPIN[fi], 0, 0, 711, 749);
    const sp = E.o5(P(lt,-.3,.8)); T(el('spin'), {s: lerp(.9,1,sp) * (1 - .25*E.i3(P(t,9.6,10.1))), op: 1});
    const k = E.o5(P(lt,.2,.6)); T(el('s3k'), {op: k, x: lerp(-30,0,k)}); el('s3k').style.letterSpacing = lerp(.7,.36,k)+'em';
    words(W.s3h, lt, .3, .1, .7);
    [['say1',1.0,1.8],['say2',1.8,2.6],['say3',2.6,3.4]].forEach(([id,a,b]) => {
      const i = E.o5(P(lt,a,a+.45)), o = E.i3(P(lt,b-.32,b-.02));
      T(el(id), {op: i*(1-o), y: lerp(50,0,i) - o*50, blur: (1-i)*6 + o*6});
    });
    const st = P(lt,1.4,1.9); T(el('stamp'), {op: E.o3(P(lt,1.4,1.55)), s: lerp(.2,1,E.back(st)), y: 10*Math.sin(lt*2)});
    el('stamp').querySelector('svg').style.transform = `rotate(${t*35}deg)`;
    const pe = E.o5(P(lt,.25,1.15)), ry = lerp(-60,-14,pe) + 4*Math.sin(lt*1.3);
    T(el('ph3'), {x: lerp(600,0,pe), y: lerp(200,40,pe) + 10*Math.sin(lt*1.6), z: lerp(-600,-120,pe), ry, rx: lerp(18,4,pe), rz: lerp(8,2,pe), s: .82});
    glare(el('ph3'), ry);
    el('ph3scroll').style.transform = `translateY(${-650*E.io3(P(lt,1.75,2.75))}px)`;
  }

  // ===== 4 =====
  const on4 = t > 9.9 && t < 13.25; show(S.s4, on4);
  if (on4){
    const lt = t - 10;
    const drift = lerp(10,-14,(t-9.9)/3.35), ex = E.i3(P(lt,2.6,3.15));
    CARDS.forEach((c,i) => {
      const a = (i - 5.5)*17 + drift, ar = a*Math.PI/180, R = 1250;
      const en = E.o5(P(lt, -.08 + Math.abs(i-5.5)*.05, .62 + Math.abs(i-5.5)*.05));
      const x = R*Math.sin(ar), z = R*(1 - Math.cos(ar))*.85 - 380;
      T(c, {x: x * (1 + ex*.6), z: z + lerp(-1400,0,en) + ex*900, ry: -a, op: en*(Math.abs(a) < 80 ? 1 : 0) * (1-ex), blur: ex*6});
      c.style.setProperty('--gl', `${lerp(-100,100,P(lt, .6+i*.12, 1.3+i*.12))}%`);
    });
    const pl = E.o5(P(lt,.1,.5)); T(el('s4pill'), {op: pl*(1-ex), y: lerp(-20,0,pl)});
    words(W.s4h, lt, .2, .1, .7);
    T(el('s4h'), {op: 1-ex, y: -ex*60});
    const sb = E.o5(P(lt,.7,1.2)); T(el('s4sub'), {op: sb*(1-ex), y: lerp(20,0,sb)});
    const n1 = E.o5(P(lt,1.0,1.4)); T(el('n1'), {op: n1*(1-ex), s: lerp(.6,1,E.back(P(lt,1.0,1.4))), rz: 7});
    const fb = P(lt,1.75,2.15); T(el('fb'), {op: E.o3(P(lt,1.75,1.9))*(1-ex), s: lerp(.4,1,E.back(fb)), y: 6*Math.sin(Math.max(0,lt-2.15)*4)});
    n1a.style.strokeDashoffset = n1aLen*(1 - E.io3(P(lt,1.25,1.8))); el('n1a').style.opacity = 1-ex;
    const ct = P(lt,1.7,2.1); T(el('s4cta'), {op: E.o3(P(lt,1.7,1.85))*(1-ex), s: lerp(.4,1,E.back(ct))});
    const rg = ((lt - 1.9) % 1.4 + 1.4) % 1.4 / 1.4;
    T(el('s4ring'), {op: (lt>1.9 ? .9*(1-rg) : 0)*(1-ex), s: 1 + rg*.25});
    T(el('n2'), {op: E.o5(P(lt,2.0,2.35))*(1-ex), x: lerp(-30,0,E.o5(P(lt,2.0,2.35)))});
  }

  // ===== 5 =====
  const on5 = t > 12.6 && t < 15.75; show(S.s5, on5);
  if (on5){
    const lt = t - 13;
    const en = E.o5(P(lt,-.35,.55)), out = E.i3(P(lt,2.15,2.55));
    const ry = lerp(30,-16,en) + 4*Math.sin(lt*1.1);
    T(el('ph5'), {x: -out*440, y: lerp(900,0,en) + 10*Math.sin(lt*1.6), z: lerp(-500,0,en) + out*1500, rx: lerp(-35,4,en), ry: ry*(1-out), rz: lerp(-10,0,en), op: 1 - P(lt,2.4,2.55), blur: out*10});
    glare(el('ph5'), ry);
    const lg = E.o5(P(lt,-.1,.4)); T(el('s5logo'), {op: lg, x: lerp(-40,0,lg)});
    words(W.s5h, lt, .1, .08, .6);
    TABS.forEach((s,i) => { const k = E.o5(P(lt,.35+i*.05,.75+i*.05)); s.style.opacity = k; s.style.translate = `0 ${lerp(16,0,k)}px`; });
    const act = Math.floor(cl((lt - .7)/.3, 0, 99)) % TABS.length;
    TABS.forEach((s,i) => { s.classList.toggle('on', lt > .7 && i === act); s.style.setProperty('--u', lt > .7 && i === act ? E.o3(cl(((lt-.7) % .3)/.15)) : 0); });
    const n = Math.round(CMD.length * P(lt,.75,1.75)); el('cmdT').textContent = CMD.slice(0, n);
    el('caret').style.opacity = (Math.floor(t*4) % 2) ? 1 : .2;
    T(el('cmd'), {op: E.o3(P(lt,.6,.8))});
    const kt = P(lt,1.6,2.05); T(el('kit'), {op: E.o3(P(lt,1.6,1.75))*(1-out), s: lerp(.5,1,E.back(kt)), ry: lerp(-40,8,E.o5(kt)) + 3*Math.sin(lt*2), rx: 4});
    T(el('s5text'), {x: -out*200, op: 1 - out, blur: out*12});
    // toques en la agenda
    const tp = taps(), tT = [.75,1.1,1.42];
    const sel = P(lt,.8,1.05); el('sel15').style.transform = `scale(${E.back(sel)})`; el('d15').lastChild.style.color = sel > .3 ? '#0b0908' : '';
    el('tB').classList.toggle('on', lt > 1.13);
    el('cBtn').style.transform = `scale(${1 - .07*Math.exp(-Math.pow((lt-1.44)/.06,2))})`;
    let cur = null; tT.forEach((tt,i) => { if (lt > tt - .22 && lt < tt + .32) cur = [i, lt - tt]; });
    const tap = el('tap');
    if (cur){ const [i,d] = cur; tap.style.left = tp[i][0]+'px'; tap.style.top = tp[i][1]+'px';
      if (d < 0) T(tap, {op: E.o3(P(d,-.22,-.1))*.9, s: lerp(1.5,1,E.o3(P(d,-.22,0)))}); else T(tap, {op: .9*(1-d/.32), s: 1 + d*3}); }
    else T(tap, {op: 0});
    const ok = P(lt,1.5,1.8); show(el('okS'), lt > 1.49); el('okS').style.opacity = E.o3(ok);
    el('okS').querySelector('.cir').style.transform = `scale(${lerp(.3,1,E.back(ok))})`;
    chk.style.strokeDashoffset = chkLen*(1 - E.io3(P(lt,1.58,1.88)));
    el('okS').querySelector('h3').style.opacity = E.o3(P(lt,1.7,1.95));
    el('okS').querySelector('p').style.opacity = E.o3(P(lt,1.8,2.05));
  }

  // ===== 6 =====
  const on6 = t > 15.38; show(S.s6, on6);
  if (on6){
    const lt = t - 15.5;
    const lg = E.o5(P(lt,-.1,.8));
    T(el('s6logo'), {s: lerp(1.5,1,lg), op: E.o3(P(lt,-.1,.25)), blur: lerp(20,0,lg)});
    el('s6shine').style.backgroundPosition = (100 - 100*E.io3(P(lt,1.5,2.1))) + '% 0';
    words(W.s6h, lt, .55, .07, .6);
    const ct = P(lt,.95,1.4); T(el('s6cta'), {op: E.o3(P(lt,.95,1.1)), s: lerp(.4,1,E.back(ct)) * (1 + .02*Math.sin(Math.max(0,lt-1.4)*6))});
    c6.forEach((c,i) => { const k = E.o5(P(lt,1.15+i*.15,1.7+i*.15)); c.style.opacity = k; c.style.translate = `0 ${lerp(36,0,k)}px`; });
    const bd = P(lt,.4,.9); T(el('s6badge'), {op: E.o3(P(lt,.4,.55)), s: lerp(.3,1,E.back(bd))});
    el('s6badge').querySelector('svg').style.transform = `rotate(${t*30}deg)`;
    S.s6.style.transform += ` scale(${lerp(1,1.035,E.io3(P(lt,0,2.5)))})`;
    el('stage').style.opacity = 1 - P(t,17.72,17.98);
  }
};
})();
