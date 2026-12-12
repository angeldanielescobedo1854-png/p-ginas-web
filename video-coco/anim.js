// Animación determinista: render(t) dibuja el cuadro exacto del segundo t.
(function(){
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const cl = (v,a=0,b=1) => Math.min(b, Math.max(a, v));
const P = (t,a,b) => cl((t-a)/(b-a));
const lerp = (a,b,x) => a + (b-a)*x;
const E = {
  o3: x => 1 - Math.pow(1-x,3),
  o5: x => 1 - Math.pow(1-x,5),
  i3: x => x*x*x,
  io3: x => x < .5 ? 4*x*x*x : 1 - Math.pow(-2*x+2,3)/2,
  io5: x => x < .5 ? 16*Math.pow(x,5) : 1 - Math.pow(-2*x+2,5)/2,
  back: x => { const c1=1.9, c3=c1+1; return 1 + c3*Math.pow(x-1,3) + c1*Math.pow(x-1,2); },
  expoIn: x => x === 0 ? 0 : Math.pow(2, 10*x - 10),
  bounce: x => { const n=7.5625,d=2.75; if(x<1/d) return n*x*x; if(x<2/d) return n*(x-=1.5/d)*x+.75; if(x<2.5/d) return n*(x-=2.25/d)*x+.9375; return n*(x-=2.625/d)*x+.984375; },
};

function T(el, o){
  if (!el) return;
  const op = o.op === undefined ? 1 : o.op;
  el.style.transform = `translate3d(${o.x||0}px,${o.y||0}px,${o.z||0}px) rotateX(${o.rx||0}deg) rotateY(${o.ry||0}deg) rotateZ(${o.rz||0}deg) scale(${o.s===undefined?1:o.s})`;
  el.style.opacity = op;
  el.style.filter = o.blur > .05 ? `blur(${o.blur.toFixed(2)}px)` : 'none';
  el.style.visibility = op <= .002 ? 'hidden' : 'visible';
}
function show(el, on){ el.style.display = on ? '' : 'none'; }

// ---------- separar palabras para revelarlas ----------
function split(el){
  const walk = node => {
    Array.from(node.childNodes).forEach(n => {
      if (n.nodeType === 3){
        const frag = document.createDocumentFragment();
        const gold = n.parentElement.closest('.oro');
        n.textContent.split(/(\s+)/).forEach(part => {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(' ')); return; }
          const w = document.createElement('span'); w.className = 'w';
          const i = document.createElement('i'); i.textContent = part;
          if (gold) i.className = 'oro';
          w.appendChild(i); frag.appendChild(w);
        });
        n.replaceWith(frag);
      } else if (n.nodeType === 1) walk(n);
    });
  };
  walk(el);
  el.querySelectorAll('.oro').forEach(o => { if (o.tagName !== 'I') o.classList.remove('oro'); });
  return Array.from(el.querySelectorAll('.w>i'));
}
const W = {};
['#s2h','#s3h','#s4h','#s5h','#s6tag'].forEach(id => W[id] = split($(id)));

function words(list, t, start, stag, dur, opt={}){
  list.forEach((w,i) => {
    const k = P(t, start + i*stag, start + i*stag + dur);
    const e = (opt.ease || E.o5)(k);
    const y = lerp(opt.y === undefined ? 115 : opt.y, 0, e);
    const r = lerp(opt.r === undefined ? 7 : opt.r, 0, e);
    w.style.transform = `translateY(${y}%) rotate(${r}deg)`;
    w.style.opacity = opt.fade ? E.o3(k) : 1;
  });
}
function wordsOut(list, t, start, stag, dur){
  list.forEach((w,i) => {
    const k = E.i3(P(t, start + i*stag, start + i*stag + dur));
    if (k > 0) w.style.transform = `translateY(${k*-115}%)`;
  });
}

// ---------- calendario ----------
(function(){
  const g = $('#grid7');
  let h = ['L','M','M','J','V','S','D'].map(d => `<div class="dw">${d}</div>`).join('');
  h += '<div class="d"></div>';
  for (let d=1; d<=31; d++) h += `<div class="d${d<11?' off':''}" ${d===15?'id="d15"':''}>${d===15?'<span class="sel" id="sel15"></span>':''}<span style="position:relative">${d}</span></div>`;
  g.innerHTML = h;
})();

function offsetIn(el, root){
  let x = 0, y = 0, n = el;
  while (n && n !== root){ x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
  return {x, y, w: el.offsetWidth, h: el.offsetHeight};
}
const book = $('.book');
let TAPS = null;
function tapPos(){
  if (TAPS) return TAPS;
  const a = offsetIn($('#d15'), book), b = offsetIn($('#hB'), book), c = offsetIn($('#cBtn'), book);
  TAPS = [[a.x+a.w/2, a.y+a.h/2], [b.x+b.w/2, b.y+b.h/2], [c.x+c.w/2, c.y+c.h/2]];
  return TAPS;
}

// ---------- recursos de dibujo ----------
const bg = $('#bg').getContext('2d'), fx = $('#fx').getContext('2d');
let seed = 7; const rnd = () => (seed = (seed*16807) % 2147483647) / 2147483647;
const PART = Array.from({length:170}, () => ({x:rnd(), y:rnd(), s:rnd()*.05+.015, r:rnd()*2.2+.5, f:rnd()*6.28, d:rnd()*.03-.015, big:rnd()<.12}));
const BURSTS = [
  {t:1.62, x:960, y:500, n:34, sp:520},
  {t:14.52, x:1390, y:430, n:26, sp:380},
  {t:15.5, x:960, y:420, n:46, sp:900},
];
const BR = BURSTS.map(b => Array.from({length:b.n}, () => ({a:rnd()*6.283, v:(rnd()*.7+.3)*b.sp, r:rnd()*2.5+1.2, star:rnd()<.35})));
const swLine = $('#s1swLine'), swLen = swLine.getTotalLength();
swLine.style.strokeDasharray = swLen;
const chk = $('#chk'), chkLen = chk.getTotalLength(); chk.style.strokeDasharray = chkLen;
const oroStyle = document.createElement('style'); document.head.appendChild(oroStyle);
const grain = $('#grain').getContext('2d'); const gImg = grain.createImageData(1000,580);

function star(c, x, y, r, a){
  c.save(); c.globalAlpha = a; c.translate(x,y);
  const g = c.createRadialGradient(0,0,0,0,0,r*3); g.addColorStop(0,'rgba(255,248,225,1)'); g.addColorStop(1,'rgba(246,220,147,0)');
  c.fillStyle = g; c.beginPath(); c.arc(0,0,r*3,0,6.283); c.fill();
  c.fillStyle = '#fff8e1';
  for (let k=0;k<2;k++){ c.rotate(Math.PI/2*k); c.beginPath(); c.moveTo(-r*6,0); c.lineTo(0,-r*.5); c.lineTo(r*6,0); c.lineTo(0,r*.5); c.closePath(); c.fill(); }
  c.restore();
}

function drawBg(t){
  bg.globalCompositeOperation = 'source-over';
  bg.fillStyle = '#0b0908'; bg.fillRect(0,0,1920,1080);
  bg.globalCompositeOperation = 'lighter';
  const blob = (x,y,r,col,a) => { if (a<=0) return; const g = bg.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,`rgba(${col},${a})`); g.addColorStop(1,`rgba(${col},0)`); bg.fillStyle = g; bg.fillRect(x-r,y-r,2*r,2*r); };
  // Escena 1: brillo central que nace con el logo
  const s1 = P(t,0,1.4) * (1 - P(t,2.7,3.1));
  blob(960, 520, 900, '217,164,65', .26*E.o3(s1));
  blob(960, 560, 420, '216,31,38', .14*s1);
  // Brillos que se mueven en las demás escenas
  const on = P(t,2.9,3.4);
  blob(1450 + 160*Math.sin(t*.45), 300 + 120*Math.cos(t*.37), 820, '217,164,65', .22*on);
  blob(380 + 140*Math.cos(t*.41), 880 + 60*Math.sin(t*.5), 700, '216,31,38', .15*on);
  blob(960 + 300*Math.sin(t*.25+1), 540, 1100, '138,90,23', .10*on);
  // Haces de luz (escenas 5 y 6)
  const rays = P(t,12.9,13.6);
  if (rays > 0){
    bg.save(); bg.translate(1300 - P(t,15.2,15.6)*340, -160);
    for (let i=0;i<7;i++){
      const a = -0.55 + i*0.18 + Math.sin(t*.6 + i)*.05;
      bg.save(); bg.rotate(a);
      const g = bg.createLinearGradient(0,0,0,1500); g.addColorStop(0,`rgba(246,220,147,${.11*rays})`); g.addColorStop(1,'rgba(246,220,147,0)');
      bg.fillStyle = g; bg.beginPath(); bg.moveTo(-8,0); bg.lineTo(8,0); bg.lineTo(70+i*6,1500); bg.lineTo(-70-i*6,1500); bg.closePath(); bg.fill();
      bg.restore();
    }
    bg.restore();
  }
}

function drawFx(t){
  fx.clearRect(0,0,1920,1080);
  fx.globalCompositeOperation = 'lighter';
  // anillos dorados en el borde del iris rojo
  const ir = irisState(t);
  if (ir.r > 2 && ir.r < 2300 && ir.edge > 0){
    fx.strokeStyle = `rgba(246,220,147,${.9*ir.edge})`; fx.lineWidth = 4;
    fx.beginPath(); fx.arc(ir.x, ir.y, ir.r, 0, 6.283); fx.stroke();
    fx.strokeStyle = `rgba(246,220,147,${.35*ir.edge})`; fx.lineWidth = 1.5;
    fx.beginPath(); fx.arc(ir.x, ir.y, ir.r + 26, 0, 6.283); fx.stroke();
  }
  // anillos de la promoción
  const pr = P(t,10.05,10.6) * (1 - P(t,12.8,13.2));
  if (pr > 0){
    for (let i=0;i<5;i++){
      const ph = ((t-10)*0.32 + i/5) % 1;
      fx.strokeStyle = `rgba(246,220,147,${.42*pr*(1-ph)})`; fx.lineWidth = 2;
      fx.beginPath(); fx.arc(1390, 540, 260 + ph*900, 0, 6.283); fx.stroke();
    }
  }
  // polvo dorado
  PART.forEach((p,i) => {
    let y = ((p.y - p.s*t) % 1 + 1) % 1, x = ((p.x + p.d*t + .02*Math.sin(t*.7+p.f)) % 1 + 1) % 1;
    const tw = .35 + .65*Math.abs(Math.sin(t*1.6 + p.f));
    const X = x*1920, Y = y*1080;
    if (p.big){
      const g = fx.createRadialGradient(X,Y,0,X,Y,p.r*9); g.addColorStop(0,`rgba(246,220,147,${.16*tw})`); g.addColorStop(1,'rgba(246,220,147,0)');
      fx.fillStyle = g; fx.fillRect(X-p.r*9,Y-p.r*9,p.r*18,p.r*18);
    } else {
      fx.fillStyle = `rgba(246,220,147,${.7*tw})`; fx.beginPath(); fx.arc(X,Y,p.r*.8,0,6.283); fx.fill();
    }
  });
  // destellos
  BURSTS.forEach((b,k) => {
    const lt = t - b.t; if (lt < 0 || lt > 1.4) return;
    BR[k].forEach(q => {
      const d = q.v * E.o3(Math.min(1, lt/1.1));
      const a = (1 - lt/1.4);
      const x = b.x + Math.cos(q.a)*d, y = b.y + Math.sin(q.a)*d*.75 + 40*lt*lt;
      if (q.star) star(fx, x, y, q.r, a);
      else { fx.fillStyle = `rgba(255,236,180,${a})`; fx.beginPath(); fx.arc(x,y,q.r,0,6.283); fx.fill(); }
    });
  });
  // estrellas fijas que titilan sobre el logo inicial y el cierre
  const tw1 = P(t,1.55,1.75) * (1-P(t,2.3,2.7));
  if (tw1>0){ star(fx, 1305, 330, 3.2, tw1*(.6+.4*Math.sin(t*9))); star(fx, 640, 700, 2.4, tw1*(.6+.4*Math.cos(t*7))); }
  // barrido de luz sobre el logo final
  const sw = P(t,17.0,17.6);
  if (sw > 0 && sw < 1){
    const x = lerp(400, 1600, E.io3(sw));
    fx.save(); fx.translate(x, 330); fx.rotate(.35);
    const g = fx.createLinearGradient(-90,0,90,0); g.addColorStop(0,'rgba(255,240,200,0)'); g.addColorStop(.5,'rgba(255,240,200,.32)'); g.addColorStop(1,'rgba(255,240,200,0)');
    fx.fillStyle = g; fx.fillRect(-90,-420,180,840); fx.restore();
  }
  fx.globalCompositeOperation = 'source-over';
}

function irisState(t){
  // se abre desde el centro (S3→S4) y se cierra hacia el teléfono (S4→S5)
  const o = E.io3(P(t,9.68,10.22)), c = E.io3(P(t,12.88,13.42));
  const x = lerp(960, 1390, E.io3(P(t,10.0,11.0))), y = 540;
  let r = o * 1750 * (1 - c);
  const edge = (P(t,9.68,9.8) * (1-P(t,10.12,10.3))) + (P(t,12.9,13.0) * (1-P(t,13.32,13.42)));
  return {x, y, r, edge};
}

function drawGrain(f){
  const d = gImg.data; let s = (f*9301 + 49297) % 233280;
  for (let i=0;i<d.length;i+=4){ s = (s*9301 + 49297) % 233280; const v = (s/233280)*255; d[i]=d[i+1]=d[i+2]=v; d[i+3]=255; }
  grain.putImageData(gImg,0,0);
}

// ---------- elementos ----------
const el = id => document.getElementById(id);
const S = {s1:el('s1'), s2:el('s2'), s3:el('s3'), s45:el('s45'), s6:el('s6')};
const letters = $$('#s1coco span');
letters.forEach(l => { l.style.display='inline-block'; l.style.background='linear-gradient(100deg,#d81f26 0%,#d81f26 42%,#ffd3c2 50%,#d81f26 58%,#d81f26 100%)'; l.style.backgroundSize='320% 100%'; l.style.webkitBackgroundClip='text'; l.style.backgroundClip='text'; l.style.color='transparent'; l.style.filter='drop-shadow(0 4px 0 #5a0a0d)'; l.style.transformOrigin='50% 100%'; });
const r2 = $$('#heroApp .r2'), s3c = $$('.s3c'), p3 = $$('.p3'), b5 = $$('.b5'), c6 = $$('.c6');

function phoneGlare(ph, ry){ ph.querySelectorAll('.glare').forEach(g => g.style.setProperty('--g', (55 - ry*1.6) + '%')); }
const fmtMil = v => v >= 12 ? '12 mil' : Math.floor(v) + ' mil';

window.render = function(t, frame){
  // sacudida de cámara en los impactos
  let sx = 0, sy = 0;
  [3.0, 10.0, 15.5].forEach(h => { const d = t - h; if (d >= 0 && d < .45){ const a = 9*(1-d/.45); sx += a*Math.sin(d*70); sy += a*.6*Math.cos(d*55); } });
  Object.values(S).forEach(s => s.style.transform = `translate(${sx}px,${sy}px)`);
  oroStyle.textContent = `.oro{background-position:${(100 - ((t*22) % 100)).toFixed(2)}% 0}`;

  drawBg(t);
  const ir = irisState(t);
  const iris = el('iris');
  iris.style.display = ir.r > 1 ? '' : 'none';
  iris.style.clipPath = `circle(${ir.r.toFixed(1)}px at ${ir.x.toFixed(1)}px ${ir.y}px)`;
  drawFx(t);
  drawGrain(frame||0);
  el('grain').style.transform = `translate(${(frame*13)%40-20}px,${(frame*7)%40-20}px)`;

  // flash
  const fl = Math.max(
    Math.exp(-Math.pow((t-3.0)/.09,2))*.85,
    Math.exp(-Math.pow((t-10.02)/.08,2))*.35,
    Math.exp(-Math.pow((t-15.5)/.1,2))*.95);
  el('flash').style.opacity = fl.toFixed(3);

  // ================= ESCENA 1 =================
  show(S.s1, t < 3.25);
  if (t < 3.25){
    const sm = E.o3(P(t,.3,1.0));
    T(el('s1small'), {op: sm, y: lerp(14,0,sm)}); el('s1small').style.letterSpacing = lerp(.9,.3,sm) + 'em';
    letters.forEach((l,i) => {
      const k = P(t, .5 + i*.11, 1.12 + i*.11), e = E.back(k);
      T(l, {op: E.o3(P(t,.5+i*.11,.75+i*.11)), rx: lerp(-100,0,e), y: lerp(-80,0,E.o5(k)), s: lerp(.6,1,E.o5(k))});
      l.style.filter = 'drop-shadow(0 4px 0 #5a0a0d) drop-shadow(0 0 30px rgba(216,31,38,.35))';
      l.style.backgroundPosition = (100 - 100*E.io3(P(t,1.5+i*.08,2.0+i*.08))) + '% 0';
    });
    swLine.style.strokeDashoffset = swLen*(1 - E.io3(P(t,.15,1.25)));
    const sf = E.o3(P(t,.95,1.5));
    el('s1swFill').style.opacity = sf; el('s1swHi').style.opacity = sf;
    const by = E.o5(P(t,1.3,1.9)); T(el('s1by'), {op: by, x: lerp(60,0,by)});
    const lc = E.o3(P(t,1.7,2.3)); T(el('s1loc'), {op: lc, y: lerp(20,0,lc)}); el('s1loc').style.letterSpacing = lerp(.7,.36,lc) + 'em';
    const ex = E.expoIn(P(t,2.62,3.08));
    T(el('s1logo'), {s: lerp(.94,1.02,E.o3(P(t,0,2.6))) * (1 + ex*3.2), op: 1 - P(t,2.88,3.08), blur: ex*16});
    if (t > 2.62) T(el('s1loc'), {op: lc*(1-P(t,2.62,2.85)), y: P(t,2.62,2.85)*40});
  }

  // ================= ESCENA 2 =================
  const on2 = t > 2.92 && t < 6.75; show(S.s2, on2);
  if (on2){
    const lt = t - 3;
    const en = E.o5(P(lt,0,1.05)), ex = E.io3(P(lt,3.05,3.6));
    const ry = lerp(-72,-18,en) + 5*Math.sin(lt*1.2)*en + ex*50;
    T(el('ph2'), {x: lerp(760,0,en) - ex*1650, y: 12*Math.sin(lt*1.7) + lerp(160,0,en), z: lerp(-1000,0,en) - ex*300, ry, rx: lerp(22,6,en), rz: lerp(10,-2,en) + ex*-8, blur: ex*6});
    phoneGlare(el('ph2'), ry);
    r2.forEach((r,i) => { const k = E.o5(P(lt,.25+i*.09,.85+i*.09)); r.style.opacity = k; r.style.transform = `translateY(${lerp(26,0,k)}px)`; });
    el('heroScroll').style.transform = `translateY(${-560*E.io3(P(lt,1.55,3.2))}px)`;
    el('aro2').style.transform = `rotate(${t*45}deg)`;
    const eb = E.o5(P(lt,.15,.6)); T(el('s2eb'), {op: eb, x: lerp(-40,0,eb)}); el('s2eb').style.letterSpacing = lerp(.6,.32,eb)+'em';
    words(W['#s2h'], lt, .28, .085, .7);
    const ld = E.o5(P(lt,1.0,1.6)); T(el('s2lead'), {op: ld, y: lerp(30,0,ld)});
    const tx = E.i3(P(lt,3.0,3.45)); T(el('s2text'), {x: -tx*160, op: 1 - tx, blur: tx*10});
    [['s2c1',1.55],['s2c2',1.95]].forEach(([id,s],i) => {
      const k = P(lt,s,s+.55), c = E.i3(P(lt,2.95+i*.08,3.3+i*.08));
      T(el(id), {op: E.o3(P(lt,s,s+.2))*(1-c), s: lerp(.35,1,E.back(k))*(1-c*.3), y: 10*Math.sin(lt*2+i*2) + c*-60, rz: lerp(-12,0,E.o5(k)), x: c*(i?200:-200)});
    });
    el('s2n1').textContent = Math.round(100*E.o3(P(lt,1.6,2.4))) + '%';
    el('s2n2').textContent = fmtMil(12*E.o3(P(lt,2.0,2.8)));
  }

  // ================= ESCENA 3 =================
  const on3 = t > 6.35 && t < 10.3; show(S.s3, on3);
  if (on3){
    const lt = t - 6.5;
    const ex = E.i3(P(lt,3.1,3.7));
    const gry = lerp(-9,9,E.io3(P(lt,0,3.6)));
    T(el('s3group'), {ry: gry, z: -ex*500, s: 1});
    const A = E.o5(P(lt,.15,1.05)), B = E.o5(P(lt,0,.85)), C = E.o5(P(lt,.3,1.2));
    T(el('ph3b'), {z: lerp(-2200,0,B), rx: lerp(35,0,B), y: 10*Math.sin(lt*1.5), s: .8, op: P(lt,0,.2)});
    T(el('ph3a'), {x: lerp(-1500,-500,A), z: -180, ry: lerp(70,22,A), y: 14*Math.sin(lt*1.3+1), rz: lerp(-14,-3,A), s: .72});
    T(el('ph3c'), {x: lerp(1500,500,C), z: -180, ry: lerp(-70,-22,C), y: 14*Math.sin(lt*1.4+2), rz: lerp(14,3,C), s: .72});
    phoneGlare(el('ph3a'), 22+gry); phoneGlare(el('ph3b'), gry); phoneGlare(el('ph3c'), -22+gry);
    el('servScroll').style.transform = `translateY(${-330*E.io3(P(lt,1.25,3.0))}px)`;
    s3c.forEach((c,i) => { const k = E.o5(P(lt,.55+i*.12,1.1+i*.12)); c.style.opacity = k; c.style.transform = `translateY(${lerp(30,0,k)}px) scale(${lerp(.94,1,k)})`; });
    p3.forEach((c,i) => { const k = E.o5(P(lt,.9+i*.22,1.4+i*.22)); c.style.opacity = k; c.style.transform = `translateX(${lerp(-30,0,k)}px)`; });
    const cn = E.o3(P(lt,.8,1.9));
    el('cnt11').textContent = Math.round(11*cn); el('cntA').textContent = Math.round(11*cn);
    el('cntB').textContent = fmtMil(12*E.o3(P(lt,.95,2.0))); el('cntC').textContent = Math.round(100*E.o3(P(lt,1.1,2.1))) + '%';
    el('aro3').style.transform = `rotate(${t*45}deg)`;
    const eb = E.o5(P(lt,.1,.5)); T(el('s3eb'), {op: eb, y: lerp(-14,0,eb)}); el('s3eb').style.letterSpacing = lerp(.7,.32,eb)+'em';
    words(W['#s3h'], lt, .2, .07, .65);
    T(el('s3title'), {op: 1 - ex, y: -ex*60, blur: ex*8});
    [1.1,1.35,1.6,1.85].forEach((s,i) => {
      const k = P(lt,s,s+.5), dir = i%2 ? 1 : -1;
      T(el('pl'+(i+1)), {z: 320, op: E.o3(P(lt,s,s+.15))*(1-ex), s: lerp(.3,1,E.back(k)), x: dir*ex*300 + lerp(-dir*80,0,E.o5(k)), y: 12*Math.sin(lt*1.8+i*1.7), rz: lerp(dir*10,0,E.o5(k)) + 1.5*Math.sin(lt*1.3+i)});
    });
  }

  // ================= ESCENAS 4 + 5 =================
  const on45 = t > 9.9 && t < 15.75; show(S.s45, on45);
  if (on45){
    const lt = t - 10;
    // texto promo
    const eb = E.o5(P(lt,.25,.65)), out4 = P(lt,2.85,3.25);
    T(el('s4eb'), {op: eb*(1-out4), x: lerp(-40,0,eb)}); el('s4eb').style.letterSpacing = lerp(.6,.32,eb)+'em';
    words(W['#s4h'], lt, .3, .13, .75, {y: 120, r: 0});
    W['#s4h'].forEach((w,i) => { const k = E.o5(P(lt,.3+i*.13,1.05+i*.13)); w.style.transform += ` rotateX(${lerp(-70,0,k)}deg)`; });
    const bt = P(lt,.9,1.35), press = Math.exp(-Math.pow((lt-1.45)/.07,2));
    T(el('s4btn'), {op: E.o3(P(lt,.9,1.05))*(1-out4), s: lerp(.4,1,E.back(bt)) * (1 - .06*press)});
    T(el('s4text'), {op: 1, y: E.i3(out4)*90, blur: out4*8});
    if (out4 > 0) W['#s4h'].forEach(w => w.parentElement.style.opacity = 1 - out4); else W['#s4h'].forEach(w => w.parentElement.style.opacity = 1);
    show(el('s4text'), lt < 3.3);
    // teléfono
    const en = E.o5(P(lt,.05,.95)), fl = E.io3(P(lt,2.95,3.5)), out = E.i3(P(lt,5.15,5.55));
    const ry = lerp(-35,-16,en) + 4*Math.sin(lt*1.1) + fl*10;
    T(el('ph45'), {x: -out*430, y: lerp(900,0,en) + 10*Math.sin(lt*1.6), z: lerp(-400,0,en) - 260*Math.sin(Math.PI*fl) + out*1500, rx: lerp(-40,4,en), ry: ry*(1-out), rz: lerp(12,0,en), op: 1 - P(lt,5.4,5.55), blur: out*10});
    el('flip').style.transform = `rotateY(${180*fl}deg)`;
    phoneGlare(el('ph45'), ry + 180*fl);
    // chat
    const msg = (id, s) => { const k = P(lt,s,s+.4); const e = E.back(k); const m = el(id); m.style.opacity = E.o3(P(lt,s,s+.15)); m.style.transform = `translateY(${lerp(30,0,E.o5(k))}px) scale(${lerp(.7,1,e)})`; m.style.transformOrigin = m.classList.contains('out') ? '100% 100%' : '0 100%'; show(m, lt >= s - .01); };
    msg('m1', 1.55);
    const typing = lt > 1.9 && lt < 2.35; show(el('typ'), typing);
    el('typ').style.opacity = E.o3(P(lt,1.9,2.0));
    Array.from(el('typ').children).forEach((d,i) => d.style.transform = `translateY(${-5*Math.max(0,Math.sin(lt*14 - i*.9))}px)`);
    el('chatSt').textContent = typing ? 'escribiendo…' : 'en línea';
    msg('m2', 2.35); msg('m3', 2.7);
    // notificación
    const nt = P(lt,2.75,3.25), no = E.i3(P(lt,3.45,3.75));
    T(el('notif'), {op: E.o3(P(lt,2.75,2.9))*(1-no), y: lerp(-220,0,E.back(nt)) - no*120, s: lerp(.9,1,E.o5(nt))});
    // texto agenda
    const lt5 = t - 13;
    show(el('s5text'), lt5 > 0);
    const e5 = E.o5(P(lt5,.3,.7)), o5 = E.i3(P(lt5,2.1,2.5));
    T(el('s5eb'), {op: e5, x: lerp(-40,0,e5)}); el('s5eb').style.letterSpacing = lerp(.6,.32,e5)+'em';
    words(W['#s5h'], lt5, .35, .1, .7);
    const ad = E.o5(P(lt5,1.25,1.8)); T(el('s5addr'), {op: ad, x: lerp(-80,0,ad)});
    const pin = P(lt5,1.5,2.0); T(el('s5pin'), {y: lerp(-70,0,E.bounce(pin)), op: E.o3(P(lt5,1.5,1.6))});
    T(el('s5text'), {x: -o5*200, op: 1 - o5, blur: o5*12});
    // pantalla de agenda
    b5.forEach((b,i) => { const k = E.o5(P(lt5,.2+i*.09,.7+i*.09)); b.style.opacity = k; b.style.transform = `translateY(${lerp(28,0,k)}px)`; });
    const [p1,p2,p3x] = tapPos(), tapT = [.55,.95,1.32];
    const sel = P(lt5,.6,.9); el('sel15').style.transform = `scale(${E.back(sel)})`; el('d15').lastChild.style.color = sel > .3 ? '#1a1007' : '';
    el('d15').lastChild.style.fontWeight = sel > .3 ? '600' : '';
    el('hB').classList.toggle('on', lt5 > 1.0); el('hB').style.transform = `scale(${1 - .08*Math.exp(-Math.pow((lt5-.97)/.05,2))})`;
    el('cBtn').style.transform = `translateY(${(lerp(28,0,E.o5(P(lt5,.2+3*.09,.7+3*.09))))}px) scale(${1 - .07*Math.exp(-Math.pow((lt5-1.34)/.06,2))})`;
    let tp = null; tapT.forEach((tt,i) => { if (lt5 > tt - .22 && lt5 < tt + .32) tp = [i, lt5 - tt]; });
    if (tp){
      const [i, d] = tp, pos = [p1,p2,p3x][i];
      const tap = el('tap'); tap.style.left = pos[0]+'px'; tap.style.top = pos[1]+'px';
      if (d < 0) T(tap, {op: E.o3(P(d,-.22,-.1))*.9, s: lerp(1.5,1,E.o3(P(d,-.22,0)))});
      else T(tap, {op: .9*(1 - d/.32), s: 1 + d*3});
    } else T(el('tap'), {op: 0});
    const ok = P(lt5,1.45,1.75);
    show(el('okSheet'), lt5 > 1.44);
    el('okSheet').style.opacity = E.o3(ok);
    const cir = el('okSheet').querySelector('.cir'); cir.style.transform = `scale(${lerp(.3,1,E.back(ok))})`;
    chk.style.strokeDashoffset = chkLen*(1 - E.io3(P(lt5,1.55,1.85)));
    el('okSheet').querySelector('h3').style.opacity = E.o3(P(lt5,1.7,1.95));
    el('okSheet').querySelector('p').style.opacity = E.o3(P(lt5,1.8,2.05));
  }

  // ================= ESCENA 6 =================
  const on6 = t > 15.38; show(S.s6, on6);
  if (on6){
    const lt = t - 15.5;
    const lg = E.o5(P(lt,-.1,.75));
    T(el('s6coco'), {s: lerp(1.6,1,lg), op: E.o3(P(lt,-.1,.25)), blur: lerp(22,0,lg)});
    const sm = E.o5(P(lt,.25,.8)); T(el('s6small'), {op: sm}); el('s6small').style.letterSpacing = lerp(.9,.28,sm)+'em';
    const sw = E.io3(P(lt,.2,.85)); el('s6sw').parentNode.style.clipPath = `inset(-20% ${100 - sw*100}% -20% 0)`;
    const by = E.o5(P(lt,.6,1.1)); T(el('s6by'), {op: by, x: lerp(50,0,by)});
    words(W['#s6tag'], lt, .7, .07, .6);
    const ct = P(lt,.95,1.4); T(el('s6cta'), {op: E.o3(P(lt,.95,1.1)), s: lerp(.4,1,E.back(ct)) * (1 + .025*Math.sin(Math.max(0,lt-1.4)*6))});
    el('s6cta').style.backgroundPosition = (100 - ((t*60)%100)) + '% 0';
    el('s6cta').style.boxShadow = `0 10px ${30 + 20*Math.sin(t*5)}px rgba(217,164,65,${.3 + .15*Math.sin(t*5)})`;
    c6.forEach((c,i) => { const k = E.o5(P(lt,1.15+i*.15,1.7+i*.15)); c.style.opacity = k; c.style.transform = `translateY(${lerp(36,0,k)}px)`; });
    const push = lerp(1,1.035,E.io3(P(lt,0,2.5)));
    const fade = 1 - P(t,17.72,17.98);
    S.s6.style.transform += ` scale(${push})`;
    el('stage').style.opacity = fade;
  }
};
})();
