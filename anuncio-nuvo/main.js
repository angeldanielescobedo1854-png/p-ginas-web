// NUVO — anuncio vertical 9:16. Todo se calcula a partir del tiempo t (segundos),
// así cada cuadro es determinista y se puede renderizar uno por uno.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const W = 1080, H = 1920, DURATION = 19;
window.DURATION = DURATION;

// ---------- utilidades de tiempo ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const eio = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const eout = k => 1 - Math.pow(1 - k, 3);
const ein = k => k * k * k;
const eexpo = k => k >= 1 ? 1 : 1 - Math.pow(2, -10 * k);
const eback = k => { const c = 1.6; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const bump = (t, a, peak, b) => t < a || t > b ? 0 : (t < peak ? eout(seg(t, a, peak)) : 1 - ein(seg(t, peak, b)));
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------- renderer ----------
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x03020a);
const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 120);

// ---------- entorno de estudio con luces azules (para reflejos del cristal) ----------
{
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x020208);
  const panel = (w, h, color, pos, look) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
    m.position.copy(pos); m.lookAt(look || V(0, 0, 0)); envScene.add(m);
  };
  panel(6, 2.2, new THREE.Color(5, 5.3, 6), V(0, 6, 2));            // softbox blanco arriba
  panel(2, 9, new THREE.Color(0.25, 0.9, 6.5), V(-7, 0, 1));        // azul eléctrico izquierda
  panel(1.4, 8, new THREE.Color(2.2, 1.1, 5.5), V(7, 0.5, -1));     // violeta derecha
  panel(9, 0.5, new THREE.Color(0.6, 2.8, 4), V(0, -3, 5));         // tira cian abajo
  panel(3, 3, new THREE.Color(1.2, 2.6, 6.5), V(2, 2, 7));          // relleno frontal
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(envScene, 0.02).texture;
}

// ---------- luces ----------
scene.add(new THREE.AmbientLight(0x1a2244, 0.6));
const keyL = new THREE.DirectionalLight(0x9ec2ff, 2.2); keyL.position.set(-3, 4, 5); scene.add(keyL);
const rimL = new THREE.PointLight(0x2f6bff, 40, 20, 2); rimL.position.set(-3, 1, -2); scene.add(rimL);
const rimR = new THREE.PointLight(0x8a5cff, 25, 20, 2); rimR.position.set(3, -1, -1.5); scene.add(rimR);

// ---------- fondo: cúpula con resplandor azul ----------
const bgMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false,
  uniforms: { uGlow: { value: V(-0.5, 0.4, -1).normalize() }, uI: { value: 1 }, uT: { value: 0 }, uTint: { value: new THREE.Color(0x1f4dff) } },
  vertexShader: `varying vec3 vD; void main(){ vD=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `varying vec3 vD; uniform vec3 uGlow; uniform float uI; uniform float uT; uniform vec3 uTint;
    void main(){ float g=max(dot(vD,uGlow),0.); float g2=max(dot(vD,normalize(vec3(.7,-.5,-1.))),0.);
      vec3 c=vec3(.006,.004,.018);
      c+=uTint*pow(g,7.)*.09*uI; c+=vec3(.35,.18,.9)*pow(g2,9.)*.06*uI;
      c+=vec3(.01,.025,.08)*pow(1.-abs(vD.y),3.)*.4*uI;
      gl_FragColor=vec4(c,1.); }`
});
const bg = new THREE.Mesh(new THREE.SphereGeometry(60, 48, 32), bgMat); scene.add(bg);

// ---------- materiales de cristal ----------
const glassMat = (o = {}) => new THREE.MeshPhysicalMaterial(Object.assign({
  color: 0xffffff, metalness: 0, roughness: 0.04, transmission: 1, thickness: 0.4, ior: 1.52,
  dispersion: 4, iridescence: 0.55, iridescenceIOR: 1.35, iridescenceThicknessMinimum: 200, iridescenceThicknessMaximum: 600,
  envMapIntensity: 1.7, clearcoat: 1, clearcoatRoughness: 0.03, specularIntensity: 1,
  attenuationColor: new THREE.Color(0xa9c8ff), attenuationDistance: 3
}, o));

// ---------- texturas dibujadas (pantalla, tarjetas) ----------
const IMG = {};
async function loadImg(name, src) { const i = new Image(); i.src = src; await i.decode(); IMG[name] = i; }
const SPEC = ['#ffffff', '#ffb3d9', '#ff8f6b', '#ffe27a', '#9cf5a8', '#7fd8ff', '#b49bff', '#ffb3d9', '#ffffff'];
function specGrad(ctx, x0, x1, shift = 0) {
  const g = ctx.createLinearGradient(x0 - shift, 0, x1 + (x1 - x0) - shift, 0);
  SPEC.concat(SPEC.slice(1)).forEach((c, i, a) => g.addColorStop(i / (a.length - 1), c));
  return g;
}
function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }

// Pantalla del teléfono
const SW = 900, SH = 1940;
const scr = document.createElement('canvas'); scr.width = SW; scr.height = SH;
const sctx = scr.getContext('2d');
const scrTex = new THREE.CanvasTexture(scr); scrTex.colorSpace = THREE.SRGBColorSpace; scrTex.anisotropy = 8;

function statusBar(c, light = true) {
  c.fillStyle = light ? '#f3f1ec' : '#111';
  c.font = '600 34px Inter'; c.textAlign = 'left'; c.fillText('9:41', 70, 86);
  c.textAlign = 'right'; c.fillText('5G  ▮▮▮', SW - 70, 86); c.textAlign = 'left';
}
function navBar(c, y = 150) {
  c.drawImage(IMG.logo, 60, y - 6, 58, 58);
  c.fillStyle = '#f3f1ec'; c.font = '400 44px Inter'; c.fillText('NU', 132, y + 38);
  const w = c.measureText('NU').width; c.font = '700 44px Inter'; c.fillText('VO', 132 + w, y + 38);
  c.fillStyle = '#fff'; rr(c, SW - 300, y - 4, 240, 66, 33); c.fill();
  c.fillStyle = '#07100c'; c.font = '600 26px Inter'; c.textAlign = 'center'; c.fillText('Cotizar', SW - 180, y + 39); c.textAlign = 'left';
  c.fillStyle = 'rgba(255,255,255,.08)'; c.fillRect(0, y + 92, SW, 2);
}
function bgFill(c) {
  c.fillStyle = '#07040e'; c.fillRect(0, 0, SW, SH);
  const g = c.createRadialGradient(SW * .7, SH * .3, 10, SW * .7, SH * .3, 900);
  g.addColorStop(0, 'rgba(77,141,255,.16)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(0, 0, SW, SH);
}
function wrapText(c, text, x, y, maxW, lh) {
  const words = text.split(' '); let line = '';
  for (const w of words) { const test = line ? line + ' ' + w : w; if (c.measureText(test).width > maxW && line) { c.fillText(line, x, y); y += lh; line = w; } else line = test; }
  c.fillText(line, x, y); return y;
}

// Portada del sitio de NUVO
function drawHero(c, t, k = 1) {
  bgFill(c);
  // esqueleto de cristal (imagen de la portada real)
  c.save(); c.globalAlpha = 0.85 * k;
  const iw = 620, ih = iw * 542 / 404, ix = SW - iw + 120 + Math.sin(t * .8) * 8, iy = 250;
  c.drawImage(IMG.hero, ix, iy, iw, ih);
  const fade = c.createLinearGradient(0, iy + ih * .35, 0, iy + ih); fade.addColorStop(0, 'rgba(7,4,14,0)'); fade.addColorStop(1, 'rgba(7,4,14,1)');
  c.fillStyle = fade; c.fillRect(ix, iy, iw, ih);
  const fl = c.createLinearGradient(ix, 0, ix + 260, 0); fl.addColorStop(0, 'rgba(7,4,14,1)'); fl.addColorStop(1, 'rgba(7,4,14,0)');
  c.fillStyle = fl; c.fillRect(ix, iy, 260, ih); c.restore();
  statusBar(c); navBar(c);
  const up = (d) => (1 - eout(clamp(k * 1.6 - d))) * 50;
  const al = (d) => clamp(k * 1.6 - d);
  c.globalAlpha = al(0);
  c.strokeStyle = 'rgba(255,255,255,.2)'; c.lineWidth = 2; rr(c, 60, 860 + up(0), 470, 64, 32); c.stroke();
  c.fillStyle = '#9cf5a8'; c.beginPath(); c.arc(94, 892 + up(0), 8, 0, 7); c.fill();
  c.fillStyle = '#d8ddda'; c.font = '500 26px Inter'; c.fillText('Agenda abierta · Diciembre 2026', 116, 901 + up(0));
  c.globalAlpha = al(.15);
  c.font = '400 104px Fraunces'; c.fillStyle = '#f3f1ec';
  c.fillText('Páginas web', 56, 1060 + up(.15)); c.fillText('tan claras que', 56, 1160 + up(.15)); c.fillText('se ve ', 56, 1260 + up(.15));
  const sx = 56 + c.measureText('se ve ').width;
  c.font = 'italic 400 104px Fraunces'; c.fillStyle = specGrad(c, sx, sx + 420, (t * 160) % 600);
  c.fillText('todo lo', sx, 1260 + up(.15)); c.fillText('que vales.', 56, 1360 + up(.15));
  c.globalAlpha = al(.3);
  c.fillStyle = '#b3aac4'; c.font = '400 34px Inter';
  wrapText(c, 'Diseñamos sitios transparentes, rápidos y memorables. Tus clientes entienden lo que ofreces en segundos.', 60, 1450 + up(.3), 760, 48);
  c.globalAlpha = al(.45);
  c.save(); c.shadowColor = 'rgba(127,216,255,.6)'; c.shadowBlur = 40;
  c.fillStyle = '#fff'; rr(c, 60, 1590 + up(.45), 520, 100, 50); c.fill(); c.restore();
  c.fillStyle = '#07100c'; c.font = '600 34px Inter'; c.fillText('Quiero mi página web  →', 104, 1652 + up(.45));
  c.globalAlpha = al(.6);
  c.fillStyle = 'rgba(255,255,255,.16)'; c.fillRect(60, 1745, 780, 2);
  [['7 días', 'de idea a sitio'], ['100%', 'para celular'], ['1 clic', 'a WhatsApp']].forEach(([a, b], i) => {
    c.fillStyle = '#f3f1ec'; c.font = '500 50px Fraunces'; c.fillText(a, 60 + i * 270, 1820);
    c.fillStyle = '#b3aac4'; c.font = '400 24px Inter'; c.fillText(b, 60 + i * 270, 1862);
  });
  c.globalAlpha = 1;
}

// Beneficio 1: la página se arma sola (como la sección "servicios" del sitio)
function drawBuild(c, t, k) {
  bgFill(c);
  c.strokeStyle = 'rgba(255,255,255,.04)'; c.lineWidth = 1.5;
  for (let x = 0; x < SW; x += 64) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, SH); c.stroke(); }
  for (let y = 0; y < SH; y += 64) { c.beginPath(); c.moveTo(0, y); c.lineTo(SW, y); c.stroke(); }
  statusBar(c); navBar(c);
  const day = Math.min(7, 1 + Math.floor(k * 7.2));
  c.fillStyle = '#7fd8ff'; c.font = '600 28px ui-monospace, Menlo, monospace'; c.fillText(`DÍA ${day} / 7`, 60, 340);
  c.fillStyle = 'rgba(255,255,255,.1)'; rr(c, 60, 370, 780, 12, 6); c.fill();
  const pg = c.createLinearGradient(60, 0, 840, 0); pg.addColorStop(0, '#4d8dff'); pg.addColorStop(1, '#7fd8ff');
  c.fillStyle = pg; rr(c, 60, 370, 780 * clamp(k * 1.08), 12, 6); c.fill();
  const items = [
    ['01', 'Página web para tu negocio', 'Inicio · Servicios · Contacto', '#ff8f6b'],
    ['02', 'Citas con código QR', 'Horarios · QR · Confirmación', '#9cf5a8'],
    ['03', 'Catálogo y pedidos', 'Catálogo · Precios · WhatsApp', '#7fd8ff'],
    ['04', 'Diseño con tu estilo', 'Colores · Tipografía · Animación', '#b49bff'],
  ];
  items.forEach(([n, title, chips, col], i) => {
    const a = i * .2 + .05, p = eout(seg(k, a, a + .28)), y = 440 + i * 330;
    // caja de selección azul
    const bx = 60, bw = 780, bh = 290;
    c.save();
    if (p < 1) {
      c.strokeStyle = '#4d8dff'; c.lineWidth = 3; c.setLineDash([]);
      c.strokeRect(bx - 8, y - 8, (bw + 16) * Math.max(p, .02), (bh + 16) * Math.max(p, .02));
      c.fillStyle = 'rgba(77,141,255,.08)'; c.fillRect(bx - 8, y - 8, (bw + 16) * p, (bh + 16) * p);
      c.fillStyle = '#fff'; c.strokeStyle = '#4d8dff';
      [[0, 0], [1, 0], [0, 1], [1, 1]].forEach(([u, v]) => { const hx = bx - 8 + (bw + 16) * p * u, hy = y - 8 + (bh + 16) * p * v; c.fillRect(hx - 8, hy - 8, 16, 16); c.strokeRect(hx - 8, hy - 8, 16, 16); });
      // etiqueta
      c.fillStyle = '#4d8dff'; rr(c, bx + 10, y + (bh + 16) * p, 210, 40, 8); c.fill();
      c.fillStyle = '#fff'; c.font = '600 22px ui-monospace, Menlo, monospace'; c.fillText(`${Math.round(bw * p)} × ${Math.round(bh * p)}`, bx + 24, y + (bh + 16) * p + 28);
    }
    c.globalAlpha = clamp((p - .45) * 2);
    rr(c, bx, y, bw, bh, 30); c.fillStyle = 'rgba(255,255,255,.05)'; c.fill(); c.strokeStyle = 'rgba(255,255,255,.16)'; c.lineWidth = 2; c.stroke();
    c.fillStyle = col; c.globalAlpha *= .9; c.fillRect(bx + 40, y, bw - 80, 2);
    c.fillStyle = '#b3aac4'; c.font = '500 24px ui-monospace, Menlo, monospace'; c.fillText(`${n} / 06`, bx + 40, y + 64);
    rr(c, bx + bw - 110, y + 30, 70, 70, 20); c.fillStyle = col + '22'; c.fill(); c.strokeStyle = col + '77'; c.stroke();
    c.fillStyle = col; c.beginPath(); c.arc(bx + bw - 75, y + 65, 12, 0, 7); c.fill();
    c.fillStyle = '#f3f1ec'; c.font = '500 46px Fraunces'; c.fillText(title, bx + 40, y + 180);
    c.fillStyle = '#cfd6d2'; c.font = '400 26px Inter'; c.fillText(chips, bx + 40, y + 238);
    c.restore();
  });
  // cursor de colaborador
  const ci = Math.min(3, Math.floor(k * 4.6)), cp = (k * 4.6) % 1;
  const cx = 300 + Math.sin(k * 9) * 200 + cp * 120, cy = 520 + ci * 330 + eout(cp) * 160;
  c.fillStyle = '#ffb3d9'; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + 34, cy + 30); c.lineTo(cx + 14, cy + 32); c.lineTo(cx + 4, cy + 48); c.closePath(); c.fill();
  rr(c, cx + 26, cy + 42, 96, 38, 8); c.fill(); c.fillStyle = '#07100c'; c.font = '600 22px Inter'; c.fillText('NUVO', cx + 42, cy + 69);
}

// Beneficio 2: se ve perfecta en celular (lista con desplazamiento táctil)
function drawMobile(c, t, k) {
  bgFill(c); statusBar(c);
  const scroll = eio(seg(k, .1, .85)) * 900;
  c.save(); c.translate(0, -scroll);
  // encabezado de servicios
  c.fillStyle = '#9cf5a8'; c.beginPath(); c.arc(76, 300, 8, 0, 7); c.fill();
  c.fillStyle = '#d8ddda'; c.font = '500 28px Inter'; c.fillText('Servicios', 98, 310);
  c.fillStyle = '#f3f1ec'; c.font = '400 92px Fraunces'; c.fillText('Todo lo que tu', 56, 440); c.fillText('negocio necesita', 56, 534);
  c.fillText('para ', 56, 628); const px = 56 + c.measureText('para ').width;
  c.font = 'italic 400 92px Fraunces'; c.fillStyle = specGrad(c, px, px + 500, (t * 160) % 600); c.fillText('verse y vender.', px, 628);
  const items = [
    ['05', 'Hecha para el celular', 'Carga rápido y se ve perfecta en el teléfono.', '#7fd8ff'],
    ['06', 'Que te encuentren en Google', 'Nombre, mapa y reseñas a la vista.', '#ffe27a'],
    ['01', 'Página web para tu negocio', 'Quién eres, qué ofreces y dónde encontrarte.', '#ff8f6b'],
    ['03', 'Catálogo por WhatsApp', 'Productos con foto, precio y pedido armado.', '#9cf5a8'],
    ['02', 'Citas con código QR', 'Escanean, eligen horario y reservan.', '#b49bff'],
  ];
  items.forEach(([n, title, d, col], i) => {
    const y = 720 + i * 380;
    rr(c, 60, y, 780, 340, 30); c.fillStyle = 'rgba(255,255,255,.05)'; c.fill(); c.strokeStyle = i === 0 ? col : 'rgba(255,255,255,.16)'; c.lineWidth = 2; c.stroke();
    c.fillStyle = col; c.fillRect(100, y, 700, 2);
    c.fillStyle = '#b3aac4'; c.font = '500 24px ui-monospace, Menlo, monospace'; c.fillText(`${n} / 06`, 100, y + 64);
    c.fillStyle = '#f3f1ec'; c.font = '500 48px Fraunces'; c.fillText(title, 100, y + 190);
    c.fillStyle = '#b3aac4'; c.font = '400 28px Inter'; c.fillText(d, 100, y + 250);
    c.fillStyle = col; c.font = '500 26px Inter'; c.fillText('Ver detalle →', 100, y + 305);
  });
  c.restore();
  // dedo / toque
  const tp = seg(k, .05, .3), ty = 1500 - eio(seg(k, .1, .85)) * 700;
  c.globalAlpha = bump(k, .05, .15, .9) * .9;
  c.fillStyle = 'rgba(255,255,255,.25)'; c.beginPath(); c.arc(560, ty, 56 + tp * 10, 0, 7); c.fill();
  c.strokeStyle = 'rgba(255,255,255,.6)'; c.lineWidth = 3; c.stroke(); c.globalAlpha = 1;
  // barra inferior adaptable
  c.fillStyle = 'rgba(7,4,14,.92)'; c.fillRect(0, SH - 190, SW, 190);
  c.fillStyle = '#fff'; rr(c, 60, SH - 160, 780, 96, 48); c.fill();
  c.fillStyle = '#07100c'; c.font = '600 34px Inter'; c.textAlign = 'center'; c.fillText('Cotizar mi página', SW / 2, SH - 100); c.textAlign = 'left';
}

// Beneficio 3: un clic y el cliente te escribe
function drawChat(c, t, k) {
  bgFill(c); statusBar(c);
  // pantalla verde de chat aparece desde abajo tras el toque
  const tap = seg(k, .0, .18), open = eio(seg(k, .14, .4));
  // botón del sitio
  c.fillStyle = '#f3f1ec'; c.font = '400 88px Fraunces'; c.fillText('Cuéntame de', 56, 520); c.fillText('tu negocio y', 56, 610);
  c.font = 'italic 400 88px Fraunces'; c.fillStyle = specGrad(c, 56, 500, (t * 160) % 600); c.fillText('lo armamos.', 56, 700);
  c.save(); c.shadowColor = 'rgba(37,211,102,.7)'; c.shadowBlur = 40 * (1 - tap);
  c.fillStyle = '#fff'; const s = 1 - Math.sin(tap * Math.PI) * .06; c.translate(450, 900); c.scale(s, s);
  rr(c, -390, -60, 780, 120, 60); c.fill(); c.restore();
  c.fillStyle = '#07100c'; c.font = '600 38px Inter'; c.textAlign = 'center'; c.fillText('Enviar por WhatsApp', 450, 914); c.textAlign = 'left';
  c.globalAlpha = bump(k, 0, .08, .22) * .8; c.fillStyle = 'rgba(255,255,255,.5)'; c.beginPath(); c.arc(560, 905, 40 + tap * 120, 0, 7); c.fill(); c.globalAlpha = 1;
  // chat
  const y0 = SH * (1 - open);
  c.save(); c.translate(0, y0);
  c.fillStyle = '#0b141a'; c.fillRect(0, 0, SW, SH);
  c.fillStyle = '#1f2c34'; c.fillRect(0, 0, SW, 240);
  statusBar(c);
  c.drawImage(IMG.logo, 70, 128, 80, 80);
  c.fillStyle = '#e9edef'; c.font = '600 38px Inter'; c.fillText('NUVO', 176, 166);
  c.fillStyle = '#8696a0'; c.font = '400 26px Inter'; c.fillText(k > .78 ? 'escribiendo…' : 'en línea', 176, 204);
  const msg = 'Hola, quiero cotizar mi página web.';
  const typed = msg.slice(0, Math.floor(msg.length * seg(k, .4, .62)));
  const sent = k > .64;
  if (sent) {
    const p = eback(seg(k, .64, .72));
    c.save(); c.translate(840, 420); c.scale(p, p);
    c.fillStyle = '#005c4b'; rr(c, -620, -60, 620, 150, 24); c.fill();
    c.fillStyle = '#e9edef'; c.font = '400 32px Inter'; c.fillText('Hola, quiero cotizar', -590, -4); c.fillText('mi página web.', -590, 40);
    c.fillStyle = '#53bdeb'; c.font = '600 24px Inter'; c.fillText('✓✓', -70, 72); c.restore();
  }
  if (k > .8) {
    const p = eback(seg(k, .8, .88));
    c.save(); c.translate(60, 640); c.scale(p, p);
    c.fillStyle = '#202c33'; rr(c, 0, -60, 660, 150, 24); c.fill();
    c.fillStyle = '#e9edef'; c.font = '400 32px Inter'; c.fillText('¡Claro! Te mando tu cotización', 30, -4); c.fillText('clara, con el total en pesos.', 30, 40);
    c.restore();
  }
  // caja de texto
  c.fillStyle = '#1f2c34'; c.fillRect(0, SH - 170, SW, 170);
  c.fillStyle = '#2a3942'; rr(c, 30, SH - 140, 700, 100, 50); c.fill();
  c.fillStyle = sent ? '#8696a0' : '#e9edef'; c.font = '400 32px Inter'; c.fillText(sent ? 'Mensaje' : typed + (Math.floor(t * 4) % 2 ? '|' : ''), 70, SH - 78);
  c.fillStyle = '#00a884'; c.beginPath(); c.arc(810, SH - 90, 50, 0, 7); c.fill();
  c.fillStyle = '#fff'; c.beginPath(); c.moveTo(790, SH - 112); c.lineTo(836, SH - 90); c.lineTo(790, SH - 68); c.lineTo(796, SH - 90); c.closePath(); c.fill();
  c.restore();
}

function drawScreen(t) {
  const c = sctx; c.save(); c.clearRect(0, 0, SW, SH);
  rr(c, 0, 0, SW, SH, 92); c.clip();
  let mode = 'off';
  if (t < 2.9) mode = 'off'; else if (t < 6.15) mode = 'hero'; else if (t < 8.1) mode = 'build'; else if (t < 10.1) mode = 'mobile'; else mode = 'chat';
  if (mode === 'off') { c.fillStyle = '#020207'; c.fillRect(0, 0, SW, SH); }
  if (mode === 'hero') {
    const k = seg(t, 3.15, 4.4);
    drawHero(c, t, k);
    // encendido: barrido de luz
    const on = seg(t, 2.9, 3.35);
    if (on < 1) { c.fillStyle = `rgba(2,2,7,${1 - on})`; c.fillRect(0, 0, SW, SH); const y = on * SH; const g = c.createLinearGradient(0, y - 200, 0, y + 30); g.addColorStop(0, 'rgba(127,216,255,0)'); g.addColorStop(1, 'rgba(180,220,255,.9)'); c.fillStyle = g; c.fillRect(0, y - 200, SW, 230); }
  }
  if (mode === 'build') drawBuild(c, t, seg(t, 6.15, 8.0));
  if (mode === 'mobile') drawMobile(c, t, seg(t, 8.1, 10.0));
  if (mode === 'chat') drawChat(c, t, seg(t, 10.1, 11.9));
  // transición entre pantallas: destello de cristal
  for (const tc of [6.15, 8.1, 10.1]) {
    const f = bump(t, tc - .12, tc, tc + .18);
    if (f > 0) { c.fillStyle = `rgba(200,225,255,${f * .55})`; c.fillRect(0, 0, SW, SH); }
  }
  // inmersión final: la pantalla se vuelve luz
  const dive = seg(t, 11.55, 12.0);
  if (dive > 0) { c.fillStyle = `rgba(225,238,255,${ein(dive)})`; c.fillRect(0, 0, SW, SH); }
  c.restore();
  scrTex.needsUpdate = true;
}

// ---------- teléfono de cristal ----------
const phone = new THREE.Group(); scene.add(phone);
const PW = 1.0, PH = 2.06, PD = 0.1;
const body = new THREE.Mesh(new RoundedBoxGeometry(PW, PH, PD, 8, 0.12), glassMat({ thickness: 0.25, dispersion: 6 }));
phone.add(body);
// marco metálico fino
const frame = new THREE.Mesh(new RoundedBoxGeometry(PW + 0.012, PH + 0.012, PD * 0.55, 8, 0.12),
  new THREE.MeshPhysicalMaterial({ color: 0x9fb2c8, metalness: 1, roughness: 0.18, envMapIntensity: 1.4 }));
phone.add(frame);
const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.92, 0.92 * SH / SW),
  new THREE.MeshBasicMaterial({ map: scrTex, transparent: true, toneMapped: false, color: new THREE.Color(0.92, 0.92, 0.92) }));
screen.position.z = PD / 2 + 0.002; phone.add(screen);
// reflejo del cristal sobre la pantalla
const cover = new THREE.Mesh(new THREE.PlaneGeometry(0.92, 0.92 * SH / SW), new THREE.MeshPhysicalMaterial({
  color: 0x000000, transparent: true, opacity: 0.18, roughness: 0.02, metalness: 0, clearcoat: 1, envMapIntensity: 2.4, depthWrite: false }));
cover.position.z = PD / 2 + 0.004; phone.add(cover);
const island = new THREE.Mesh(new RoundedBoxGeometry(0.24, 0.065, 0.004, 4, 0.03), new THREE.MeshBasicMaterial({ color: 0x000000 }));
island.position.set(0, 0.92 * SH / SW / 2 - 0.06, PD / 2 + 0.006); phone.add(island);
// botones laterales
const metal = new THREE.MeshPhysicalMaterial({ color: 0xb8c6d8, metalness: 1, roughness: 0.2 });
[[-1, .45, .22], [-1, .2, .14], [1, .3, .28]].forEach(([s, y, h]) => { const b = new THREE.Mesh(new RoundedBoxGeometry(0.02, h, 0.04, 3, 0.008), metal); b.position.set(s * (PW / 2 + 0.008), y, 0); phone.add(b); });
// módulo de cámara trasero + logo
const camBump = new THREE.Mesh(new RoundedBoxGeometry(0.36, 0.36, 0.03, 6, 0.09), glassMat({ thickness: 0.1 }));
camBump.position.set(-0.26, 0.76, -PD / 2 - 0.012); phone.add(camBump);
for (const [x, y] of [[-.34, .84], [-.18, .84], [-.34, .68]]) {
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.03, 32), new THREE.MeshPhysicalMaterial({ color: 0x05060a, metalness: .6, roughness: .08, clearcoat: 1, iridescence: 1 }));
  lens.rotation.x = Math.PI / 2; lens.position.set(x, y, -PD / 2 - 0.03); phone.add(lens);
}
const logoTex = new THREE.TextureLoader().load('assets/logo.png'); logoTex.colorSpace = THREE.SRGBColorSpace;
const backLogo = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.34), new THREE.MeshBasicMaterial({ map: logoTex, transparent: true, color: new THREE.Color(1.6, 1.8, 2.2), toneMapped: false }));
backLogo.position.set(0, -0.05, -PD / 2 - 0.003); backLogo.rotation.y = Math.PI; phone.add(backLogo);

// ---------- tarjetas de cristal (beneficios) ----------
function cardTexture(icon, title, chips, col) {
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 600; const c = cv.getContext('2d');
  c.clearRect(0, 0, 1024, 600);
  rr(c, 8, 8, 1008, 584, 70); c.fillStyle = 'rgba(10,14,34,.38)'; c.fill();
  c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = 4; c.stroke();
  const g = c.createLinearGradient(80, 0, 940, 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(.5, col); g.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = g; c.fillRect(80, 8, 864, 5);
  rr(c, 70, 70, 150, 150, 40); c.fillStyle = col + '2a'; c.fill(); c.strokeStyle = col + 'aa'; c.lineWidth = 4; c.stroke();
  c.save(); c.translate(145, 145); c.strokeStyle = col; c.fillStyle = col; c.lineWidth = 9; c.lineCap = 'round'; c.lineJoin = 'round'; icon(c); c.restore();
  c.fillStyle = '#f3f1ec'; c.font = '500 92px Fraunces'; c.fillText(title, 70, 360);
  let x = 70; c.font = '500 40px Inter';
  chips.forEach(ch => { const w = c.measureText(ch).width + 56; rr(c, x, 430, w, 82, 41); c.fillStyle = 'rgba(5,10,8,.5)'; c.fill(); c.strokeStyle = 'rgba(255,255,255,.3)'; c.lineWidth = 3; c.stroke(); c.fillStyle = '#e6ecef'; c.fillText(ch, x + 28, 485); x += w + 20; });
  const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; return tx;
}
const icons = {
  cal: c => { c.strokeRect(-40, -34, 80, 72); c.beginPath(); c.moveTo(-40, -12); c.lineTo(40, -12); c.moveTo(-20, -46); c.lineTo(-20, -26); c.moveTo(20, -46); c.lineTo(20, -26); c.stroke(); c.beginPath(); c.moveTo(-16, 12); c.lineTo(-4, 24); c.lineTo(18, 2); c.stroke(); },
  phone: c => { c.beginPath(); c.roundRect(-26, -48, 52, 96, 12); c.stroke(); c.beginPath(); c.moveTo(-8, 34); c.lineTo(8, 34); c.stroke(); },
  chat: c => { c.beginPath(); c.arc(0, -4, 40, 0.25 * Math.PI, 2.15 * Math.PI); c.lineTo(-38, 40); c.closePath(); c.stroke(); c.beginPath(); c.moveTo(-14, -4); c.lineTo(-14, -3); c.moveTo(2, -4); c.lineTo(2, -3); c.moveTo(18, -4); c.lineTo(18, -3); c.stroke(); },
};
const cardsData = [
  [icons.cal, 'Página lista', ['Diseño', 'Textos', 'En línea'], '#7fd8ff'],
  [icons.phone, 'Para celular', ['Rápida', 'Táctil', 'Adaptable'], '#b49bff'],
  [icons.chat, 'Te escriben', ['Catálogo', 'Precios', 'WhatsApp'], '#9cf5a8'],
];
const cards = cardsData.map(([ic, ti, ch, col]) => {
  const g = new THREE.Group();
  const slab = new THREE.Mesh(new RoundedBoxGeometry(1.15, 0.674, 0.05, 6, 0.07), glassMat({ thickness: 0.12, dispersion: 7, roughness: 0.08 }));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(1.13, 0.662), new THREE.MeshBasicMaterial({ map: cardTexture(ic, ti, ch, col), transparent: true, toneMapped: false, depthWrite: false }));
  face.position.z = 0.027; g.add(slab, face); g.visible = false; scene.add(g); return g;
});

// ---------- prisma (impacto y cierre) ----------
const prism = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 1.5, 3, 1), glassMat({ dispersion: 12, thickness: 1.2, iridescence: 0.3, roughness: 0.02 }));
scene.add(prism);
const prismEdges = new THREE.LineSegments(new THREE.EdgesGeometry(prism.geometry), new THREE.LineBasicMaterial({ color: new THREE.Color(1.4, 1.8, 2.6), transparent: true, opacity: .18, toneMapped: false }));
prism.add(prismEdges);

// ---------- fragmentos de cristal (gancho) ----------
const shards = [];
{
  const r = rng(7);
  const geos = [new THREE.OctahedronGeometry(1), new THREE.TetrahedronGeometry(1), new THREE.IcosahedronGeometry(1, 0), new THREE.CylinderGeometry(.6, .6, 1.4, 3)];
  const sm = glassMat({ dispersion: 9, thickness: 0.8, flatShading: true, envMapIntensity: 3.2, attenuationColor: new THREE.Color(0x6f9bff), attenuationDistance: 1.2 });
  for (let i = 0; i < 22; i++) {
    const m = new THREE.Mesh(geos[i % 4], sm);
    const z = lerp(-9, 7.5, r()), side = r() < .5 ? -1 : 1, near = i % 3 === 0;
    m.userData = { base: V(side * (near ? lerp(0.35, 0.9, r()) : lerp(0.9, 3.2, r())), near ? lerp(-1.4, 1.4, r()) : lerp(-3.6, 3.6, r()), z), rot: V(r() * 6, r() * 6, r() * 6), spin: V(r() - .5, r() - .5, r() - .5).multiplyScalar(2.4), s: lerp(0.18, 0.55, r()) };
    m.scale.setScalar(m.userData.s); scene.add(m); shards.push(m);
  }
}

// ---------- haz de luz y abanico espectral ----------
const beamMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
  uniforms: { uI: { value: 0 }, uT: { value: 0 }, uHead: { value: 1 }, uCol: { value: new THREE.Color(0.55, 0.78, 1.6) } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `varying vec2 vUv; uniform float uI,uT,uHead; uniform vec3 uCol;
    float h(float x){return fract(sin(x*91.7)*43758.5);}
    void main(){ float y=(vUv.y-.5)*2.; float core=exp(-y*y*28.); float halo=exp(-y*y*5.)*.16;
      float streak=.75+.25*sin(vUv.y*140.+uT*3.)*sin(vUv.y*37.-uT*2.);
      float len=smoothstep(0.,.12,vUv.x)*(1.-smoothstep(uHead-.04,uHead,vUv.x));
      vec3 c=(uCol*halo*streak+vec3(1.)*core*1.4)*len*uI;
      gl_FragColor=vec4(c,1.); }`
});
const beam = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), beamMat); scene.add(beam);
const beam2 = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), beamMat); scene.add(beam2); // segundo plano cruzado para volumen
const fanMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
  uniforms: { uI: { value: 0 }, uT: { value: 0 }, uSpread: { value: 1 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `varying vec2 vUv; uniform float uI,uT,uSpread;
    vec3 spec(float x){ return clamp(vec3(abs(x*6.-3.)-1., 2.-abs(x*6.-2.), 2.-abs(x*6.-4.)),0.,1.); }
    void main(){ vec2 p=vUv; float a=(p.y-.5)/(p.x*uSpread+.015); float hh=a*.9+.5;
      float edge=smoothstep(0.,.1,hh)*smoothstep(1.,.9,hh);
      float fall=smoothstep(0.,.04,p.x)*pow(1.-p.x,1.6);
      float shimmer=.85+.15*sin(p.x*30.-uT*6.+hh*12.);
      vec3 c=spec(clamp(hh,0.,1.)*.88)*edge*fall*shimmer*uI*1.6;
      gl_FragColor=vec4(c,1.); }`
});
const fan = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), fanMat); scene.add(fan);

// ---------- partículas con bokeh (profundidad de campo) ----------
const N = 900;
const pGeo = new THREE.BufferGeometry();
{
  const r = rng(3), pos = new Float32Array(N * 3), sd = new Float32Array(N);
  for (let i = 0; i < N; i++) { pos[i * 3] = lerp(-6, 6, r()); pos[i * 3 + 1] = lerp(-7, 7, r()); pos[i * 3 + 2] = lerp(-14, 8, r()); sd[i] = r(); }
  pGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); pGeo.setAttribute('seed', new THREE.BufferAttribute(sd, 1));
}
const pMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false,
  uniforms: { uFocus: { value: 4 }, uT: { value: 0 }, uI: { value: 1 } },
  vertexShader: `attribute float seed; uniform float uFocus,uT; varying float vA; varying float vS; varying vec3 vC;
    void main(){ vec3 p=position; p.y+=sin(uT*.4+seed*40.)*.15+uT*.05*(seed-.5); p.x+=cos(uT*.3+seed*20.)*.12;
      vec4 mv=modelViewMatrix*vec4(p,1.); float d=-mv.z; float coc=abs(d-uFocus)*.55;
      gl_PointSize=(4.+min(coc,3.)*30.)*(2.6/max(d,.5))*(.5+seed);
      vA=clamp(1.2/(1.+coc*coc*1.4),0.,1.)*smoothstep(.2,1.2,d); vS=coc;
      vC=mix(vec3(.45,.7,1.6),vec3(1.2,1.1,1.6),step(.82,seed));
      gl_Position=projectionMatrix*mv; }`,
  fragmentShader: `varying float vA,vS; varying vec3 vC; uniform float uI;
    void main(){ vec2 q=gl_PointCoord*2.-1.; float r=length(q); if(r>1.) discard;
      float disc=smoothstep(1.,.82,r)*(.55+.45*smoothstep(.4,.95,r)*min(vS,1.)); float sharp=exp(-r*r*6.);
      float a=mix(sharp,disc*.45,clamp(vS,0.,1.));
      gl_FragColor=vec4(vC*a*vA*uI*.55,1.); }`
});
const particles = new THREE.Points(pGeo, pMat); scene.add(particles);

// ---------- posproceso ----------
const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
const composer = new EffectComposer(renderer, rt);
composer.setPixelRatio(1); composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bokeh = new BokehPass(scene, camera, { focus: 4, aperture: 0.0025, maxblur: 0.008 });
const noDepth = [bg, beam, beam2, fan, particles, cover, ...cards.map(c => c.children[1])];
{ const orig = bokeh.render.bind(bokeh); bokeh.render = (...a) => { const vis = noDepth.map(o => o.visible); noDepth.forEach(o => o.visible = false); orig(...a); noDepth.forEach((o, i) => o.visible = vis[i]); }; }
composer.addPass(bokeh);
const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.62, 0.5, 0.86);
composer.addPass(bloom);
composer.addPass(new OutputPass());
const finalPass = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uAb: { value: 0.0015 }, uT: { value: 0 }, uFlash: { value: 0 }, uFlashCol: { value: new THREE.Color(0.85, 0.92, 1) }, uFade: { value: 0 }, uWarp: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uAb,uT,uFlash,uFade,uWarp; uniform vec3 uFlashCol; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+uT*61.7)*43758.5453); }
    void main(){ vec2 c=vUv-.5; float r=length(c*vec2(1.,1.777));
      vec2 uv=vUv-c*uWarp*r*r;
      vec2 off=c*(uAb+uWarp*.04)*(.4+r*1.6);
      vec3 col; col.r=texture2D(tDiffuse,uv+off).r; col.g=texture2D(tDiffuse,uv).g; col.b=texture2D(tDiffuse,uv-off).b;
      // radial blur en el impacto
      if(uWarp>.001){ vec3 acc=vec3(0.); for(int i=1;i<=8;i++){ acc+=texture2D(tDiffuse,vUv-c*float(i)*.012*uWarp).rgb; } col=mix(col,acc/8.,clamp(uWarp*1.6,0.,.85)); }
      col*=1.-smoothstep(.55,1.35,r)*.72;                // viñeta
      col+=(h(vUv*vec2(1080.,1920.))-.5)*.045;           // grano
      col=mix(col,uFlashCol,clamp(uFlash,0.,1.));
      col*=1.-uFade;
      gl_FragColor=vec4(col,1.); }`
});
composer.addPass(finalPass);

// ---------- capa de textos (DOM) ----------
const ui = document.getElementById('ui');
const flashEl = document.getElementById('flash');
function layer(html, style) { const d = document.createElement('div'); d.className = 'L'; d.innerHTML = html; Object.assign(d.style, style); ui.appendChild(d); return d; }
function splitChars(el) {
  // envuelve cada carácter en .c respetando palabras
  const walk = node => {
    [...node.childNodes].forEach(n => {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(part => {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(' ')); return; }
          const w = document.createElement('span'); w.className = 'w';
          [...part].forEach(ch => { const s = document.createElement('span'); s.className = 'c'; s.textContent = ch; w.appendChild(s); });
          frag.appendChild(w);
        });
        n.replaceWith(frag);
      } else if (n.nodeType === 1 && !n.classList.contains('c') && !n.classList.contains('keep')) walk(n);
    });
  };
  walk(el);
  el.querySelectorAll('.sp').forEach(sp => {
    sp.style.background = 'none';
    const cs = [...sp.querySelectorAll('.c')], n = cs.length;
    cs.forEach((c, i) => { c.classList.add('spc'); c.dataset.k = n > 1 ? i / (n - 1) : 0; c.style.backgroundSize = `${n * 110}% 100%`; });
  });
  return [...el.querySelectorAll('.c, .keep')];
}
// anima una capa: entrada por letras (desenfoque + subida) y salida
function animLayer(L, t, o) {
  const { tin, tout = 1e9, st = 0.025, dur = 0.6, dy = 60, blur = 18, outDur = 0.35, outDy = -40, scaleIn = 1, outBlur = 20, outMode = 'up' } = o;
  const vis = t > tin - 0.05 && t < tout + outDur + st * L.ch.length + 0.05;
  L.el.style.opacity = vis ? 1 : 0; if (!vis) return;
  const n = L.ch.length;
  L.ch.forEach((s, i) => {
    const p = eexpo(seg(t, tin + i * st, tin + i * st + dur));
    const q = ein(seg(t, tout + (outMode === 'rev' ? (n - i) : i) * st * .5, tout + (outMode === 'rev' ? (n - i) : i) * st * .5 + outDur));
    const a = p * (1 - q);
    const y = (1 - p) * dy + q * outDy, b = (1 - p) * blur + q * outBlur, sc = lerp(scaleIn, 1, p);
    s.style.opacity = a.toFixed(3);
    s.style.transform = `translate3d(0,${y.toFixed(1)}px,0) scale(${sc.toFixed(3)})`;
    s.style.filter = b > 0.3 ? `blur(${b.toFixed(1)}px)` : 'none';
  });
}
function mk(html, style, opts) { const el = layer(html, style); return { el, ch: splitChars(el), opts }; }

const L = {};
// 1 · gancho
L.h1 = mk(`<div class="disp shadow" style="font-size:150px">¿Tu negocio</div>`, { top: '640px' }, { tin: .22, tout: 1.62, st: .03, dy: 90 });
L.h2 = mk(`<div class="disp sp" style="font-size:250px;line-height:1.05">se ve?</div>`, { top: '820px' }, { tin: .62, tout: 1.7, st: .05, dy: 120, blur: 28, scaleIn: 1.25 });
// 2 · presentación
L.p1 = mk(`<div class="pill"><span class="dot keep"></span>NUVO · Páginas web para negocios</div>`, { top: '170px' }, { tin: 3.2, tout: 5.75, st: .012 });
L.p2 = mk(`<div class="disp shadow" style="font-size:96px">Tan claras que se ve</div><div class="disp sp" style="font-size:112px;margin-top:6px">todo lo que vales.</div>`, { top: '1590px' }, { tin: 3.7, tout: 5.7, st: .022, dy: 50 });
// 3 · demostración
const bene = (big, small, top) => mk(`<div class="disp shadow" style="font-size:230px;letter-spacing:-.05em"><span class="sp">${big}</span></div><div class="shadow" style="font:500 50px Inter;color:#d8e6ff;margin-top:6px">${small}</div>`, { top }, {});
L.b1 = bene('7 días', 'de la idea a tu sitio en línea', '150px'); L.b1.opts = { tin: 6.35, tout: 7.7, st: .03 };
L.b2 = bene('100%', 'adaptada a celular', '150px'); L.b2.opts = { tin: 8.3, tout: 9.7, st: .03 };
L.b3 = bene('1 clic', 'y tu cliente ya te escribió', '150px'); L.b3.opts = { tin: 10.3, tout: 11.45, st: .03 };
// 4 · impacto
L.i1 = mk(`<div class="disp shadow" style="font-size:170px">Tu negocio,</div>`, { top: '560px' }, { tin: 12.25, tout: 14.55, st: .035, dy: 80, blur: 26 });
L.i2 = mk(`<div class="disp sp" style="font-size:196px">bien visto.</div>`, { top: '745px' }, { tin: 12.75, tout: 14.6, st: .05, dy: 110, blur: 34, scaleIn: 1.35 });
L.i3 = mk(`<div class="mono" style="color:#9fc4ff">Ya no hay razón para pasar desapercibido</div>`, { top: '1010px' }, { tin: 13.35, tout: 14.5, st: .01, dy: 20, blur: 10 });
// 5 · cierre
L.e1 = mk(`<div style="display:inline-flex;align-items:center;gap:26px"><img class="keep" src="assets/logo.png" style="width:120px;height:120px;filter:drop-shadow(0 0 20px rgba(127,216,255,.6))"><span style="font:400 130px Inter;letter-spacing:-.02em">NU<b style="font-weight:700">VO</b></span></div>`, { top: '820px' }, { tin: 15.35, st: .04, dy: 40, blur: 22 });
L.e2 = mk(`<div style="font:500 44px Inter;color:#b3aac4">Páginas web para negocios</div>`, { top: '1000px' }, { tin: 15.75, st: .012, dy: 24 });
L.e3 = mk(`<div class="cta keep">Cotiza tu página por WhatsApp <span style="font-size:46px">→</span></div>`, { top: '1250px' }, { tin: 16.25, dy: 60, blur: 16 });
L.e4 = mk(`<div style="font:600 64px Inter;letter-spacing:.02em;color:#f3f1ec">866 135 2460</div><div class="mono" style="margin-top:22px;color:#7fd8ff;font-size:24px">Lista en unos 7 días · Agenda abierta</div>`, { top: '1440px' }, { tin: 16.7, st: .018, dy: 30 });

// ---------- coreografía ----------
const tmp = new THREE.Vector3();
function placeBeam(from, to, width, head = 1) {
  for (const [m, rotExtra] of [[beam, 0], [beam2, Math.PI / 2]]) {
    const len = from.distanceTo(to);
    m.position.copy(from).add(to).multiplyScalar(.5);
    m.scale.set(len, width, 1);
    m.quaternion.setFromUnitVectors(V(1, 0, 0), tmp.copy(to).sub(from).normalize());
    m.rotateX(rotExtra);
  }
  beamMat.uniforms.uHead.value = head;
}
function placeFan(origin, dir, len, spreadW) {
  fan.position.copy(origin).add(dir.clone().multiplyScalar(len / 2));
  fan.scale.set(len, spreadW, 1);
  fan.quaternion.setFromUnitVectors(V(1, 0, 0), dir.clone().normalize());
}

function setTime(t) {
  const SC = t < 2 ? 1 : t < 6 ? 2 : t < 12 ? 3 : t < 15 ? 4 : 5;
  bgMat.uniforms.uT.value = t; beamMat.uniforms.uT.value = t; fanMat.uniforms.uT.value = t; pMat.uniforms.uT.value = t;
  finalPass.uniforms.uT.value = t;

  // visibilidad por escena
  phone.visible = SC === 2 || SC === 3;
  shards.forEach(s => s.visible = SC === 1);
  prism.visible = SC >= 4;
  cards.forEach(c => c.visible = false);

  let camPos, target, roll = 0, fov = 34, focus = 4, aperture = 0.0022;
  let flash = 0, warp = 0, ab = 0.0012, fade = 0;
  beamMat.uniforms.uI.value = 0; fanMat.uniforms.uI.value = 0;

  if (SC === 1) {
    // Gancho: la cámara atraviesa un campo de cristales mientras un haz azul corta la oscuridad
    const k = seg(t, 0, 2);
    camPos = V(Math.sin(k * 2) * .25, .15 - k * .2, lerp(11, 4.2, eio(k) * .6 + k * .4));
    target = V(0, 0, camPos.z - 6);
    roll = lerp(.16, -.05, eio(k));
    fov = lerp(40, 33, k);
    shards.forEach((s, i) => {
      const u = s.userData; s.position.copy(u.base); s.position.y += Math.sin(t * .8 + i) * .1;
      s.rotation.set(u.rot.x + u.spin.x * t, u.rot.y + u.spin.y * t, u.rot.z + u.spin.z * t);
    });
    const bk = eexpo(seg(t, .08, .5));
    placeBeam(V(-9, 7, -8), V(9, -5, -2), 0.9, bk);
    beamMat.uniforms.uI.value = 1.4 * bk * (1 - seg(t, 1.75, 2));
    flash = bump(t, 0, .1, .4) * .65 + bump(t, 1.82, 1.97, 2.1) * .9;
    ab = 0.0025 + bump(t, 1.6, 1.95, 2.05) * .012;
    warp = bump(t, 1.7, 1.97, 2.08) * .7;
    focus = 6; aperture = 0.004;
    bgMat.uniforms.uGlow.value.set(-.4, .5, -1).normalize();
  }

  if (SC === 2 || SC === 3) {
    // Presentación + demostración alrededor del teléfono de cristal
    const k2 = seg(t, 2, 6), k3 = seg(t, 6, 12);
    // giro del teléfono: de espaldas (logo) a frente
    let ry = lerp(-2.75, -0.32, eout(seg(t, 2, 3.4)));
    let rx = lerp(0.35, 0.08, eout(seg(t, 2, 3.6)));
    let px = 0, py = lerp(-0.6, 0, eout(seg(t, 2, 3.2))), pz = 0;
    ry += Math.sin(t * .7) * .04; rx += Math.sin(t * .9) * .02;
    if (SC === 3) {
      ry = lerp(-0.32, 0.38, eio(seg(t, 6, 6.6))) + Math.sin(t * .7) * .04;
      px = lerp(0, -0.42, eio(seg(t, 6, 6.6)));
      // en el último beneficio regresa al centro para la inmersión
      px = lerp(px, 0, eio(seg(t, 11.1, 11.7))); ry = lerp(ry, 0, eio(seg(t, 11.1, 11.7)));
      py = lerp(0, -0.18, eio(seg(t, 6, 6.6)));
      py = lerp(py, 0, eio(seg(t, 11.1, 11.7)));
    }
    phone.position.set(px, py, pz); phone.rotation.set(rx, ry, Math.sin(t * .5) * .015);

    if (SC === 2) {
      const a = eio(k2);
      camPos = V(lerp(2.4, 0.7, a), lerp(-0.9, 0.0, a), lerp(6.6, 5.6, a));
      target = V(lerp(0.3, 0, a), lerp(-0.3, -0.1, a), 0);
      roll = lerp(-.08, .015, a); fov = 34;
    } else {
      const a = eio(seg(t, 6, 7));
      camPos = V(lerp(0.7, 0.45, a), lerp(0.0, 0.2, a), lerp(5.6, 6.1, a) - seg(t, 7, 11) * .35);
      target = V(lerp(0, 0.1, a), lerp(-0.1, 0.25, a), 0);
      roll = .015 + Math.sin(t * .6) * .01;
      // inmersión dentro de la pantalla
      const d = ein(seg(t, 11.45, 12.0));
      camPos.lerp(V(0, 0.02, 0.35), d); target.lerp(V(0, 0.02, 0), d * .9);
      fov = lerp(34, 46, d); roll = lerp(roll, -.12, d);
      warp = d * .9; ab = 0.0012 + d * .01;
      flash = ein(seg(t, 11.8, 12.0)) * .95;
    }
    focus = camPos.distanceTo(phone.position); aperture = 0.0028 * (1 - seg(t, 11.3, 11.7) * .85);

    // haz de luz que golpea el teléfono y se abre en espectro
    const hit = eexpo(seg(t, 2.3, 2.9));
    const sp = phone.position.clone();
    placeBeam(V(-6, 5.5, -3.5), sp.clone().add(V(0.1, 0.25, -0.05)), 0.55, hit);
    beamMat.uniforms.uI.value = (0.9 * hit + bump(t, 2.75, 2.9, 3.4) * 1.2) * (SC === 3 ? lerp(1, .55, seg(t, 6, 6.6)) : 1);
    const fdir = V(1, -0.62, 0.15).normalize();
    placeFan(sp.clone().add(V(0.2, 0.1, -0.1)), fdir, 5.5, 4.4);
    fanMat.uniforms.uI.value = eout(seg(t, 2.7, 3.4)) * (0.9 + Math.sin(t * 2) * .1) * (SC === 3 ? lerp(1, .5, seg(t, 6, 6.6)) : 1);
    flash = Math.max(flash, bump(t, 1.95, 2.0, 2.25) * .9, bump(t, 2.75, 2.85, 3.2) * .25);
    ab = Math.max(ab, 0.0012 + bump(t, 1.95, 2.0, 2.4) * .01);
    warp = Math.max(warp, bump(t, 1.95, 2.0, 2.35) * .6);

    // tarjetas de cristal que salen de la pantalla
    if (SC === 3) {
      const slots = [V(0.5, 0.42, 0.5), V(0.56, -0.2, 0.62), V(0.5, -0.82, 0.74)];
      cards.forEach((c, i) => {
        const t0 = 6.35 + i * 2.0;
        if (t < t0) return;
        c.visible = true;
        const p = eout(seg(t, t0, t0 + .75)), pb = eback(seg(t, t0, t0 + .85));
        const from = phone.position.clone().add(V(0, 0, 0.1));
        const slot = slots[i];
        c.position.copy(from).lerp(slot, pb);
        c.position.y += Math.sin(t * 1.3 + i) * .025;
        const s = lerp(0.22, 0.66, p); c.scale.setScalar(s);
        c.rotation.set(lerp(-0.6, -0.08, p) + Math.sin(t + i) * .03, lerp(1.2, -0.38, p) + Math.sin(t * .8 + i) * .05, lerp(.4, 0.02 * (i - 1), p));
        // al final se apartan para la inmersión
        const out = eio(seg(t, 11.1, 11.7));
        c.position.x += out * 1.8; c.position.z += out * .6; c.rotation.y -= out * .8;
      });
    }
    bgMat.uniforms.uGlow.value.set(-.5, .45, -1).normalize();
  }

  if (SC === 4 || SC === 5) {
    // Impacto: prisma gigante dentro del haz, espectro total y frase
    const k4 = seg(t, 12, 15), k5 = seg(t, 15, 19);
    const ry = t * 0.55 + 0.4, rx = 0.25 + Math.sin(t * .6) * .1;
    let s = lerp(1.25, 1.0, eout(k4)), py = 0.15;
    if (SC === 5) { s = lerp(1.0, 0.5, eio(seg(t, 15, 15.8))); py = lerp(0.15, 1.12, eio(seg(t, 15, 15.8))); }
    prism.position.set(0, py, 0); prism.rotation.set(rx, ry, 0.35); prism.scale.setScalar(s);
    const a = eout(k4);
    camPos = V(Math.sin(t * .3) * .3, lerp(-0.4, 0.2, a), lerp(3.4, 5.2, a));
    if (SC === 5) camPos = V(Math.sin(t * .3) * .2, 0.2 - seg(t, 15, 19) * .1, lerp(5.2, 5.6, eio(seg(t, 15, 19))));
    target = V(0, SC === 5 ? lerp(0.15, 0.35, eio(seg(t, 15, 15.8))) : 0.1, 0);
    roll = lerp(.18, .02, eexpo(k4)) * (SC === 4 ? 1 : 0);
    fov = SC === 4 ? lerp(46, 34, eexpo(seg(t, 12, 12.6))) : 34;
    const bIn = eexpo(seg(t, 12, 12.4));
    placeBeam(V(-7, 4.5, -2.5), prism.position.clone(), SC === 4 ? 0.7 : 0.45, bIn);
    beamMat.uniforms.uI.value = 1.3 * bIn + bump(t, 12, 12.05, 12.5) * 1.5;
    placeFan(prism.position.clone().add(V(0.15, -0.05, 0)), V(1, -0.55, 0.2).normalize(), SC === 4 ? 7 : 5, SC === 4 ? 5.5 : 4);
    fanMat.uniforms.uI.value = eout(seg(t, 12.05, 12.6)) * 1.15 * (SC === 5 ? lerp(1, .45, eio(seg(t, 15, 16))) : 1);
    flash = Math.max(1 - eout(seg(t, 12, 12.45)), 0) * .95 + bump(t, 14.85, 15.0, 15.3) * .85;
    warp = (1 - eout(seg(t, 12, 12.5))) * .9 + bump(t, 14.8, 15, 15.25) * .6;
    ab = 0.0012 + (1 - eout(seg(t, 12, 12.6))) * .012 + bump(t, 14.85, 15, 15.3) * .01;
    focus = camPos.distanceTo(prism.position); aperture = 0.003;
    fade = SC === 5 ? ein(seg(t, 18.55, 19)) : 0;
    bgMat.uniforms.uGlow.value.set(-.3, .3, -1).normalize();
    // partículas de los cristales
  }

  camera.position.copy(camPos); camera.fov = fov; camera.updateProjectionMatrix();
  camera.up.set(0, 1, 0); camera.lookAt(target); camera.rotateZ(roll);
  pMat.uniforms.uFocus.value = focus;
  bokeh.uniforms.focus.value = focus; bokeh.uniforms.aperture.value = aperture;
  finalPass.uniforms.uFlash.value = flash; finalPass.uniforms.uWarp.value = warp; finalPass.uniforms.uAb.value = ab; finalPass.uniforms.uFade.value = fade;
  rimL.position.set(-3 + Math.sin(t * .5), 1.5, -2); rimR.intensity = 25 + Math.sin(t * 1.3) * 6;

  drawScreen(t);

  // textos
  for (const key in L) animLayer(L[key], t, L[key].opts);
  // shimmer del gradiente arcoíris
  document.querySelectorAll('.spc').forEach(e => e.style.backgroundPosition = `${(Number(e.dataset.k) * 100 + Math.sin(t * 1.4) * 18).toFixed(1)}% 50%`);
  // halo del botón final
  const cta = document.querySelector('.cta'); if (cta) { cta.style.setProperty('--hp', `${(t * 40) % 200}%`); cta.style.setProperty('--ho', (0.45 + 0.35 * Math.sin(t * 3)).toFixed(2)); }
  // salida global de los textos del cierre
  const endFade = ein(seg(t, 18.55, 19));
  ['e1', 'e2', 'e3', 'e4'].forEach(k => { L[k].el.style.filter = endFade > 0 ? `blur(${endFade * 12}px)` : 'none'; if (t > 15) L[k].el.style.opacity = (1 - endFade).toFixed(3); });
  // destellos sobre el texto también
  flashEl.style.background = '#e4eeff'; flashEl.style.opacity = (flash * .85).toFixed(3);
}

window.renderAt = (t) => { setTime(t); composer.render(); return true; };
window.ready = (async () => {
  await Promise.all([loadImg('logo', 'assets/logo.png'), loadImg('hero', 'assets/hero.jpg')]);
  await Promise.all(['400 80px Fraunces', 'italic 400 80px Fraunces', '500 80px Fraunces', '400 40px Inter', '500 40px Inter', '600 40px Inter', '700 40px Inter'].map(f => document.fonts.load(f)));
  await document.fonts.ready;
  // texturas de tarjetas dependen de fuentes: rehacerlas ya cargadas
  cards.forEach((c, i) => { const [ic, ti, ch, col] = cardsData[i]; c.children[1].material.map = cardTexture(ic, ti, ch, col); });
  await new Promise(r => { const ck = () => logoTex.image ? r() : setTimeout(ck, 20); ck(); });
  renderer.compile(scene, camera);
  return true;
})();
