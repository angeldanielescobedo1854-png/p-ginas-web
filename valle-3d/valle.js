// Visor en tiempo real del valle. El relieve es la misma fórmula que fuente/terreno.py.
// Ejes: X = derecha, Y = arriba, -Z = al frente (la "y" de Blender es -z aquí).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = id => document.getElementById(id);
const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
const movil = matchMedia('(pointer: coarse)').matches;

/* ---------- azar repetible ---------- */
let semilla = 7;
const azar = () => {
  semilla = (semilla + 0x6D2B79F5) | 0;
  let t = Math.imul(semilla ^ (semilla >>> 15), 1 | semilla);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const entre = (a, b) => a + (b - a) * azar();
const normal = (m, s) => m + s * Math.sqrt(-2 * Math.log(1 - azar())) * Math.cos(6.28318 * azar());

/* ---------- relieve ---------- */
const COLINA = { x: 6.3, y: 20.5, rx: 5.7, ry: 7.0, h: 3.2 };
const ONDAS = [
  [47, .35, 1.1, .26], [31, 1.45, 4, .17], [19, 2.3, .4, .10],
  [11.3, .9, 2.2, .055], [6.7, 2.75, 5.1, .03], [3.9, 1.85, 3.3, .018],
];
const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const { sin, cos, exp, hypot, atan2, PI } = Math;

function altura(x, y) {
  let z = 0;
  for (const [L, a, f, amp] of ONDAS) z += amp * sin((x * cos(a) + y * sin(a)) * 2 * PI / L + f);
  const c = COLINA, dx = (x - c.x) / c.rx, dy = (y - c.y) / c.ry, ang = atan2(dy, dx);
  const k = 1 + .09 * cos(ang + 2.6) + .10 * sin(2 * ang + .7) + .05 * sin(3 * ang + 2.1);
  z += c.h / (1 + .62 * ((dx * dx + dy * dy) / (k * k)) ** 1.45) ** 2;
  z += .55 * exp(-(((x - .8) / 4.5) ** 2 + ((y - 24.5) / 5.5) ** 2));
  const d = hypot(x, y), th = atan2(x, y);
  if (d < 170) return z;                                   // cerca no hay montes: se ahorra el cálculo
  z += 34 * suave(170, 620, d) * (.62 + .26 * sin(3 * th + .6) + .15 * sin(7 * th + 2) + .07 * sin(17 * th + 1) + .03 * sin(41 * th));
  z += 95 * suave(700, 1900, d) * (.60 + .24 * sin(4 * th + 3.4) + .16 * sin(9 * th + .3) + .06 * sin(23 * th + 2) + .03 * sin(57 * th + 1));
  return z;
}
function pendiente(x, y) {
  const e = .15;
  return new THREE.Vector3(altura(x - e, y) - altura(x + e, y), 2 * e, altura(x, y + e) - altura(x, y - e)).normalize();
}

/* ---------- escena ---------- */
const lienzo = $('lienzo');
const render = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance' });
let escalaPx = Math.min(devicePixelRatio, movil ? 1.3 : 1.75);
render.setPixelRatio(escalaPx);
render.outputColorSpace = THREE.LinearSRGBColorSpace;      // los shaders ya entregan el color revelado
const escena = new THREE.Scene();
const camara = new THREE.PerspectiveCamera(40, 1, .05, 6000);

const az = -100 * PI / 180, el = 23 * PI / 180;
const uni = {
  uSol: { value: new THREE.Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el)) },
  uT: { value: 0 },
  uViento: { value: 0 },
  uRaf: { value: null },
  uAncho: { value: 1 },                    // con menos matas, cada una cubre más
  uCielo: { value: null },
};

const RAFAGA = /* glsl */`
// Ráfagas que recorren el valle: las mismas ondas de fuente/terreno.py (RAFAGAS). Devuelve 0..1.
float onda(vec2 p,float L,float a,float n,float f){ float k=6.2831853/L; return sin(k*(p.x*cos(a)+p.y*sin(a))-uT*n*1.2566371+f); }
float rafaga(vec2 xz){
  vec2 p=vec2(xz.x,-xz.y);
  p+=vec2(1.3*sin(p.y*.33),.9*sin(p.x*.41));
  float s=.46*onda(p,14.5,.40,1.,.4)+.30*onda(p,7.6,-.10,2.,2.1)+.18*onda(p,5.1,.73,3.,4.4)+.10*onda(p,3.,.13,5.,1.2);
  return smoothstep(-.55,.85,s*(.8+.2*sin(uT*.37)));
}`;

const COMUN = /* glsl */`
uniform vec3 uSol; uniform float uT, uViento; uniform sampler2D uRaf; uniform float uAncho;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float ruido(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float s=0.,a=.5; for(int i=0;i<4;i++){ s+=a*ruido(p); p=p*2.03+17.1; a*=.5; } return s; }
float nube(vec2 p){ float d=distance(p,vec2(4.,-18.)); return 1.-smoothstep(.42,.60,fbm(p*.0125+vec2(3.1,1.7)))*smoothstep(28.,60.,d)*.72; }
vec3 revelar(vec3 c, float d){
  c=mix(c, vec3(.31,.385,.50), 1.-exp(-d/5200.));
  c=1.-exp(-1.35*max(c,0.));
  c=mix(12.92*c, 1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055, step(.0031308,c));
  c=clamp((c-.025)/.965,0.,1.);
  return c+.45*c*(1.-c)*(c-.42);
}`;

/* ---------- pasto ---------- */
const matPasto = new THREE.ShaderMaterial({
  side: THREE.DoubleSide, uniforms: uni,
  vertexShader: COMUN + /* glsl */`
attribute vec3 tinte; attribute vec4 lugar; attribute vec4 forma; attribute vec3 luz;   // lugar: xyz+giro · forma: escala, nx, nz, azar · luz: sol, brillo, tono
varying vec3 vT, vN, vS, vP; varying float vSol, vAz, vM, vR, vL;
void main(){
  float c=cos(lugar.w), s=sin(lugar.w);
  mat3 R=mat3(c,0.,-s, 0.,1.,0., s,0.,c);
  vec3 p=R*position*forma.x; p.xz*=uAncho;
  float t=tinte.x, h2=t*t;
  float raf=texture2D(uRaf,lugar.xz/256.+.5).r;
  // cada mata se dobla desde la base; la hoja tiembla más cuando la ráfaga la vence
  float ang=(.03+.33*raf)*(.75+.5*forma.w)+sin(uT*(5.+4.*forma.w)+forma.w*97.)*(.010+.030*raf);
  ang=mix(.10,ang,uViento)*t;
  float ale=sin(uT*(3.5+4.*tinte.y)+tinte.y*211.+forma.w*40.)*.026*h2*uViento;
  float ca=cos(ang), sa=sin(ang); vec2 rumbo=vec2(.961,-.276);
  float y0=p.y; p.y=y0*ca; p.xz+=rumbo*y0*sa+vec2(ale,ale*.6);
  vec4 w=vec4(p+lugar.xyz,1.);
  vec3 q=w.xyz;
  vR=(raf-.45)*uViento; vT=tinte; vN=R*normal; vS=vec3(forma.y,sqrt(max(0.,1.-forma.y*forma.y-forma.z*forma.z)),forma.z);
  vP=q; vAz=forma.w; vSol=luz.x; vM=luz.y; vL=luz.z;
  gl_Position=projectionMatrix*viewMatrix*w;
}`,
  fragmentShader: COMUN + /* glsl */`
varying vec3 vT, vN, vS, vP; varying float vSol, vAz, vM, vR, vL;
void main(){
  float d=distance(cameraPosition,vP);
  float t=mix(vT.x,.80,smoothstep(14.,90.,d)*.62);          // de lejos solo se ven las puntas
  vec3 col=mix(vec3(.018,.050,.008),vec3(.060,.138,.018),smoothstep(0.,.45,t));
  col=mix(col,vec3(.165,.275,.045),smoothstep(.35,1.,t));
  col=mix(col,vec3(.036,.108,.026),smoothstep(.45,1.,vT.y)*.65);
  col=mix(col,vec3(.235,.325,.055),vL*.5*smoothstep(.1,.8,t));
  col*=mix(.70,1.28,vM)*mix(.86,1.14,vAz);
  col=mix(col,vec3(.42,.35,.15),vT.z);
  vec3 V=normalize(cameraPosition-vP), N=normalize(vN);
  if(dot(N,V)<0.) N=-N;
  vec3 Ns=normalize(vS);
  N=normalize(mix(N,Ns,mix(.45,.88,smoothstep(5.,40.,d))));
  float nl=dot(N,uSol);
  float talud=smoothstep(-.12,.45,dot(Ns,uSol));
  float som=mix(.06,1.,smoothstep(.12,.92,t))*vSol*mix(.25,1.,talud);
  vec3 sol=vec3(3.75,3.15,2.25);
  float dif=max(nl,0.)*.62+.16;
  float contra=pow(max(dot(-V,uSol),0.),3.);
  float atras=max(-nl,0.)*.42+contra*.55;
  vec3 H=normalize(V+uSol);
  float brillo=pow(max(dot(N,H),0.),26.)*.10*smoothstep(.25,.8,t);
  float ao=mix(.16,1.,smoothstep(0.,.85,t));
  vec3 amb=mix(vec3(.16,.20,.10),vec3(.50,.62,.82),.5+.5*N.y)*ao*1.05;
  vec3 c=col*(sol*som*dif+amb)+col*vec3(1.25,1.3,.55)*sol*som*atras+sol*som*brillo*.30;
  c*=1.+.20*vR*smoothstep(.2,.9,t);                          // la ráfaga aclara el pasto al peinarlo
  gl_FragColor=vec4(revelar(c,d),1.);
}`,
});

/* ---------- lo que no cambia se calcula una sola vez, al sembrar ---------- */
const fr = v => v - Math.floor(v);
function h21(x, y) { x = fr(x * 123.34); y = fr(y * 456.21); const d = x * (x + 45.32) + y * (y + 45.32); return fr((x + d) * (y + d)); }
function ruido(x, y) {
  const i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j;
  u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
  return (h21(i, j) * (1 - u) + h21(i + 1, j) * u) * (1 - v) + (h21(i, j + 1) * (1 - u) + h21(i + 1, j + 1) * u) * v;
}
function fbm(x, y) { let s = 0, a = .5; for (let i = 0; i < 4; i++) { s += a * ruido(x, y); x = x * 2.03 + 17.1; y = y * 2.03 + 17.1; a *= .5; } return s; }
const nube = (x, z) => 1 - suave(.42, .60, fbm(x * .0125 + 3.1, z * .0125 + 1.7)) * suave(28, 60, hypot(x - 4, z + 18)) * .72;

const lienzoRaf = new THREE.WebGLRenderTarget(256, 256, { depthBuffer: false });
uni.uRaf.value = lienzoRaf.texture;
const escRaf = new THREE.Scene(), camRaf = new THREE.Camera();
escRaf.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  depthTest: false, uniforms: { uT: uni.uT },
  vertexShader: 'varying vec2 vXZ; void main(){ vXZ=position.xy*128.; gl_Position=vec4(position.xy,0.,1.); }',
  fragmentShader: `uniform float uT; varying vec2 vXZ;\n${RAFAGA}\nvoid main(){ gl_FragColor=vec4(rafaga(vXZ),0.,0.,1.); }`,
})));

/** Una mata de hojas curvas y afiladas, con pocos triángulos. */
function mata(hojas, radio, alto, ancho, segs, curva, espigas = 0) {
  const pos = [], nor = [], tin = [], idx = [];
  for (let h = 0; h < hojas + espigas; h++) {
    const esp = h >= hojas, a = entre(0, 2 * PI), r = radio * Math.sqrt(azar());
    const L = entre(...alto) * (esp ? 1.35 : 1), w = entre(...ancho) * (esp ? .24 : 1);
    const g = a + normal(0, .9), dx = cos(g), dz = sin(g);
    const inc = Math.abs(normal(.1, .12)), cur = Math.abs(normal(curva, curva * .5)) * (esp ? .45 : 1), tor = normal(0, .7);
    const seca = azar() < .025 ? entre(.45, .9) : 0, tono = azar(), pajiza = entre(0, .45);
    let px = r * cos(a), py = -.02, pz = r * sin(a);
    const n = esp ? segs + 2 : segs;
    const base = pos.length / 3;
    for (let k = 0; k <= n; k++) {
      const s = k / n, ang = inc + cur * s ** 1.6;
      let an = w * .5 * (.55 + .45 * Math.min(s / .3, 1)) * (1 - Math.max(0, (s - .35) / .65) ** 1.7);
      if (esp) an = w * .5 * (.8 + 2.4 * exp(-(((s - .88) / .1) ** 2)));
      const ct = cos(tor * s), st = sin(tor * s), lx = -dz * ct + dx * st, lz = dx * ct + dz * st;
      const nx = -cos(ang) * dx, ny = sin(ang), nz = -cos(ang) * dz;
      const T = [s, tono, esp ? suave(.55, .85, s) * .62 : Math.max(seca, Math.max(0, (s - .88) / .12) * pajiza)];
      const punta = k === n;
      for (const m of punta ? [0] : [-1, 1]) {
        pos.push(px + lx * an * m, py, pz + lz * an * m);
        nor.push(nx + lx * m * .55, ny, nz + lz * m * .55);     // normales abiertas: la hoja parece plegada
        tin.push(...T);
      }
      if (k < n) {
        const b = base + k * 2;
        if (k < n - 1) idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); else idx.push(b, b + 1, b + 2);
        px += sin(ang) * L / n * dx; py += cos(ang) * L / n; pz += sin(ang) * L / n * dz;
      }
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute('tinte', new THREE.Float32BufferAttribute(tin, 3));
  geo.setIndex(idx);
  return geo;
}

const parcelas = [];
const ondula = (x, y) => sin(x * .9 + 1.7 * sin(y * .37)) * sin(y * .71 + 1.3 * sin(x * .43)) + .6 * sin(x * .23 + y * .31 + 1);

/** Siembra un anillo en sectores, para que la GPU descarte lo que no se ve. */
function sembrar(geos, r0, r1, dens, esc, sectores, anillos) {
  for (let q = 0; q < anillos; q++) for (let s = 0; s < sectores; s++) {
    const a0 = s / sectores * 2 * PI, a1 = (s + 1) / sectores * 2 * PI;
    const R0 = Math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * q / anillos), R1 = Math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * (q + 1) / anillos);
    const n = Math.round((a1 - a0) / 2 * (R1 * R1 - R0 * R0) * dens);
    const lugar = new Float32Array(n * 4), forma = new Float32Array(n * 4), luz = new Float32Array(n * 3), caja = new THREE.Box3(), v = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      const r = Math.sqrt(entre(R0 * R0, R1 * R1)), a = entre(a0, a1), x = r * sin(a), y = r * cos(a), z = altura(x, y), N = pendiente(x, y);
      let e = entre(...esc) * (1 + .17 * ondula(x, y));
      if (r0 === 0) e *= r < .5 ? 0 : Math.min(1, Math.max(.5, .55 + .45 * (r - .5) / 2.2));
      lugar.set([x, z, -y, entre(0, 2 * PI)], i * 4);
      forma.set([e, N.x, N.z, azar()], i * 4);
      luz.set([nube(x, -y), ruido(x * .31 + 4, -y * .31 + 4), suave(.40, .66, fbm(x * .11, -y * .11))], i * 3);
      caja.expandByPoint(v.set(x, z, -y));
    }
    const g = new THREE.InstancedBufferGeometry().copy(geos[(s + q) % geos.length]);
    g.setAttribute('lugar', new THREE.InstancedBufferAttribute(lugar, 4));
    g.setAttribute('forma', new THREE.InstancedBufferAttribute(forma, 4));
    g.setAttribute('luz', new THREE.InstancedBufferAttribute(luz, 3));
    g.instanceCount = n;
    g.boundingSphere = caja.expandByScalar(1).getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(g, matPasto);
    m.userData.n = n; m.renderOrder = r0 + (R1 - r0) / 10;      // de cerca a lejos: lo tapado no se pinta
    escena.add(m); parcelas.push(m);
  }
}

/* ---------- suelo ---------- */
const matSuelo = new THREE.ShaderMaterial({
  uniforms: uni,
  vertexShader: 'varying vec3 vP,vN; void main(){ vP=position; vN=normal; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
  fragmentShader: COMUN + /* glsl */`
varying vec3 vP,vN;
void main(){
  float d=distance(cameraPosition,vP), r=length(vP.xz);
  vec3 cerca=mix(vec3(.014,.030,.007),vec3(.036,.064,.014),fbm(vP.xz*9.));
  vec3 lejos=mix(vec3(.050,.112,.020),vec3(.125,.200,.040),smoothstep(.36,.62,fbm(vP.xz*.03)));
  lejos=mix(lejos,vec3(.040,.095,.016),smoothstep(.35,.75,fbm(vP.xz*1.1))*.5*exp(-d/500.));
  lejos=mix(lejos,vec3(.018,.045,.014),smoothstep(.50,.56,fbm(vP.xz*.0085+5.))*smoothstep(420.,800.,r)*.9);
  cerca=mix(cerca,vec3(.050,.105,.018),clamp((uAncho-1.)*1.3,0.,.8));
  vec3 col=mix(cerca,lejos,smoothstep(40.,105.,r));
  vec3 N=normalize(vN);
  float nl=max(dot(N,uSol),0.);
  vec3 c=col*(vec3(3.75,3.15,2.25)*nl*nube(vP.xz)*mix(.35,1.,smoothstep(40.,105.,r))+vec3(.44,.54,.70)*.8);
  gl_FragColor=vec4(revelar(c,d),1.);
}`,
});
function suelo() {
  const NA = 420, R = [];
  for (let i = 0; i < 90; i++) R.push(.3 + i * .5);
  for (let r = 45.5; r < 3300; r *= 1.045) R.push(r);
  const pos = [0, altura(0, 0), 0], idx = [];
  for (const r of R) for (let j = 0; j < NA; j++) { const a = j / NA * 2 * PI, x = r * sin(a), y = r * cos(a); pos.push(x, altura(x, y), -y); }
  for (let j = 0; j < NA; j++) idx.push(0, 1 + (j + 1) % NA, 1 + j);
  for (let i = 0; i < R.length - 1; i++) for (let j = 0; j < NA; j++) {
    const a = 1 + i * NA + j, b = 1 + i * NA + (j + 1) % NA, c = a + NA, e = b + NA;
    idx.push(a, b, e, a, e, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, matSuelo); matSuelo.side = THREE.DoubleSide; m.frustumCulled = false; m.renderOrder = 500;
  escena.add(m);
}

/* ---------- árboles lejanos ---------- */
function arboles() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 128;
  const x = c.getContext('2d');
  for (let k = 0; k < 4; k++) for (let b = 0; b < 12; b++) {
    const cx = k * 128 + 64 + normal(0, 17), cy = entre(34, 100), r = entre(13, 25) * (1.25 - (100 - cy) / 130);
    for (let i = 0; i < 420; i++) {
      const a = entre(0, 2 * PI), q = r * Math.sqrt(azar()), px = cx + q * cos(a), py = cy + q * sin(a) * .85;
      const l = .32 + .5 * (1 - py / 128) + .22 * (k * 128 + 64 - px) / 64 + entre(-.12, .12);
      x.fillStyle = `rgb(${l * 150 | 0},${l * 200 | 0},${l * 70 | 0})`;
      x.fillRect(px, Math.min(py, 125), entre(1.5, 3.5), entre(1.5, 3.5));
    }
  }
  const tex = new THREE.CanvasTexture(c); tex.anisotropy = 4;
  const L = [];
  for (let i = 0; i < 60000; i++) {
    const r = Math.sqrt(entre(330 ** 2, 1500 ** 2)), a = entre(-PI, PI), X = r * sin(a), Y = r * cos(a);
    const g = sin(X * .021 + 2 * sin(Y * .008)) + sin(Y * .017 + 1.6 * sin(X * .011) + 1) + .6 * sin(X * .063 + Y * .05);
    if (g > 1.35 || azar() < .004) L.push(X, altura(X, Y), -Y, entre(7, 13) + (azar() * 4 | 0) * 100);
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('sitio', new THREE.InstancedBufferAttribute(new Float32Array(L), 4));
  g.instanceCount = L.length / 4;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { ...uni, uTex: { value: tex } }, side: THREE.DoubleSide,
    vertexShader: `attribute vec4 sitio; varying vec2 vU; varying vec3 vP;
void main(){ float t=floor(sitio.w/100.), h=sitio.w-t*100.; vec3 v=cameraPosition-sitio.xyz; vec2 l=normalize(vec2(v.z,-v.x));
  vP=sitio.xyz+vec3(l.x*position.x*h,position.y*h-.6,l.y*position.x*h); vU=vec2((t+position.x+.5)/4.,position.y); gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`,
    fragmentShader: COMUN + `uniform sampler2D uTex; varying vec2 vU; varying vec3 vP;
void main(){ vec4 t=texture2D(uTex,vU); if(t.a<.45) discard; vec3 c=t.rgb/t.a; gl_FragColor=vec4(revelar(c*c*.42*mix(.45,1.,nube(vP.xz)),distance(cameraPosition,vP)),1.); }`,
  }));
  m.frustumCulled = false; m.renderOrder = 600; escena.add(m);
}

/* ---------- cielo ---------- */
function cielo(tex) {
  tex.colorSpace = THREE.NoColorSpace; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  tex.wrapS = THREE.RepeatWrapping;
  const m = new THREE.Mesh(new THREE.SphereGeometry(5000, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { uCielo: { value: tex } },
    vertexShader: 'varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.); gl_Position=p.xyww; }',
    // la textura cubre del horizonte (-4°) al cenit
    fragmentShader: `uniform sampler2D uCielo; varying vec3 vD;
void main(){ vec3 d=normalize(vD); float u=atan(d.x,-d.z)/6.2831853+.5, e=degrees(asin(d.y));
  vec3 c=textureGrad(uCielo,vec2(u,clamp((e+4.)/94.,.002,.998)),vec2(0.),vec2(0.)).rgb;
  c=clamp((c-.025)/.965,0.,1.); gl_FragColor=vec4(c+.45*c*(1.-c)*(c-.42),1.); }`,
  }));
  m.renderOrder = 900; m.frustumCulled = false; escena.add(m);
}

/* ---------- cámara ---------- */
const ctl = new OrbitControls(camara, lienzo);
ctl.enableDamping = true; ctl.dampingFactor = .07; ctl.enablePan = false; ctl.rotateSpeed = .45;
ctl.minDistance = 4; ctl.maxDistance = 60; ctl.maxPolarAngle = PI * .60;
const P = (x, y, sobre) => new THREE.Vector3(x, altura(x, y) + sobre, -y);
const ojo = P(0, 0, .44), sube = Math.tan(9.5 * PI / 180);
const VISTAS = {
  bajo: { p: ojo, o: new THREE.Vector3(0, ojo.y + 16 * sube, -16) },
  colina: { p: P(1.2, 9.5, .5), o: P(6.3, 20.5, .4) },
  aire: { p: P(-15, -8, 13), o: P(4, 20, 0) },
};
let vuelo = null;
function ir(nombre, ya) {
  const v = VISTAS[nombre];
  if (ya || quieto) { camara.position.copy(v.p); ctl.target.copy(v.o); vuelo = null; return; }
  vuelo = { p0: camara.position.clone(), o0: ctl.target.clone(), v, t: 0 };
}
function marcar(id) { document.querySelectorAll('nav button:not(#viento)').forEach(b => b.setAttribute('aria-pressed', b.id === id)); }
const video = $('final');
let vista = 'bajo';
document.querySelectorAll('[data-vista]').forEach(b => b.addEventListener('click', () => { vista = b.dataset.vista; marcar(b.id); ver3D(); }));
$('v-final').addEventListener('click', verVideo);

let soplar = true;
function reproducir() {
  if (video.classList.contains('ver') && soplar) video.play().catch(() => {}); else video.pause();
}
$('viento').addEventListener('click', () => { soplar = !soplar; $('viento').setAttribute('aria-pressed', soplar); reproducir(); });

ctl.addEventListener('start', () => { vuelo = null; marcar(null); });

function medida() {
  const w = innerWidth, h = innerHeight;
  render.setSize(w, h, false);
  camara.aspect = w / h;
  // Mismo encuadre que el render (28 mm en 16:9); en vertical se abre lo justo para ver la colina.
  const hf = 65.5 * PI / 180, vf = 2 * Math.atan(Math.tan(hf / 2) / camara.aspect) * 180 / PI;
  camara.fov = camara.aspect >= 1 ? Math.min(vf, 40) : Math.min(vf, 62);
  camara.updateProjectionMatrix();
  if (camara.aspect < 1) VISTAS.bajo.o.x = 16 * Math.tan(9 * PI / 180); else VISTAS.bajo.o.x = 0;
}
addEventListener('resize', medida);

/* ---------- arranque ----------
   La página abre con el video ya renderizado, que corre fluido en cualquier equipo.
   La escena 3D se construye la primera vez que alguien la pide. */
const espera = $('espera');
const pausa = () => new Promise(r => setTimeout(r, 16));
let densidad = 1, estado = 'sin construir';

function verVideo() { video.classList.add('ver'); marcar('v-final'); reproducir(); }

async function construir() {
  const tex = new THREE.TextureLoader().loadAsync('cielo.jpg');
  suelo(); arboles(); await pausa();
  const f = movil ? .55 : 1, h = movil ? 18 : 26, a = movil ? 1.35 : 1;       // en celular: menos hojas, algo más anchas
  sembrar([0, 1, 2, 3, 4].map(k => mata(h, .13, [.16, .44], [.0045 * a, .0095 * a], movil ? 4 : 5, 1.15, k ? 0 : 1)), 0, 10, 56 * f, [.75, 1.25], 12, 2); await pausa();
  sembrar([0, 1, 2, 3].map(k => mata(h, .2, [.18, .44], [.009 * a, .016 * a], 3, 1.05, k ? 0 : 1)), 9.5, 32, 26 * f, [.75, 1.25], 20, 3); await pausa();
  sembrar([0, 1, 2].map(() => mata(movil ? 16 : 34, .6, [.20, .48], [.028 * a, .05 * a], 2, .95)), 31, 115, (movil ? 1.5 : 1.7), [.8, 1.3], 20, 3);
  cielo(await tex);
  medida(); ir(vista, true);
}

async function ver3D() {
  if (estado === 'lista') { video.classList.remove('ver'); reproducir(); ir(vista); return; }
  if (estado !== 'sin construir') return;
  estado = 'construyendo';
  espera.classList.remove('listo');
  await pausa(); await pausa();
  try {
    await construir();
    estado = 'lista';
    video.classList.remove('ver'); reproducir();
    requestAnimationFrame(cuadro);
  } catch (e) {
    console.error(e);
    estado = 'fallo'; verVideo();
    espera.textContent = 'Este navegador no pudo abrir el 3D. Puedes ver el video.';
    await new Promise(r => setTimeout(r, 2200));
  }
  espera.classList.add('listo');
}

// Si el video no estuviera disponible, se entra directo a la escena 3D.
const sinVideo = () => { marcar('v-bajo'); ver3D(); };
if (video.error || video.networkState === 3) sinVideo(); else video.addEventListener('error', sinVideo, { once: true });

let antes = 0, suma = 0, cuantos = 0, calma = 20;
function cuadro(ms) {
  requestAnimationFrame(cuadro);
  const dt = Math.min(.05, (ms - antes) / 1000 || 0), real = ms - antes; antes = ms;
  if (video.classList.contains('ver')) { calma = 10; return; }
  uni.uViento.value += ((soplar ? 1 : 0) - uni.uViento.value) * Math.min(1, dt * 2.2);      // arranca y amaina poco a poco
  uni.uT.value += dt;
  if (vuelo) {
    vuelo.t = Math.min(1, vuelo.t + dt / 1.6);
    const k = suave(0, 1, vuelo.t);
    camara.position.lerpVectors(vuelo.p0, vuelo.v.p, k); ctl.target.lerpVectors(vuelo.o0, vuelo.v.o, k);
    if (vuelo.t === 1) vuelo = null;
  }
  ctl.update();
  const piso = altura(camara.position.x, -camara.position.z) + .4;       // nunca bajo tierra
  if (camara.position.y < piso) { camara.position.y = piso; camara.lookAt(ctl.target); }
  render.setRenderTarget(lienzoRaf); render.render(escRaf, camRaf); render.setRenderTarget(null);
  render.render(escena, camara);
  // Si el equipo va lento, baja resolución y densidad; cuanto más lento, más de golpe.
  if (calma > 0) { calma--; return; }
  suma += Math.min(real, 1000);
  if (++cuantos < 12) return;
  const media = suma / cuantos; suma = cuantos = 0;
  if (media > 24 && (densidad > .42 || escalaPx > .75)) {
    const k = Math.max(.55, Math.min(.9, 20 / media));
    densidad = Math.max(.4, densidad * k); uni.uAncho.value = 1 / Math.sqrt(densidad);
    escalaPx = Math.max(.7, escalaPx * Math.sqrt(k)); render.setPixelRatio(escalaPx); medida();
    for (const m of parcelas) m.geometry.instanceCount = Math.round(m.userData.n * densidad);
    calma = 6;
  }
}
