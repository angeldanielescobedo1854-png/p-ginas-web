// Video promocional de NUVO. render(t) dibuja el cuadro exacto del segundo t.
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
const hash = n => { const s = Math.sin(n*127.1 + 311.7)*43758.5453; return s - Math.floor(s); };
function T(e, o){
  if (!e) return;
  const op = o.op === undefined ? 1 : o.op;
  e.style.transform = `translate3d(${o.x||0}px,${o.y||0}px,${o.z||0}px) rotateX(${o.rx||0}deg) rotateY(${o.ry||0}deg) rotateZ(${o.rz||0}deg) skewX(${o.sk||0}deg) scale(${o.s===undefined?1:o.s})`;
  e.style.opacity = op;
  const f = [];
  if (o.blur > .05) f.push(`blur(${o.blur.toFixed(2)}px)`);
  if (o.rgb > .2) f.push(`drop-shadow(${(-o.rgb).toFixed(1)}px 0 0 rgba(255,60,120,.75)) drop-shadow(${o.rgb.toFixed(1)}px 0 0 rgba(60,200,255,.75))`);
  e.style.filter = f.length ? f.join(' ') : 'none';
  e.style.visibility = op <= .002 ? 'hidden' : 'visible';
}
const show = (e, on) => { e.style.display = on ? '' : 'none'; };

// ---------- letras ----------
function split(root){
  const walk = node => Array.from(node.childNodes).forEach(n => {
    if (n.nodeType === 3){
      const f = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach(p => {
        if (!p) return;
        if (/^\s+$/.test(p)) { f.appendChild(document.createTextNode(' ')); return; }
        const w = document.createElement('span'); w.className = 'w';
        const i = document.createElement('i');
        Array.from(p).forEach(c => { const s = document.createElement('span'); s.className = 'ch'; s.textContent = c; i.appendChild(s); });
        w.appendChild(i); f.appendChild(w);
      });
      n.replaceWith(f);
    } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
  });
  walk(root);
  return Array.from(root.querySelectorAll('.ch'));
}
const W = {}; ['s1word','s2h','s3h','s4t','s4cap','s5h','s6h'].forEach(id => W[id] = split(el(id)));
// letras: aparecen una a una con desenfoque, subida suave y escala, sin recortes
function letters(list, t, start, stag, dur){
  list.forEach((c,i) => {
    const k = P(t, start + i*stag, start + i*stag + dur), e = E.o3(k), e5 = E.o5(k);
    c.style.opacity = e.toFixed(3);
    c.style.transform = `translateY(${lerp(.32,0,e5)}em) scale(${lerp(1.25,1,e5)})`;
    c.style.filter = k < 1 ? `blur(${lerp(10,0,e).toFixed(2)}px)` : 'none';
  });
}
// letras dispersas que se juntan con separación de color (cerebro)
function scatter(list, t, start, stag, dur){
  list.forEach((c,i) => {
    const k = E.o5(P(t, start + i*stag, start + i*stag + dur)), r = 1 - k;
    const x = (hash(i)-.5)*700*r, y = (hash(i+50)-.5)*420*r, rot = (hash(i+90)-.5)*80*r, sk = (hash(i+7)-.5)*50*r;
    c.style.opacity = E.o3(P(t, start + i*stag - .05, start + i*stag + dur*.4)).toFixed(3);
    c.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${rot.toFixed(1)}deg) skewX(${sk.toFixed(1)}deg)`;
    const s = 10*r + 2*Math.max(0, Math.sin(t*9 + i));
    c.style.filter = s > .3 ? `drop-shadow(${-s}px 0 0 rgba(255,60,120,.75)) drop-shadow(${s}px 0 0 rgba(60,200,255,.75))` : 'none';
  });
}
// texto que se descifra
const GLY = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*/<>';
function decode(txt, k, seed){
  const n = Math.floor(txt.length * k);
  let s = txt.slice(0, n);
  for (let i = n; i < txt.length; i++){
    const c = txt[i];
    s += c === ' ' ? ' ' : (i < n + 6 ? GLY[Math.floor(hash(seed + i*3.1 + Math.floor(k*40))*GLY.length)] : '');
  }
  return s;
}

// arcoíris continuo en palabras divididas en letras
let specDone = false;
function specPrep(){
  if (specDone) return; specDone = true;
  $$('.spec, .spec-deep').forEach(sp => {
    const R = sp.getBoundingClientRect(), Wd = R.width;
    const grad = getComputedStyle(sp).backgroundImage;
    sp.style.background = 'none'; sp.style.color = 'transparent';
    sp.querySelectorAll('.ch').forEach(c => {
      const x = c.getBoundingClientRect().left - R.left;
      c.dataset.x = x; c.style.backgroundImage = grad; c.style.backgroundSize = `${Wd*1.8}px 100%`;
      c.style.webkitBackgroundClip = 'text'; c.style.backgroundClip = 'text'; c.style.color = 'transparent';
      c.dataset.w = Wd;
    });
  });
}
function specShift(t){
  $$('.spec .ch, .spec-deep .ch').forEach(c => { const Wd = +c.dataset.w; c.style.backgroundPosition = `${(-c.dataset.x - Wd*.4 + Math.sin(t*.7)*Wd*.35).toFixed(1)}px 0`; });
}

// ---------- servicios ----------
const SV = [
  {n:'Diseño', c:'#ff8f6b', rgb:'255,143,107', t:'Página web para tu negocio', p:'Quién eres, qué ofreces y dónde encontrarte.', ch:['Inicio','Servicios','Contacto'], i:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 9h18M9 9v11"/>'},
  {n:'Código', c:'#9cf5a8', rgb:'156,245,168', t:'Citas con código QR', p:'Escanean, eligen horario y reservan sin llamarte.', ch:['Horarios','QR','Confirmación'], i:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 14h3v3h-3zM20.5 14v.01M14 20.5h.01M17 20.5h4v-3"/>'},
  {n:'Color', c:'#ffe27a', rgb:'255,226,122', t:'Catálogo y pedidos por WhatsApp', p:'Productos con foto y precio, y el pedido ya armado.', ch:['Catálogo','Precios','WhatsApp'], i:'<path d="M4 5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H10l-5 4v-4H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/><path d="M8 11h.01M12 11h.01M16 11h.01"/>'},
  {n:'Fotos', c:'#ffb3d9', rgb:'255,179,217', t:'Diseño con tu estilo', p:'Colores, letras y movimiento con tu marca.', ch:['Colores','Tipografía','Animación'], i:'<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.5-2.2-.5-1.3.4-2.3 1.7-2.3H17a4 4 0 0 0 4-4c0-5-4-9.5-9-9.5z"/><path d="M7.5 11h.01M11 7.5h.01M15.5 9h.01"/>'},
  {n:'Móvil', c:'#7fd8ff', rgb:'127,216,255', t:'Hecha para el celular', p:'Carga rápido y se ve perfecta en el teléfono.', ch:['Rápida','Táctil','Adaptable'], i:'<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>'},
  {n:'Google', c:'#b49bff', rgb:'180,155,255', t:'Que te encuentren en Google', p:'Tu nombre, mapa y reseñas cuando te buscan.', ch:['Mapa','Reseñas','Búsqueda'], i:'<path d="M12 21s7-5.6 7-11a7 7 0 1 0-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>'},
];
const CW = 520, CH = 262;
const CARDS = SV.map((s,i) => {
  const x = 160 + (i%3)*(CW+20), y = 400 + Math.floor(i/3)*(CH+24);
  const d = document.createElement('div'); d.className = 'card'; d.style.left = x+'px'; d.style.top = y+'px'; d.style.setProperty('--rgb', s.rgb);
  d.innerHTML = `<div class="body"><div class="glowc"></div><div class="top"><span class="num">0${i+1} / 06</span><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${s.i}</svg></span></div><div class="main"><h3></h3><p>${s.p}</p></div><div class="chips">${s.ch.map(c=>`<span>${c}</span>`).join('')}</div></div><div class="sel"><i></i><i></i><i></i><i></i><b></b></div>`;
  el('cards').appendChild(d);
  const cu = document.createElement('div'); cu.className = 'cur'; cu.style.color = s.c;
  cu.innerHTML = `<span class="ping"></span><svg viewBox="0 0 24 24"><use href="#cursor" fill="${s.c}"/></svg><span style="background:${s.c}">${s.n}</span>`;
  el('curs').appendChild(cu);
  return {d, x, y, s, body:d.querySelector('.body'), sel:d.querySelector('.sel'), tag:d.querySelector('.sel b'), ico:d.querySelector('.ico'), num:d.querySelector('.num'), h:d.querySelector('h3'), p:d.querySelector('p'), chips:Array.from(d.querySelectorAll('.chips span')), cu, ping:cu.querySelector('.ping')};
});
const GUIDES = [['h',400],['h',948],['v',160],['v',1760],['v',680],['v',1220]].map(([o,v],i) => {
  const g = document.createElement('div'); g.className = 'guide';
  if (o === 'h'){ g.style.left = '0'; g.style.width = '1920px'; g.style.top = v+'px'; g.style.height = '1px'; g.style.transformOrigin = '0 50%'; }
  else { g.style.top = '0'; g.style.height = '1080px'; g.style.left = v+'px'; g.style.width = '1px'; g.style.transformOrigin = '50% 0'; }
  el('guides').appendChild(g); return {g, o, i};
});

// ---------- recursos ----------
const BRAIN = new Image(); BRAIN.src = 'img/brain.png';
const LOGO = new Image(); LOGO.src = 'img/logo@8x.png'; const GLASS = new Image(); GLASS.src = 'img/glass.jpg';
window.READY = Promise.all([BRAIN, LOGO, GLASS].map(im => im.decode().catch(()=>{})));
window.KEEP = [LOGO, GLASS];
const brainCtx = el('brain').getContext('2d');
const fx = el('fx').getContext('2d'), g2 = el('glow2').getContext('2d'), dna = el('dna').getContext('2d'), cloud = el('clouds').getContext('2d');
const grain = el('grain').getContext('2d'), gImg = grain.createImageData(1000,580);
const SPC = ['255,179,217','255,143,107','255,226,122','156,245,168','127,216,255','180,155,255'];
const PART = Array.from({length:130}, (_,i) => ({x:hash(i+1), y:hash(i+200), s:hash(i+400)*.04+.012, r:hash(i+600)*2+.6, f:hash(i+800)*6.28, d:hash(i+900)*.03-.015, c:SPC[i%6]}));
const BURSTS = [{t:1.3,x:960,y:450,n:40,sp:620},{t:15.5,x:960,y:520,n:50,sp:900},{t:16.55,x:960,y:664,n:30,sp:460}];
const BR = BURSTS.map((b,k) => Array.from({length:b.n}, (_,j) => ({a:hash(k*100+j)*6.283, v:(hash(k*100+j+33)*.7+.3)*b.sp, r:hash(k*100+j+66)*2.5+1.2, star:hash(j+k)<.35, c:SPC[j%6]})));

// logo con separación de color
['caR','caB'].forEach((id,i) => { const e = el(id); e.style.background = i ? '#4dd8ff' : '#ff4d8d'; e.style.webkitMask = 'url(img/logo@8x.png) center/contain no-repeat'; e.style.mask = 'url(img/logo@8x.png) center/contain no-repeat'; });

function star(c, x, y, r, a, col){
  c.save(); c.globalAlpha = a; c.translate(x,y);
  const g = c.createRadialGradient(0,0,0,0,0,r*3); g.addColorStop(0,'rgba(255,255,255,1)'); g.addColorStop(1,`rgba(${col},0)`);
  c.fillStyle = g; c.beginPath(); c.arc(0,0,r*3,0,6.283); c.fill(); c.fillStyle = '#fff';
  for (let k=0;k<2;k++){ c.rotate(Math.PI/2*k); c.beginPath(); c.moveTo(-r*6,0); c.lineTo(0,-r*.5); c.lineTo(r*6,0); c.lineTo(0,r*.5); c.closePath(); c.fill(); }
  c.restore();
}
function blob(c,x,y,r,col,a){ if (a<=0) return; const g = c.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,`rgba(${col},${a})`); g.addColorStop(1,`rgba(${col},0)`); c.fillStyle = g; c.fillRect(x-r,y-r,2*r,2*r); }

function wipeK(t){ return E.io3(P(t,12.55,12.98)); }

function drawFx(t){
  fx.clearRect(0,0,1920,1080); fx.globalCompositeOperation = 'lighter';
  const sky = t > 15.45;
  PART.forEach(p => {
    const y = ((p.y - p.s*t) % 1 + 1) % 1, x = ((p.x + p.d*t + .02*Math.sin(t*.7+p.f)) % 1 + 1) % 1;
    const tw = .3 + .7*Math.abs(Math.sin(t*1.7 + p.f)), X = x*1920, Y = y*1080;
    const col = sky ? '255,255,255' : p.c;
    fx.fillStyle = `rgba(${col},${(sky ? .55 : .6)*tw})`; fx.beginPath(); fx.arc(X,Y,p.r*.8,0,6.283); fx.fill();
    if (p.r > 2.2) blob(fx, X, Y, p.r*8, col, .12*tw);
  });
  BURSTS.forEach((b,k) => {
    const lt = t - b.t; if (lt < 0 || lt > 1.4) return;
    BR[k].forEach(q => {
      const d = q.v * E.o3(Math.min(1, lt/1.1)), a = 1 - lt/1.4;
      const x = b.x + Math.cos(q.a)*d, y = b.y + Math.sin(q.a)*d*.75 + 40*lt*lt;
      if (q.star) star(fx, x, y, q.r, a, q.c); else { fx.fillStyle = `rgba(${q.c},${a})`; fx.beginPath(); fx.arc(x,y,q.r,0,6.283); fx.fill(); }
    });
  });
  // borde en diagonal con arcoíris (paso a precios)
  const k = wipeK(t);
  if (k > 0 && k < 1){
    const yR = 1080*(1 - k*1.16), yL = yR + .16*1080;
    const g = fx.createLinearGradient(0,0,1920,0); ['#ffb3d9','#ffffff','#7fd8ff'].forEach((c,i) => g.addColorStop(i/2, c));
    fx.strokeStyle = g; fx.lineWidth = 7; fx.shadowColor = '#fff'; fx.shadowBlur = 24;
    fx.beginPath(); fx.moveTo(0,yL); fx.lineTo(1920,yR); fx.stroke(); fx.shadowBlur = 0;
  }
  fx.globalCompositeOperation = 'source-over';
}
function drawGrain(f){
  const d = gImg.data; let s = (f*9301 + 49297) % 233280;
  for (let i=0;i<d.length;i+=4){ s = (s*9301 + 49297) % 233280; const v = (s/233280)*255; d[i]=d[i+1]=d[i+2]=v; d[i+3]=255; }
  grain.putImageData(gImg,0,0);
}
function drawGlow2(t){
  g2.clearRect(0,0,1920,1080); g2.globalCompositeOperation = 'lighter';
  const mx = 1350 + 260*Math.sin(t*.8), my = 430 + 160*Math.cos(t*.65);
  blob(g2, mx, my, 760, '127,216,255', .10); blob(g2, mx-120, my+80, 560, '180,155,255', .08);
  // destellos de arcoíris de la refracción
  for (let i=0;i<6;i++){
    const a = -0.35 + i*.07 + .05*Math.sin(t*.9 + i);
    g2.save(); g2.translate(1460, 420); g2.rotate(a);
    const gr = g2.createLinearGradient(0,0,900,0); gr.addColorStop(0,`rgba(${SPC[i]},.0)`); gr.addColorStop(.25,`rgba(${SPC[i]},.16)`); gr.addColorStop(1,`rgba(${SPC[i]},0)`);
    g2.fillStyle = gr; g2.fillRect(0,-14,900,28); g2.restore();
  }
  g2.globalCompositeOperation = 'source-over';
}
function drawBrain(t, g){
  brainCtx.clearRect(0,0,692,851);
  if (g < .02){ brainCtx.drawImage(BRAIN, 0, 0, 692, 851); return; }
  const strip = 14, fr = Math.floor(t*30);
  for (let y=0; y<851; y+=strip){
    const r = hash(y*.37 + fr*1.7), off = r > .55 ? (hash(y + fr) - .5)*140*g : 0;
    brainCtx.drawImage(BRAIN, 0, y*604/851, 491, strip*604/851, off, y, 692, strip);
  }
}
function drawDNA(t, a){
  dna.clearRect(0,0,1920,1080); if (a <= 0) return;
  dna.globalCompositeOperation = 'lighter';
  for (let s=0; s<14; s++){
    const ph = s*.22, col = s%2 ? '180,155,255' : '255,179,217';
    dna.strokeStyle = `rgba(${col},${.35*a})`; dna.lineWidth = 1.6;
    for (let side=0; side<2; side++){
      dna.beginPath();
      for (let x=-20; x<=1940; x+=12){
        const y = 470 + Math.sin(x*.0065 + t*2.2 + ph + side*Math.PI)*(190 + 30*Math.sin(s)) * Math.sin(Math.PI*cl((x+20)/1960));
        x < -10 ? dna.moveTo(x,y) : dna.lineTo(x,y);
      }
      dna.stroke();
    }
  }
  for (let x=0; x<=1920; x+=48){
    const y1 = 470 + Math.sin(x*.0065 + t*2.2)*190*Math.sin(Math.PI*x/1920), y2 = 470 + Math.sin(x*.0065 + t*2.2 + Math.PI)*190*Math.sin(Math.PI*x/1920);
    dna.strokeStyle = `rgba(255,255,255,${.12*a})`; dna.lineWidth = 1; dna.beginPath(); dna.moveTo(x,y1); dna.lineTo(x,y2); dna.stroke();
  }
  dna.globalCompositeOperation = 'source-over';
}
const CLOUDS = Array.from({length:14}, (_,i) => ({x:hash(i+3)*2200-140, y: i < 7 ? 820 + hash(i+9)*300 : hash(i+11)*260 - 40, r:200 + hash(i+13)*260, v:12 + hash(i+17)*26, a:.45 + hash(i+19)*.4}));
function drawClouds(t){
  cloud.clearRect(0,0,1920,1080);
  CLOUDS.forEach(c => {
    const x = ((c.x + c.v*t) % 2300) - 200;
    cloud.save(); cloud.translate(x, c.y); cloud.scale(1.9, .55); blob(cloud, 0, 0, c.r, '255,255,255', c.a); cloud.restore();
  });
}

function glare(ph, ry){ ph.querySelector('.glare').style.setProperty('--g', (55 - ry*1.6) + '%'); }
const S = {s1:el('s1'), s2:el('s2'), s3:el('s3'), s4:el('s4'), s5:el('s5'), s6:el('s6')};
function offIn(e, root){ let x=0,y=0,n=e; while (n && n !== root){ x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; } return {x,y,w:e.offsetWidth,h:e.offsetHeight}; }

window.render = function(t, frame){
  specPrep(); specShift(t);
  let sx = 0, sy = 0;
  [3.0, 10.0, 15.5].forEach(h => { const d = t - h; if (d >= 0 && d < .45){ const a = 10*(1-d/.45); sx += a*Math.sin(d*70); sy += a*.6*Math.cos(d*55); } });
  const base = `translate(${sx}px,${sy}px)`;
  Object.values(S).forEach(s => s.style.transform = base);
  drawFx(t); drawGrain(frame||0);
  el('grain').style.transform = `translate(${(frame*13)%40-20}px,${(frame*7)%40-20}px)`;
  const fl = Math.max(Math.exp(-Math.pow((t-3.0)/.09,2))*.85, Math.exp(-Math.pow((t-10.0)/.07,2))*.35, Math.exp(-Math.pow((t-15.5)/.1,2))*.95);
  el('flash').style.opacity = fl.toFixed(3);
  el('vig').style.opacity = t > 15.5 ? .35 : 1;

  // ===== 1 · logo =====
  show(S.s1, t < 3.15);
  if (t < 3.15){
    const bm = P(t,0,2.8);
    T(el('beam1'), {x: lerp(-700,0,E.o3(bm)), rz: lerp(32,16,E.io3(bm)), op: E.o3(P(t,.05,.8))*(1-P(t,2.6,3))});
    const k = P(t,.2,1.3), e = E.o5(k);
    T(el('s1logo'), {op: E.o3(P(t,.2,.9)), blur: lerp(24,0,E.o3(k)), s: lerp(1.3,1,e)});
    const sep = 46*(1-E.o3(P(t,.3,1.5))) + 10*Math.max(0, Math.sin(t*7))*(1-P(t,1.5,2));
    T(el('caR'), {x: -sep, op: .85*E.o3(P(t,.2,.6))*(1-P(t,1.3,1.9)), blur: lerp(10,0,e)});
    T(el('caB'), {x: sep, y: sep*.2, op: .85*E.o3(P(t,.2,.6))*(1-P(t,1.3,1.9)), blur: lerp(10,0,e)});
    letters(W.s1word, t, 1.0, .09, .6);
    const sb = E.o5(P(t,1.55,2.1)); T(el('s1sub'), {op: sb, y: lerp(20,0,sb), blur: (1-sb)*6});
    const ex = E.expoIn(P(t,2.55,3.05));
    T(el('s1mark'), {s: 1 + ex*7, op: 1 - P(t,2.88,3.05), y: -ex*60});
    T(el('s1word'), {op: 1 - P(t,2.55,2.8), s: 1 + ex, blur: ex*20});
    el('s1sub').style.opacity = Math.min(+el('s1sub').style.opacity, 1 - P(t,2.5,2.75));
  }

  // ===== 2 · portada =====
  const on2 = t > 2.95 && t < 6.55; show(S.s2, on2);
  if (on2){
    const lt = t - 3;
    drawGlow2(t);
    const ge = E.o5(P(lt,0,.9));
    T(el('stageG'), {op: E.o3(P(lt,0,.5)), s: lerp(1.18,1,ge), blur: (1-ge)*14, ry: lerp(-24,0,ge) + 7*Math.sin(t*.9), rx: 4*Math.cos(t*.7), x: lerp(120,0,ge), y: 10*Math.sin(t*1.3)});
    T(el('beam2'), {rz: 22 + 9*Math.sin(t*.8), op: (.45 + .25*Math.sin(t*1.1))*E.o3(P(lt,.1,.8))});
    const pl = E.o5(P(lt,.1,.5)); T(el('s2pill'), {op: pl, y: lerp(-16,0,pl)});
    letters(W.s2h, lt, .2, .026, .55);
    const ld = E.o5(P(lt,1.0,1.5)); T(el('s2lead'), {op: ld, y: lerp(24,0,ld), blur: (1-ld)*6});
    T(el('b1'), {op: E.o3(P(lt,1.25,1.4)), s: lerp(.5,1,E.back(P(lt,1.25,1.7)))});
    T(el('b2'), {op: E.o3(P(lt,1.4,1.55)), s: lerp(.5,1,E.back(P(lt,1.4,1.85)))});
    const fc = E.o5(P(lt,1.6,2.0)); T(el('s2facts'), {op: fc, y: lerp(24,0,fc)});
    const cnt = E.o3(P(lt,1.65,2.35));
    el('f1').textContent = Math.round(7*cnt); el('f2').textContent = Math.round(100*cnt); el('f3').textContent = Math.max(cnt > .05 ? 1 : 0, Math.round(cnt));
    // salida con falla digital
    const gx = P(lt,3.05,3.5), gl = gx > 0 ? Math.sin(gx*Math.PI) : 0;
    const jit = gl > 0 ? (hash(Math.floor(t*40)) - .5)*60*gl : 0;
    S.s2.style.transform = base + ` translateX(${jit}px) skewX(${(gl*6*Math.sin(t*50)).toFixed(2)}deg) scale(${1 + gx*.06})`;
    S.s2.style.filter = gl > .02 ? `drop-shadow(${-12*gl}px 0 0 rgba(255,60,90,.7)) drop-shadow(${12*gl}px 0 0 rgba(60,200,255,.7)) hue-rotate(${Math.round(gl*60)}deg)` : 'none';
    S.s2.style.opacity = 1 - P(lt,3.3,3.5);
  }

  // ===== 3 · servicios =====
  const on3 = t > 6.3 && t < 10.12; show(S.s3, on3);
  if (on3){
    const lt = t - 6.5;
    const inG = 1 - P(t,6.3,6.6), gi = inG > 0 ? (hash(Math.floor(t*40)+3) - .5)*50*inG : 0;
    const ex = E.i3(P(t,9.62,10.05));
    S.s3.style.transform = base + ` translateX(${gi}px) scale(${1 + ex*.14})`;
    S.s3.style.opacity = E.o3(P(t,6.3,6.5)) * (1 - ex);
    S.s3.style.filter = (inG > .02 || ex > .02) ? `drop-shadow(${-10*(inG+ex)}px 0 0 rgba(255,60,90,.7)) drop-shadow(${10*(inG+ex)}px 0 0 rgba(60,200,255,.7)) blur(${(ex*8).toFixed(1)}px)` : 'none';
    const pl = E.o5(P(lt,0,.4)); T(el('s3pill'), {op: pl, y: lerp(-16,0,pl)});
    letters(W.s3h, lt, .1, .022, .5);
    const ld = E.o5(P(lt,.55,1.0)); T(el('s3lead'), {op: ld, y: lerp(20,0,ld)});
    GUIDES.forEach(({g,o,i}) => {
      const k = E.o3(P(t, 6.55 + i*.06, 7.15 + i*.06)), f = 1 - P(t, 9.0, 9.4);
      g.style.transform = o === 'h' ? `scaleX(${k})` : `scaleY(${k})`; g.style.opacity = (.85*f).toFixed(3);
    });
    CARDS.forEach((c,i) => {
      const t0 = 6.75 + i*.27;
      // caja de selección
      const sp = E.io3(P(t, t0, t0+.3)), sf = 1 - P(t, t0+.95, t0+1.15);
      c.sel.style.width = (CW + 14)*sp + 'px'; c.sel.style.height = (CH + 14)*sp + 'px';
      c.sel.style.opacity = (t > t0 ? 1 : 0)*sf; c.tag.textContent = `${Math.round(CW*sp)} × ${Math.round(CH*sp)}`;
      // tarjeta con falla al aparecer
      const rv = P(t, t0+.28, t0+.4), gw = P(t, t0+.28, t0+.62), gg = gw > 0 && gw < 1 ? 1 - gw : 0;
      const jx = gg > 0 ? (hash(Math.floor(t*45) + i*7) - .5)*26*gg : 0;
      T(c.body, {op: rv, x: jx, sk: gg*8*Math.sin(t*60 + i), rgb: gg*6});
      c.num.textContent = decode(`0${i+1} / 06`, P(t, t0+.3, t0+.6), i*13);
      c.h.textContent = decode(c.s.t, P(t, t0+.38, t0+.95), i*29);
      const pp = E.o5(P(t, t0+.55, t0+.9)); T(c.p, {op: pp, y: lerp(12,0,pp)});
      c.chips.forEach((ch,j) => { const k = E.o5(P(t, t0+.65+j*.06, t0+.95+j*.06)); T(ch, {op: k, s: lerp(.6,1,E.back(P(t, t0+.65+j*.06, t0+1.0+j*.06)))}); });
      // cursor que trae el ícono
      const ix = c.x + CW - 28 - 29, iy = c.y + 26 + 29;
      const sx0 = ix + 260 + 140*Math.sin(i*1.7), sy0 = iy - 220 - 60*Math.cos(i);
      const mv = E.io3(P(t, t0-.15, t0+.45)), arc = Math.sin(Math.PI*mv)*70;
      let cx = lerp(sx0, ix, mv) + arc*.4, cy = lerp(sy0, iy, mv) - arc;
      const away = E.io3(P(t, t0+.55, t0+1.1));
      cx = lerp(cx, c.x + 80, away); cy = lerp(cy, c.y + 190, away);
      const cop = E.o3(P(t, t0-.2, t0-.05)) * (1 - P(t, t0+1.0, t0+1.25));
      T(c.cu, {x: cx, y: cy, op: cop, s: 1 - .18*Math.exp(-Math.pow((t - (t0+.45))/.05, 2))});
      const pk = P(t, t0+.45, t0+.8); T(c.ping, {op: pk > 0 && pk < 1 ? 1 - pk : 0, s: .3 + pk*1.4});
      const held = t < t0 + .45;
      if (held) T(c.ico, {x: cx - ix + 22, y: cy - iy + 20, op: E.o3(P(t, t0-.15, t0)), rz: 8*(1-mv)});
      else T(c.ico, {s: lerp(1.18,1,E.o3(P(t, t0+.45, t0+.7)))});
      c.ico.style.outline = held ? '2px solid #4d8dff' : 'none'; c.ico.style.outlineOffset = '4px';
      c.ico.style.filter = held ? 'grayscale(1) brightness(1.4) drop-shadow(0 14px 18px rgba(0,0,0,.6))' : 'none';
      // la línea roja pasa por la tarjeta
      const scx = lerp(-20, 1940, E.io3(P(t, 9.0, 9.55))), hit = Math.exp(-Math.pow((scx - (c.x + CW/2))/180, 2)) * (t > 9 && t < 9.6 ? 1 : 0);
      c.body.style.borderColor = hit > .05 ? `rgba(255,59,78,${(.3 + .6*hit).toFixed(2)})` : '';
    });
    const sc = P(t, 9.0, 9.55); el('scan').style.left = lerp(-20, 1940, E.io3(sc)) + 'px'; el('scan').style.opacity = sc > 0 && sc < 1 ? Math.sin(sc*Math.PI)*1.4 : 0;
  } else S.s3.style.filter = 'none';

  // ===== 4 · cerebro =====
  const on4 = t > 9.9 && t < 13.0; show(S.s4, on4);
  if (on4){
    const lt = t - 10;
    S.s4.style.opacity = E.o3(P(t,9.9,10.08));
    const g = Math.max(1 - P(lt,0,.4), Math.sin(Math.PI*P(lt,1.35,1.5)), Math.sin(Math.PI*P(lt,2.0,2.12)));
    const be = E.o5(P(lt,0,.8)), out = E.io3(P(lt,1.85,2.5));
    drawBrain(t, g);
    T(el('brain'), {op: E.o3(P(lt,0,.4))*(1 - out), s: lerp(.86,1,be)*(1 + out*.7), y: 10*Math.sin(lt*1.7), blur: out*10, rgb: g*8});
    const eb = E.o5(P(lt,.1,.5)); T(el('s4eb'), {op: eb*(1-out), y: lerp(-14,0,eb)}); el('s4eb').style.letterSpacing = lerp(.6,.26,eb)+'em';
    const sb = E.o5(P(lt,.3,.8)); T(el('s4sub'), {op: sb*(1-out), y: lerp(16,0,sb)});
    scatter(W.s4t, lt, .15, .025, .7);
    T(el('s4t'), {op: 1 - out, s: 1 + out*.5, blur: out*12});
    T(el('tagL'), {op: E.o3(P(lt,.9,1.2))*(1-out), x: lerp(-30,0,E.o5(P(lt,.9,1.3)))});
    T(el('tagR'), {op: E.o3(P(lt,1.0,1.3))*(1-out), x: lerp(30,0,E.o5(P(lt,1.0,1.4)))});
    const da = E.o3(P(lt,1.85,2.3)); drawDNA(t, da); el('dna').style.opacity = 1;
    letters(W.s4cap, lt, 2.1, .022, .45);
    const c2 = E.o5(P(lt,2.3,2.6)); T(el('s4cap2'), {op: c2, y: lerp(16,0,c2)});
  }

  // ===== 5 · precios y WhatsApp =====
  const k5 = wipeK(t), on5 = t > 12.55 && t < 15.78; show(S.s5, on5);
  if (on5){
    const lt = t - 13;
    const yR = 1080*(1 - k5*1.16), yL = yR + .16*1080;
    S.s5.style.clipPath = k5 < 1 ? `polygon(0 ${yL}px, 1920px ${yR}px, 1920px 1200px, 0 1200px)` : 'none';
    const out = E.i3(P(t,15.12,15.5));
    const pl = E.o5(P(lt,-.1,.3)); T(el('s5pill'), {op: pl*(1-out), y: lerp(-16,0,pl)});
    letters(W.s5h, lt, -.05, .03, .5);
    T(el('s5h'), {op: 1-out, x: -out*120, blur: out*10});
    const ld = E.o5(P(lt,.25,.7)); T(el('s5lead'), {op: ld*(1-out), y: lerp(18,0,ld)});
    $$('#steps .st').forEach((s,i) => { const k = E.o5(P(lt, [.35,1.2,1.85][i], [.75,1.6,2.25][i])); T(s, {op: k*(1-out), x: lerp(-40,0,k) - out*120}); s.querySelector('em').style.color = lt > [.35,1.2,1.85][i] + .2 ? '#9cf5a8' : '#5b6b60'; });
    // teléfono A: calculadora de precio
    const ea = E.o5(P(t,12.6,13.35)), rya = lerp(40,16,ea) + 4*Math.sin(t*1.1);
    T(el('phA'), {x: lerp(-200,0,ea) - out*500, y: lerp(700,0,ea) + 10*Math.sin(t*1.5), z: lerp(-300,0,ea), ry: rya, rx: lerp(-20,4,ea), rz: lerp(-8,-2,ea), op: 1 - P(t,15.3,15.5), blur: out*8});
    glare(el('phA'), rya);
    const digits = '2500'.slice(0, Math.round(4*P(t,13.4,13.85)));
    el('amt').textContent = digits.length === 4 ? '2,500' : digits;
    el('caretA').style.opacity = t < 13.9 ? ((Math.floor(t*4) % 2) ? 1 : .15) : 0;
    const rs = P(t,13.88,14.25); T(el('res'), {op: E.o3(P(t,13.88,14.05)), y: lerp(24,0,E.o5(rs)), s: lerp(.94,1,E.o5(rs))});
    $$('#res li').forEach((li,i) => { const k = E.o5(P(t, 14.0 + i*.06, 14.3 + i*.06)); T(li, {op: k, x: lerp(-14,0,k)}); });
    const cb = el('cotBtn'); T(cb, {op: E.o3(P(t,14.1,14.25)), s: 1 - .06*Math.exp(-Math.pow((t-14.42)/.05,2))});
    const ta = el('tapA'), cbo = offIn(cb, el('phA'));
    ta.style.left = (cbo.x + 13 + cbo.w/2) + 'px'; ta.style.top = (cbo.y + 13 + cbo.h/2) + 'px';
    const d = t - 14.42; T(ta, d < 0 ? {op: E.o3(P(d,-.2,-.08))*.9, s: lerp(1.5,1,E.o3(P(d,-.2,0)))} : {op: .9*(1 - P(d,0,.3)), s: 1 + d*3});
    // teléfono B: chat de WhatsApp
    const eb = E.o5(P(t,12.75,13.5)), ryb = lerp(-40,-16,eb) + 4*Math.sin(t*1.2);
    const zb = E.expoIn(P(t,15.05,15.5));
    T(el('phB'), {x: lerp(500,0,eb) - zb*420, y: lerp(-300,0,eb) + 10*Math.sin(t*1.4 + 1) + zb*60, z: lerp(-400,0,eb) + zb*1650, ry: ryb*(1-zb), rx: lerp(20,-3,eb), rz: lerp(10,2,eb)*(1-zb), op: 1 - P(t,15.42,15.52)});
    glare(el('phB'), ryb);
    const bub = (id, a) => { const k = P(t, a, a+.25); show(el(id), t > a); el(id).style.transformOrigin = id === 'm1' ? '100% 100%' : '0 100%'; T(el(id), {op: E.o3(k), s: lerp(.6,1,E.back(k)), y: lerp(14,0,E.o5(k))}); };
    bub('m1', 14.5); bub('m2', 15.0); bub('m3', 15.22);
    const ty = t > 14.68 && t < 15.0; show(el('typ'), ty);
    if (ty) $$('#typ i').forEach((d,i) => d.style.transform = `translateY(${-5*Math.max(0, Math.sin(t*14 - i*.9))}px)`);
    el('stat').textContent = ty ? 'escribiendo…' : 'en línea';
  }

  // ===== 6 · cierre =====
  const on6 = t > 15.38; show(S.s6, on6);
  if (on6){
    const lt = t - 15.5;
    S.s6.style.opacity = E.o3(P(t,15.38,15.5));
    drawClouds(t);
    const mk = E.o5(P(lt,-.05,.75));
    T(el('s6mark'), {s: lerp(1.6,1,mk), op: E.o3(P(lt,-.1,.3)), blur: lerp(20,0,mk), rz: lerp(-30,0,mk), y: 6*Math.sin(lt*2)});
    letters(W.s6h, lt, .35, .03, .55);
    const wd = E.o5(P(lt,.25,.7)); T(el('s6word'), {op: wd, y: lerp(-12,0,wd)}); el('s6word').style.letterSpacing = lerp(.8,.42,wd)+'em';
    const ld = E.o5(P(lt,.85,1.25)); T(el('s6lead'), {op: ld, y: lerp(18,0,ld)});
    const ct = P(lt,1.0,1.45); T(el('s6cta'), {op: E.o3(P(lt,1.0,1.15)), s: lerp(.5,1,E.back(ct)) * (1 + .015*Math.sin(Math.max(0,lt-1.45)*6))});
    $$('#s6row .f6').forEach((f,i) => { const k = E.o5(P(lt, 1.25 + i*.13, 1.7 + i*.13)); T(f, {op: k, y: lerp(30,0,k)}); });
    const hr = E.o5(P(lt,1.65,2.05)); T(el('s6hours'), {op: hr, y: lerp(14,0,hr)});
    S.s6.style.transform = base + ` scale(${lerp(1,1.03,E.io3(P(lt,0,2.5)))})`;
    el('stage').style.opacity = 1 - P(t,17.72,17.98);
  } else el('stage').style.opacity = 1;
};
})();
