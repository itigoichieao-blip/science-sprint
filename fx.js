/* Science Sprint effects. Classic script, exposes window.SprintFX. No network except ./vendor/pixi.min.js and ./assets/chest-*.webp.
 *
 * How it works
 *  - One full-viewport PixiJS canvas (#fx). It is display:none and no rAF runs unless an effect is live.
 *  - "clips" are timelines that own a promise; "parts" are pooled sprites/meshes with simple physics.
 *  - Without WebGL, before load(), or in calm mode the same calls use small DOM + Web Animations effects.
 *  - A resting chest is a plain <img>, so it scrolls natively and costs no GPU; the canvas takes over only while it moves.
 */
(() => {
'use strict';
const C = { cyan: 0x39c6c5, teal: 0x0b5f73, ice: 0xeafcff, bolt: 0x2ba9e6, white: 0xffffff, blue: 0x1583d8 };
const CSS_URL = './vendor/pixi.min.js', IW = 480, IH = 420;
// Per chest image, as fractions of the image: tier colour, emblem centre, emblem radius (of height),
// lower edge of the lid band, and a clean body column used to repaint what the emblem hid.
const TIERS = [
  { c: 0xc98755, hi: 0xffd9b0, ex: .522, ey: .520, er: .166, band: .574, col: .345 },
  { c: 0x648eb7, hi: 0xd8ecff, ex: .503, ey: .566, er: .170, band: .647, col: .331 },
  { c: 0xd8a92f, hi: 0xfff0a8, ex: .496, ey: .558, er: .172, band: .642, col: .325 },
  { c: 0x30bbc7, hi: 0xd2fbff, ex: .500, ey: .578, er: .172, band: .650, col: .335 }
];
const TAU = Math.PI * 2, rnd = (a, b) => a + Math.random() * (b - a), lerp = (a, b, k) => a + (b - a) * k;
const sat = v => v < 0 ? 0 : v > 1 ? 1 : v, seg = (t, a, b) => sat((t - a) / (b - a));
const outCubic = k => 1 - (1 - k) ** 3, inCubic = k => k * k * k, smooth = k => k * k * (3 - 2 * k);
const outBack = k => 1 + 2.4 * (k - 1) ** 3 + 1.4 * (k - 1) ** 2;
const pick = a => a[Math.random() * a.length | 0];
const hex = c => '#' + c.toString(16).padStart(6, '0');
const rgb = c => new Float32Array([(c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255]);
const mq = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
const quiet = calm => !!calm || mq.matches || document.documentElement.classList.contains('calm');
const safe = (fn, ...a) => { try { fn && fn(...a); } catch (e) { console.error(e); } };

/* ---------- engine ---------- */
let app = null, live = false, loadP = null, canvas = null, tex = null, layers = null;
let raf = 0, inFrame = false, last = 0, vw = 0, vh = 0, glKind = '';
const clips = new Set(), parts = [], spritePool = [], ringPool = [], chests = new Set();
let st = { frames: 0, sum: 0, worst: 0, cpu: 0 };
const useGL = calm => live && !quiet(calm);

/* A clip: with step() it runs on the frame loop, without it is just a timer. Its promise always resolves. */
function play(ms, step, done, owner) {
  return new Promise(res => {
    const c = { t: 0, dur: ms / 1000, step, owner, over: false };
    c.end = () => {
      if (c.over) return;
      c.over = true; clearTimeout(c.timer); clips.delete(c); safe(done); res();
    };
    c.timer = setTimeout(c.end, step ? ms * 3 + 1200 : ms); // for a step clip this is only a watchdog
    clips.add(c);
    if (document.hidden) c.end(); else if (step) wake();
  });
}
function wake() {
  if (raf || inFrame || !live) return;
  st = { frames: 0, sum: 0, worst: 0, cpu: 0 };
  canvas.style.display = 'block'; last = 0;
  raf = requestAnimationFrame(frame);
}
function fit() {
  const w = innerWidth, h = innerHeight, r = Math.min(devicePixelRatio || 1, 2);
  if (w !== vw || h !== vh || r !== app.renderer.resolution) { vw = w; vh = h; app.renderer.resize(w, h, r); }
}
function frame(now) {
  raf = 0;
  if (!live) return;
  const gap = last ? now - last : 0, dt = Math.min(gap / 1000, .05), t0 = performance.now();
  last = now; inFrame = true;
  if (gap) { st.sum += gap; st.worst = Math.max(st.worst, gap); st.frames++; }
  try {
    fit();
    for (const c of [...clips]) if (c.step) { c.t += dt; c.step(c.t, dt); if (c.t >= c.dur) c.end(); }
    for (let i = parts.length - 1; i >= 0; i--) if (!advance(parts[i], dt)) { free(parts[i]); parts[i] = parts[parts.length - 1]; parts.pop(); }
    app.render();
  } catch (e) { console.error(e); inFrame = live = false; clearAll(); return; }
  inFrame = false;
  st.cpu += performance.now() - t0;
  if (parts.length || [...clips].some(c => c.step)) raf = requestAnimationFrame(frame);
  else canvas.style.display = 'none';
}
function clearAll() {
  for (const c of [...clips]) c.end();
  parts.forEach(free); parts.length = 0;
  if (raf) cancelAnimationFrame(raf);
  raf = 0;
  if (canvas) canvas.style.display = 'none';
  domLayer && domLayer.remove(); domLayer = null;
}
document.addEventListener('visibilitychange', () => { if (document.hidden) clearAll(); });

/* ---------- particles ----------
 * size = width in css px, s0→s1 scale over life, g gravity, drag per second, flip = confetti flutter,
 * align = point along velocity, to = home in on a point (charge-up), thin = lose thickness over life. */
function spawn(o) {
  if (parts.length > 460) return null;
  const n = spritePool.pop() || new PIXI.Sprite(), T = tex[o.tex];
  n.texture = T; n.anchor.set(o.ax ?? .5, .5); n.tint = o.tint ?? C.white; n.alpha = 0; n.visible = false;
  const p = { n, x: 0, y: 0, vx: 0, vy: 0, g: 0, drag: 0, rot: 0, spin: 0, life: .5, delay: 0, size: 20, s0: 1, s1: 1, a: 1, fade: .6, in: .06, ...o };
  p.age = -p.delay; p.ox = p.x; p.oy = p.y; p.k0 = p.size / T.width; p.ky = p.h ? p.h / T.height : p.k0;
  (o.into || layers[o.layer] || layers.main).addChild(n);
  parts.push(p); wake();
  return p;
}
function advance(p, dt) {
  p.age += dt;
  if (p.age < 0) return true;
  const k = p.age / p.life;
  if (k >= 1) return false;
  const n = p.n;
  n.visible = true;
  if (p.ring) { p.u.uT = k; p.u.uAlpha = p.a; n.position.set(p.x, p.y); return true; }
  if (p.to) {
    const e = inCubic(k), w = p.swirl * (1 - e), dx = (p.ox - p.to.x) * (1 - e), dy = (p.oy - p.to.y) * (1 - e);
    const x = p.to.x + dx * Math.cos(w) - dy * Math.sin(w), y = p.to.y + dx * Math.sin(w) + dy * Math.cos(w);
    p.rot = Math.atan2(y - p.y, x - p.x); p.x = x; p.y = y;
  } else {
    const d = Math.exp(-p.drag * dt);
    p.vx *= d; p.vy = p.vy * d + p.g * dt;
    p.x += p.vx * dt; p.y += p.vy * dt;
    p.rot = p.align ? Math.atan2(p.vy, p.vx) : p.rot + p.spin * dt;
  }
  const s = lerp(p.s0, p.s1, outCubic(k));
  n.position.set(p.x, p.y); n.rotation = p.rot;
  n.scale.set(p.k0 * (p.h ? 1 : s) * (p.flip ? Math.cos(p.age * p.flip + p.spin) : 1), p.ky * (p.thin ? 1 - k * p.thin : p.h ? 1 : s));
  n.alpha = p.a * sat(k / p.in) * (1 - smooth(seg(k, p.fade, 1)));
  return true;
}
function free(p) {
  p.n.removeFromParent(); p.n.visible = false;
  (p.ring ? ringPool : spritePool).push(p.n);
}

/* ---------- GLSL ---------- */
const VERT = `in vec2 aPosition; in vec2 aUV; out vec2 vUV;
uniform mat3 uProjectionMatrix, uWorldTransformMatrix, uTransformMatrix;
void main(){ vUV=aUV; gl_Position=vec4((uProjectionMatrix*uWorldTransformMatrix*uTransformMatrix*vec3(aPosition,1.)).xy,0.,1.); }`;
const NOISE = `float h21(vec2 p){ p=fract(p*vec2(123.34,345.45)); p+=dot(p,p+34.345); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }`;
// Shockwave: a white-hot line outlined in ink colour (so it reads on white pages) with a soft wake and a collapsing core. uKind 1 = soft sun rays.
const RING_FRAG = `in vec2 vUV; out vec4 finalColor;
uniform float uT,uAlpha,uSeed,uKind,uCore; uniform vec3 uInk,uIce;
${NOISE}
void main(){
  vec2 p=(vUV-.5)*2.; float r=length(p),an=atan(p.y,p.x); vec3 col; float a;
  if(uKind>.5){
    float w=.5+.5*sin(an*9.+uSeed+uT*.7), v=.5+.5*sin(an*5.-uSeed*2.-uT*.5);
    float grow=1.-pow(1.-min(uT*2.2,1.),3.);
    a=smoothstep(.35,.95,w*.65+v*.45)*smoothstep(.02,.2,r)*(1.-smoothstep(.15,.98*grow+.01,r));
    a*=.6*(1.-smoothstep(.45,1.,uT)); col=mix(uInk,uIce,.35*w);
  } else {
    float e=1.-pow(1.-uT,3.2), R=.07+.86*e, life=1.-smoothstep(.45,1.,uT);
    float n=vn(vec2(cos(an),sin(an))*3.5+uSeed)*.7+vn(vec2(cos(an),sin(an))*9.+uSeed)*.3;
    float w=mix(.20,.035,e)*(.45+n*1.1), d=r-R;
    float wake=smoothstep(-w*2.6,0.,d)*(1.-smoothstep(0.,.018,d));
    float body=smoothstep(-w,-w*.35,d)*(1.-smoothstep(.0,.02,d));
    float hot=1.-smoothstep(w*.10,w*.32,abs(d+w*.38));
    a=(wake*wake*.38+body*.8)*life; col=mix(uInk,uIce,hot*.95);
    float c=1.-smoothstep(0.,.42,uT), core=exp(-r*r*mix(26.,70.,uT))*c*uCore;
    col=mix(col,mix(uInk,uIce,smoothstep(.25,.75,core)),core/(core+a+1e-4)); a=max(a,core*.95);
  }
  a*=uAlpha; finalColor=vec4(col*a,a);
}`;
// Chest. uMode 0 = whole image with rank dissolve A→B, 1 = lid only, 2 = body only (emblem hole repainted), 3 = glowing opening.
const CHEST_FRAG = `in vec2 vUV; out vec4 finalColor;
uniform sampler2D uTexA,uTexB; uniform float uP,uMode,uBand,uER,uCol,uHot,uOpen; uniform vec2 uEmb; uniform vec3 uTint,uIce;
${NOISE}
const vec2 ASP=vec2(${(IW / IH).toFixed(4)},1.);
float hexr(vec2 p){ p=abs(p); return max(p.y+p.x*.5774,p.x*1.1547); } // circumradius of the pointy-top hexagon through p
void main(){
  vec2 uv=vUV, q=(uv-uEmb)*ASP;
  if(uMode>2.5){
    vec2 p=uv*2.-1.; float slope=mix(.90,1.,uv.y);
    float m=smoothstep(1.,.965,abs(p.x)/slope)*smoothstep(0.,.05,uv.y);
    float g=exp(-p.x*p.x*1.6)*mix(.45,1.,uv.y);
    vec3 c=mix(uTint*.28,uTint,smoothstep(.05,.45,g*uHot)); c=mix(c,uIce,smoothstep(.45,.95,g*uHot));
    float a=m*uOpen; finalColor=vec4(c*a,a); return;
  }
  bool inHex=hexr(q)<uER;
  if(uMode>1.5){
    if(uv.y<uBand) discard;
    if(hexr(q)<uER*1.36) uv.x=uCol;
    vec4 b=texture(uTexA,uv); b.rgb+=uTint*b.a*uHot*.55*exp(-(uv.y-uBand)*16.); finalColor=min(b,vec4(b.a)); return;
  }
  if(uMode>.5 && uv.y>uBand && !inHex) discard;
  vec4 a=texture(uTexA,uv); vec4 col=a;
  if(uP>0.){
    vec4 b=texture(uTexB,uv);
    // Hexagonal cells switch over in a wave that starts at the emblem.
    vec2 g=q*15.; vec2 s=vec2(1.,1.7320508), ha=mod(g,s)-s*.5, hb=mod(g-s*.5,s)-s*.5, gv=dot(ha,ha)<dot(hb,hb)?ha:hb, id=g-gv;
    float cell=max(dot(abs(gv),normalize(s)),abs(gv.x))*2.;
    float th=length(id/15.)*1.05+h21(floor(id*4.+.5))*.16+cell*.05+vn(uv*26.)*.05, d=uP*1.12-th;
    float on=smoothstep(0.,.015,d), edge=exp(-max(d,0.)*11.)*on, lead=exp(min(d,0.)*20.)*(1.-on);
    col=mix(a,b,on);
    float line=smoothstep(.80,.97,cell);
    vec3 e=mix(uTint,uIce,smoothstep(.35,.95,edge));
    col.rgb=mix(col.rgb,e*col.a,clamp(edge*.95+lead*(.25+.5*line)+line*exp(-max(d,0.)*5.)*on*.45,0.,1.)*(1.-smoothstep(.92,1.,uP)));
  }
  float glow=exp(-dot(q,q)*70.)*uHot; col.rgb+=mix(uTint,uIce,.6)*glow*.75*col.a;
  finalColor=min(col,vec4(col.a));
}`;
let ringProg, chestProg, quad;
function makeMesh(prog, uniforms, res) {
  const u = {};
  for (const k in uniforms) u[k] = { value: uniforms[k], type: typeof uniforms[k] === 'number' ? 'f32' : `vec${uniforms[k].length}<f32>` };
  const shader = new PIXI.Shader({ glProgram: prog, resources: { fx: u, ...res } });
  const m = new PIXI.Mesh({ geometry: quad, shader });
  m.u = shader.resources.fx.uniforms;
  return m;
}
function ring(o) {
  const n = ringPool.pop() || makeMesh(ringProg, { uT: 0, uAlpha: 1, uSeed: 0, uKind: 0, uCore: 1, uInk: rgb(C.cyan), uIce: rgb(C.ice) });
  const p = { ring: true, n, u: n.u, a: 1, delay: 0, life: .5, ...o };
  p.age = -p.delay; n.visible = false; n.scale.set(o.R * 2 / .93);
  n.u.uSeed = rnd(0, 50); n.u.uKind = o.rays ? 1 : 0; n.u.uCore = o.core ?? 1; n.u.uInk = rgb(o.ink ?? C.cyan); n.u.uIce = rgb(o.ice ?? C.ice);
  layers[o.layer || 'ring'].addChild(n); parts.push(p); wake();
}

/* ---------- textures drawn in code, one atlas = one draw call ---------- */
function poly(g, pts, fill) { g.beginPath(); pts.forEach(p => g.lineTo(p[0], p[1])); g.closePath(); g.fillStyle = fill; g.fill(); }
function radial(g, x, y, r, stops) { const s = g.createRadialGradient(x, y, 0, x, y, r); stops.forEach(a => s.addColorStop(a[0], a[1])); g.fillStyle = s; g.fillRect(x - r, y - r, r * 2, r * 2); }
function drawGem(g, x, y, s) { // cut crystal, same silhouette and blues as the app's gem icon
  const P = (a, b) => [x + a * s * .88 + s * .06, y + b * s];
  const o = [P(.5, .02), P(.95, .26), P(.95, .68), P(.5, .98), P(.05, .68), P(.05, .26)], i = [P(.5, .24), P(.74, .37), P(.74, .59), P(.5, .73), P(.26, .59), P(.26, .37)];
  const f = ['#7fe9fb', '#1b9ddd', '#0a69b8', '#0c7cca', '#41c4ee', '#c4fbff'];
  poly(g, o, '#0b5f9e');
  for (let k = 0; k < 6; k++) { const n = (k + 1) % 6; poly(g, [o[k], o[n], i[n], i[k]], f[k]); }
  const t = g.createLinearGradient(x, y + s * .24, x, y + s * .73); t.addColorStop(0, '#a5f3ff'); t.addColorStop(1, '#1f9fe4');
  poly(g, i, t); poly(g, [i[0], i[1], i[5]], '#ffffff99'); poly(g, [i[5], P(.37, .31), P(.37, .66), i[4]], '#ffffff55');
  g.beginPath(); o.forEach(p => g.lineTo(p[0], p[1])); g.closePath(); g.lineJoin = 'round'; g.lineWidth = s * .035; g.strokeStyle = '#0a5a97'; g.stroke();
}
function drawAtlas(g) {
  const W = a => `rgba(255,255,255,${a})`;
  radial(g, 64, 64, 64, [[0, W(1)], [.2, W(.72)], [.5, W(.24)], [.8, W(.05)], [1, W(0)]]);
  const streak = (x, y, w, h) => { // comet: pointed tail on the left, round head on the right
    const l = g.createLinearGradient(x, 0, x + w, 0); l.addColorStop(0, W(0)); l.addColorStop(.75, W(.95)); l.addColorStop(1, W(1));
    g.beginPath(); g.moveTo(x, y + h / 2); g.quadraticCurveTo(x + w * .7, y + 2, x + w - h / 2, y + 2); g.arc(x + w - h / 2, y + h / 2, h / 2 - 2, -Math.PI / 2, Math.PI / 2); g.quadraticCurveTo(x + w * .7, y + h - 2, x, y + h / 2); g.fillStyle = l; g.fill();
  };
  streak(136, 4, 112, 20);
  for (let k = 0; k < 8; k++) { g.beginPath(); g.lineCap = 'round'; g.lineWidth = 14 - k * 1.5; g.strokeStyle = W(.13 + k * .11); g.moveTo(148, 44); g.lineTo(236, 44); g.stroke(); } // soft line
  poly(g, [[156, 66], [176, 92], [160, 126], [140, 100]], W(1)); // faceted shard; greys are tinted per use
  poly(g, [[156, 66], [176, 92], [157, 98]], '#c9d3d8'); poly(g, [[176, 92], [160, 126], [157, 98]], '#8fa3ad'); poly(g, [[140, 100], [160, 126], [157, 98]], '#dfe7ea');
  poly(g, [[190, 72], [222, 68], [226, 118], [194, 122]], W(1)); poly(g, [[190, 72], [222, 68], [194, 122]], '#d5dde1'); // confetti
  g.save(); g.translate(320, 64); for (const [r, w] of [[60, 9], [34, 6]]) { if (r < 60) g.rotate(Math.PI / 4); poly(g, [...Array(8)].map((_, k) => { const a = k * Math.PI / 4, q = k % 2 ? w : r; return [Math.cos(a) * q, Math.sin(a) * q]; }), W(1)); } g.restore(); // sparkle
  drawGem(g, 390, 6, 116);
  const im = g.createLinearGradient(0, 132, 0, 252); im.addColorStop(0, W(0)); im.addColorStop(.55, W(.5)); im.addColorStop(1, W(.95)); // beam: narrow foot, wide top
  for (let k = 0; k < 9; k++) { g.globalAlpha = .17; const e = k * 4.6; poly(g, [[4 + e, 132], [124 - e, 132], [94 - e * .55, 252], [34 + e * .55, 252]], im); } g.globalAlpha = 1;
}
const FRAMES = { glow: [0, 0, 128, 128], streak: [134, 2, 116, 24], line: [138, 34, 108, 20], shard: [138, 64, 40, 64], paper: [188, 66, 40, 58], star: [258, 2, 124, 124], gem: [388, 4, 120, 120], beam: [2, 132, 124, 120] };
let gemURL;
function gemCSS() {
  if (gemURL === undefined) {
    gemURL = '';
    try { const c = document.createElement('canvas'); c.width = c.height = 96; drawGem(c.getContext('2d'), 0, 0, 96); gemURL = c.toDataURL(); } catch (e) { /* plain CSS gem below */ }
  }
  return gemURL ? `background:url(${gemURL}) center/contain no-repeat` : 'background:linear-gradient(135deg,#b3fcff,#138fc9 55%,#0785d8);clip-path:polygon(50% 0,94% 25%,96% 65%,50% 100%,4% 65%,6% 25%)';
}

/* ---------- load ---------- */
function script() {
  return new Promise((res, rej) => {
    if (window.PIXI) return res();
    const s = document.createElement('script'), bad = m => { s.remove(); rej(new Error(m)); };
    s.src = CSS_URL; s.async = true; s.onload = () => window.PIXI ? res() : bad('pixi missing'); s.onerror = () => bad('pixi blocked');
    setTimeout(() => window.PIXI || bad('pixi timeout'), 20000);
    document.head.appendChild(s);
  });
}
function load() {
  return loadP || (loadP = (async () => {
    try {
      const probe = document.createElement('canvas'), gl = probe.getContext('webgl2') || probe.getContext('webgl');
      if (!gl) return false; // permanent on this device: do not download pixi at all
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    } catch (e) { return false; }
    try { await script(); } catch (e) { loadP = null; return false; } // a later load() may retry, e.g. back online
    try { await boot(); return live; } catch (e) { console.warn('SprintFX: fallback', e); live = false; canvas && canvas.remove(); canvas = null; return false; }
  })());
}
async function boot() {
  // Pixi's input, accessibility and DOM systems would add document listeners and an endless ticker. Nothing here is interactive.
  PIXI.extensions.remove(PIXI.EventSystem, PIXI.AccessibilitySystem, PIXI.DOMPipe);
  canvas = document.createElement('canvas');
  canvas.id = 'fx'; canvas.setAttribute('aria-hidden', 'true');
  canvas.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:60;display:none';
  const a = new PIXI.Application();
  vw = innerWidth; vh = innerHeight;
  await a.init({ canvas, preference: 'webgl', backgroundAlpha: 0, width: vw, height: vh, resolution: Math.min(devicePixelRatio || 1, 2), autoStart: false, sharedTicker: false, antialias: false, gcActive: false, powerPreference: 'default', hello: false });
  PIXI.Ticker.system.autoStart = false; PIXI.Ticker.system.stop();
  if (!a.renderer.gl) { a.destroy(); throw new Error('no webgl renderer'); }
  app = a; glKind = a.renderer.gl instanceof (window.WebGL2RenderingContext || Object) ? 'webgl2' : 'webgl';
  const at = document.createElement('canvas'); at.width = 512; at.height = 256; drawAtlas(at.getContext('2d'));
  const source = new PIXI.CanvasSource({ resource: at, autoGenerateMipmaps: true, scaleMode: 'linear' });
  tex = {};
  for (const k in FRAMES) tex[k] = new PIXI.Texture({ source, frame: new PIXI.Rectangle(...FRAMES[k]) });
  const prog = (fragment, name) => PIXI.GlProgram.from({ vertex: VERT, fragment, name, preferredFragmentPrecision: 'highp' });
  ringProg = prog(RING_FRAG, 'sprint-ring'); chestProg = prog(CHEST_FRAG, 'sprint-chest');
  quad = new PIXI.MeshGeometry({ positions: new Float32Array([-.5, -.5, .5, -.5, .5, .5, -.5, .5]), uvs: new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), indices: new Uint32Array([0, 1, 2, 0, 2, 3]) });
  layers = {};
  for (const k of ['under', 'chest', 'ring', 'main', 'add']) { layers[k] = app.stage.addChild(new PIXI.Container()); }
  layers.add.blendMode = 'add';
  canvas.addEventListener('webglcontextlost', () => { live = false; clearAll(); });
  canvas.addEventListener('webglcontextrestored', () => { live = true; });
  document.body.appendChild(canvas);
  // Warm-up: compile shaders and upload textures now, not on the first correct answer.
  const warm = makeMesh(chestProg, chestUniforms(TIERS[0]), { uTexA: source, uTexB: source }), dot = new PIXI.Sprite(tex.glow);
  warm.scale.set(1); app.stage.addChild(warm, dot); live = true; spawn({ tex: 'star', layer: 'add' }); ring({ R: 1 });
  parts.forEach(p => { p.n.visible = true; }); app.render(); app.renderer.gl.readPixels(0, 0, 1, 1, 6408, 5121, new Uint8Array(4)); // read back = wait for the compile
  warm.destroy(); dot.destroy();
  clearAll();
}

/* ---------- lightning ---------- */
/* Jagged tapering bolt from soft line sprites: coloured body underneath, white core on top. It strikes tip-first, holds, then thins out. */
function bolt(x0, y0, x1, y1, w, o = {}) {
  let pts = [[x0, y0], [x1, y1]];
  const len = Math.hypot(x1 - x0, y1 - y0);
  for (let l = 0, amp = len * .17; l < (len > 90 ? 3 : 2); l++, amp *= .52) {
    const q = [pts[0]];
    for (let i = 1; i < pts.length; i++) {
      const [ax, ay] = pts[i - 1], [bx, by] = pts[i], d = Math.hypot(bx - ax, by - ay) || 1, k = rnd(.4, .6), s = rnd(.45, 1) * (Math.random() < .5 ? -1 : 1) * amp;
      q.push([lerp(ax, bx, k) - (by - ay) / d * s, lerp(ay, by, k) + (bx - ax) / d * s], pts[i]);
    }
    pts = q;
  }
  const n = pts.length - 1, at = o.delay || 0;
  for (let i = 0; i < n; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], d = Math.hypot(bx - ax, by - ay), th = w * lerp(1, .3, i / n), rot = Math.atan2(by - ay, bx - ax);
    const s = { tex: 'line', x: (ax + bx) / 2, y: (ay + by) / 2, rot, delay: at + i / n * .045, life: .27, fade: .45, in: .04, thin: .75, owner: o.owner };
    spawn({ ...s, size: d + th * 1.6, h: th * 4, tint: o.ink ?? C.bolt });
    spawn({ ...s, layer: 'add', size: d + th * .7, h: th * 1.25, tint: C.white });
  }
  if (o.forks) for (let f = 0; f < o.forks; f++) {
    const i = Math.max(1, Math.round(n * (.3 + .28 * f))), a = Math.atan2(y1 - y0, x1 - x0) + (f % 2 ? -1 : 1) * rnd(.5, .85), l = len * rnd(.3, .42);
    bolt(pts[i][0], pts[i][1], pts[i][0] + Math.cos(a) * l, pts[i][1] + Math.sin(a) * l, w * .6, { ...o, forks: 0, delay: at + .025 });
  }
}
/* Sparks and crystal shards flying out of a point. */
function spray(x, y, o) {
  const { shards = 0, sparks = 0, R = 120, tints = [C.cyan, C.bolt, C.teal], delay = 0, owner, g = 520, up = .25 } = o;
  for (let i = 0; i < shards; i++) {
    const a = (i + rnd(.1, .9)) / shards * TAU, v = R * rnd(2.6, 5.2);
    spawn({ tex: 'shard', x: x + Math.cos(a) * 8, y: y + Math.sin(a) * 8, vx: Math.cos(a) * v, vy: Math.sin(a) * v - R * up * 2, g, drag: 3.4, rot: a, spin: rnd(-11, 11), size: rnd(10, 19), s0: 1, s1: .6, life: rnd(.48, .74), delay, tint: pick(tints), owner });
  }
  for (let i = 0; i < sparks; i++) {
    const a = rnd(0, TAU), v = R * rnd(4, 9);
    spawn({ tex: 'streak', ax: .8, x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: g * .4, drag: 6, align: true, size: rnd(18, 38), s0: 1, s1: .25, life: rnd(.24, .46), delay, tint: pick(tints), fade: .4, owner });
  }
}

/* ---------- burst ---------- */
let burstOrder = [];
function burst({ x, y, combo = 1, calm } = {}) {
  if (document.hidden) return Promise.resolve();
  if (!useGL(calm)) return domBurst(x, y, combo, calm);
  burstOrder = burstOrder.filter(b => parts.some(p => p.owner === b));
  while (burstOrder.length > 2) { const b = burstOrder.shift(); for (const p of parts) if (p.owner === b) p.life = Math.min(p.life, Math.max(p.age, 0) + .06); }
  const lv = combo >= 4 ? 2 : combo >= 2 ? 1 : 0, R = [120, 145, 170][lv], hit = .055, owner = { burst: true };
  burstOrder.push(owner);
  // Anticipation: energy snaps inward for three frames.
  for (let i = 0; i < 6 + lv * 3; i++) { const a = rnd(0, TAU), d = rnd(40, 70); spawn({ tex: 'streak', x: x + Math.cos(a) * d, y: y + Math.sin(a) * d, to: { x, y }, swirl: .5, size: 26, life: hit + .03, tint: C.cyan, fade: .9, owner }); }
  // Impact.
  spawn({ tex: 'glow', layer: 'under', x, y, size: R * 1.5, s0: .6, s1: 1, life: .5, delay: hit * .6, tint: C.cyan, a: .5, fade: .2, owner });
  ring({ x, y, R: R * .86, life: .5 + lv * .05, delay: hit, ink: lv ? 0x1fb0cf : C.cyan, owner });
  if (lv === 2) ring({ x, y, R: R * .55, life: .42, delay: hit + .09, ink: C.teal, core: 0, a: .7, owner });
  spawn({ tex: 'star', x, y, size: 74 + lv * 34, s0: .5, s1: 1.1, rot: rnd(-.2, .2), spin: .8, life: .3, delay: hit, tint: 0x5fdcf0, fade: .3, owner });
  spawn({ tex: 'star', layer: 'add', x, y, size: 58 + lv * 28, s0: .5, s1: 1, rot: .1, spin: .8, life: .24, delay: hit, fade: .3, owner });
  const bolts = [0, 2, 4][lv], a0 = rnd(0, TAU);
  for (let i = 0; i < bolts; i++) {
    const a = a0 + (i + rnd(-.18, .18)) / bolts * TAU, l = R * rnd(.72, .95);
    bolt(x + Math.cos(a) * 14, y + Math.sin(a) * 14, x + Math.cos(a) * l, y + Math.sin(a) * l, 4 + lv, { delay: hit + i * .012, forks: 1 + (lv > 1), owner });
  }
  spray(x, y, { shards: [9, 14, 24][lv], sparks: [8, 14, 22][lv], R, delay: hit, owner });
  // Follow-through: a few twinkles hang in the air and drift down.
  for (let i = 0; i < 3 + lv * 3; i++) { const a = rnd(0, TAU), d = R * rnd(.3, .75); spawn({ tex: 'star', x: x + Math.cos(a) * d, y: y + Math.sin(a) * d, vy: -12, g: 60, size: rnd(12, 24), s0: 1.1, s1: .3, spin: 2, life: rnd(.3, .4), delay: hit + rnd(.16, .3), tint: pick([C.cyan, C.bolt]), in: .3, owner }); }
  return play(780, () => {});
}

/* ---------- gems to counter ---------- */
function gems({ x, y, tx, ty, n = 1, calm, onHit } = {}) {
  const count = Math.min(Math.max(0, Math.round(n)), 24), value = k => Math.round((k + 1) * n / count);
  let hits = 0;
  const hit = () => { if (hits < count) { const k = hits++; safe(onHit, k, count, value(k)); } };
  const rest = () => { while (hits < count) hit(); };
  if (!count) return Promise.resolve();
  if (document.hidden) { rest(); return Promise.resolve(); }
  if (!useGL(calm)) return domGems(x, y, tx, ty, count, calm, hit).then(rest);
  const floor = Math.min(y + 84, innerHeight - 24), GATHER = .52, GO = .74, stag = Math.min(.02, .34 / count), FLY = .4;
  const gx = lerp(x, tx, .06), gy = y - 26, list = [];
  spray(x, y, { sparks: 8, R: 80, tints: [C.cyan, C.bolt] });
  for (let i = 0; i < count; i++) {
    const a = -Math.PI / 2 + (count > 1 ? (i / (count - 1) - .5) : 0) * 2.3 + rnd(-.12, .12), v = rnd(230, 430);
    const s = spawn({ tex: 'gem', x, y, size: rnd(22, 29), life: 9, fade: .99, in: .004, spin: 0 });
    if (!s) continue;
    list.push({ s, x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, rot: rnd(-.5, .5), w: rnd(-6, 6), ga: i * 2.4, gr: 5 + 5.2 * Math.sqrt(i), go: GO + i * stag, bend: rnd(-1, 1) });
  }
  const dist = Math.hypot(tx - gx, ty - gy), nx = -(ty - gy) / (dist || 1), ny = (tx - gx) / (dist || 1), side = tx >= x ? 1 : -1;
  return play((GO + count * stag + FLY + .06) * 1000, (t, dt) => {
    for (const m of list) {
      if (m.gone) continue;
      const s = m.s;
      if (t < GATHER) {
        m.vy += 1500 * dt; m.x += m.vx * dt; m.y += m.vy * dt; m.rot += m.w * dt;
        if (m.y > floor && m.vy > 0) { m.y = floor; m.vy *= -.46; m.vx *= .7; m.w *= .5; }
        if (m.x < 14 || m.x > innerWidth - 14) { m.x = Math.max(14, Math.min(innerWidth - 14, m.x)); m.vx *= -.5; }
        m.px = m.x; m.py = m.y;
      } else if (t < m.go) {
        const k = smooth(seg(t, GATHER, GO)), a = m.ga + (t - GATHER) * 1.6;
        m.x = lerp(m.px, gx + Math.cos(a) * m.gr, k); m.y = lerp(m.py, gy + Math.sin(a) * m.gr * .8, k); m.rot *= 1 - 6 * dt;
        m.sx = m.x; m.sy = m.y;
      } else {
        const k = seg(t, m.go, m.go + FLY), e = k * k * (1.9 - .9 * k), q = 1 - e, b = dist * .24 * side + m.bend * 22;
        const cx = (gx + tx) / 2 + nx * b, cy = (gy + ty) / 2 + ny * b, ox = m.x, oy = m.y;
        m.x = q * q * m.sx + 2 * q * e * cx + e * e * tx; m.y = q * q * m.sy + 2 * q * e * cy + e * e * ty;
        const v = Math.hypot(m.x - ox, m.y - oy);
        if (v > 5) spawn({ tex: 'streak', ax: 1, x: m.x, y: m.y, rot: Math.atan2(m.y - oy, m.x - ox), size: Math.min(80, v * 2.2), h: 12, life: .13, thin: .8, fade: .1, a: .55, tint: C.cyan, layer: 'under' });
        s.s1 = s.s0 = lerp(1, .7, inCubic(k));
        if (k >= 1) {
          m.gone = true; s.life = 0; hit();
          spawn({ tex: 'star', x: tx, y: ty, size: 34, s0: .5, s1: 1.1, rot: rnd(0, 1), life: .2, tint: C.bolt, fade: .3 });
          if (hits % 6 === 1 || hits === count) { ring({ x: tx, y: ty, R: hits === count ? 46 : 30, life: .3, core: .5 }); spray(tx, ty, { sparks: 5, R: 45, tints: [C.cyan, C.bolt] }); }
        }
      }
      s.x = m.x; s.y = m.y; s.rot = m.rot;
    }
  }, () => { list.forEach(m => { m.s.life = Math.min(m.s.life, .001); }); rest(); });
}

/* ---------- lesson complete ---------- */
function complete({ x, y, calm } = {}) {
  if (document.hidden) return Promise.resolve();
  if (!useGL(calm)) return domBurst(x, y, 4, calm);
  const R = Math.min(innerWidth * .62, 330), tints = [C.cyan, 0x1f8fd0, 0xffc83d, C.teal, 0x8fe3e6, 0xff8f6b];
  ring({ x, y, R: R * 1.12, life: 1.1, rays: true, ink: C.cyan, a: .85, layer: 'under' });
  ring({ x, y, R: R * .8, life: .62, delay: .05, ink: 0x1fb0cf, core: .8 });
  spawn({ tex: 'star', x, y, size: 130, s0: .4, s1: 1.1, life: .36, delay: .04, tint: 0x5fdcf0, spin: .5, fade: .3 });
  for (let i = 0; i < 54; i++) {
    const a = -Math.PI / 2 + rnd(-1, 1) ** 3 * .5 + rnd(-1.55, 1.55), v = R * rnd(2, 6.4), shard = i % 3 === 0;
    spawn({ tex: shard ? 'shard' : 'paper', x: x + rnd(-10, 10), y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 40, g: 760, drag: 3.7, rot: rnd(0, TAU), spin: rnd(-6, 6), flip: shard ? 0 : rnd(8, 15), size: shard ? rnd(9, 15) : rnd(7, 11), life: rnd(.8, 1.04), delay: .05 + rnd(0, .05), tint: tints[i % 6], fade: .72 });
  }
  for (let i = 0; i < 9; i++) { const a = rnd(0, TAU), d = R * rnd(.3, .8); spawn({ tex: 'star', x: x + Math.cos(a) * d, y: y + Math.sin(a) * d * .7, size: rnd(16, 32), s0: 1.1, s1: .4, spin: 1.5, life: .4, delay: rnd(.2, .6), in: .35, tint: pick([C.cyan, C.bolt, 0xffc83d]) }); }
  return play(1100, () => {});
}

/* ---------- road progress ---------- */
function path({ points = [], calm } = {}) {
  const P = points.filter(p => p && isFinite(p.x) && isFinite(p.y)), end = P[P.length - 1];
  if (document.hidden || P.length < 2) return Promise.resolve();
  if (!useGL(calm)) return domPath(P, calm);
  const cum = [0];
  for (let i = 1; i < P.length; i++) cum.push(cum[i - 1] + Math.hypot(P[i].x - P[i - 1].x, P[i].y - P[i - 1].y));
  const L = cum[cum.length - 1] || 1, at = s => {
    let i = 1; while (i < P.length - 1 && cum[i] < s) i++;
    const k = sat((s - cum[i - 1]) / (cum[i] - cum[i - 1] || 1)); return { x: lerp(P[i - 1].x, P[i].x, k), y: lerp(P[i - 1].y, P[i].y, k) };
  };
  const sp = (o) => spawn({ life: 9, fade: .99, in: .001, x: P[0].x, y: P[0].y, ...o }), N = 16, tail = [];
  for (let i = 0; i < N; i++) tail.push([sp({ tex: 'line', h: 1, tint: 0x1fb0cf, a: .85, layer: 'under' }), sp({ tex: 'line', h: 1, tint: C.ice })]);
  const head = [sp({ tex: 'glow', size: 74, tint: C.cyan, a: .75, layer: 'under' }), sp({ tex: 'star', size: 40, tint: C.bolt, spin: 5 }), sp({ tex: 'glow', size: 20 })];
  spawn({ tex: 'star', x: P[0].x, y: P[0].y, size: 46, s0: .4, s1: 1.1, life: .25, tint: C.cyan });
  let done = false;
  const drop = p => { p.life = .001; };
  return play(960, t => {
    const h = smooth(seg(t, .04, .62)) * L, b = smooth(seg(t, .16, .74)) * L, pt = at(h);
    for (const p of head) { p.x = pt.x; p.y = pt.y; if (done) p.a = 0; }
    for (let i = 0; i < N; i++) {
      const A = at(lerp(b, h, i / N)), B = at(lerp(b, h, (i + 1) / N)), d = Math.hypot(B.x - A.x, B.y - A.y), w = lerp(3, 17, (i + 1) / N);
      tail[i].forEach((p, j) => { p.x = (A.x + B.x) / 2; p.y = (A.y + B.y) / 2; p.rot = Math.atan2(B.y - A.y, B.x - A.x); p.k0 = (d + (j ? 2 : 4)) / 108; p.ky = w * (j ? .5 : 1.5) / 20; p.a = h - b < 1 ? 0 : j ? 1 : .85; });
    }
    if (!done && Math.random() < .5) spawn({ tex: 'streak', x: pt.x, y: pt.y, vx: rnd(-90, 90), vy: rnd(-90, 60), g: 200, align: true, drag: 2, size: rnd(10, 18), life: rnd(.2, .35), tint: pick([C.cyan, C.bolt]) });
    if (!done && t >= .6) { done = true; ring({ x: end.x, y: end.y, R: 58, life: .36 }); spray(end.x, end.y, { shards: 6, sparks: 8, R: 62 }); spawn({ tex: 'star', x: end.x, y: end.y, size: 60, s0: .5, s1: 1.1, life: .26, tint: C.bolt, fade: .3 }); }
  }, () => { tail.flat().concat(head).forEach(drop); });
}

/* ---------- treasure chest ---------- */
const chestUniforms = T => ({ uP: 0, uMode: 0, uBand: T.band, uER: T.er, uCol: T.col, uHot: 0, uOpen: 0, uEmb: new Float32Array([T.ex, T.ey]), uTint: rgb(T.c), uIce: rgb(C.ice) });
const chestImgs = [];
function chestImg(r) {
  if (!chestImgs[r]) { const im = chestImgs[r] = new Image(); im.src = `./assets/chest-${r}.webp`; im.decode && im.decode().catch(() => { if (!im.naturalWidth) chestImgs[r] = null; }); }
  return chestImgs[r];
}
const chestTex = r => { const im = chestImg(r); return im._tex || (im._tex = new PIXI.ImageSource({ resource: im })); };
const ready = r => { const im = chestImg(r); return im.complete && im.naturalWidth > 0; };

function chest(host, { rank = 0, calm } = {}) {
  rank = Math.max(0, Math.min(3, rank | 0)); [0, 1, 2, 3].forEach(chestImg);
  const div = css => { const d = document.createElement('div'); d.style.cssText = css; return d; };
  const was = host.style.position, wrap = div('position:absolute;pointer-events:none'), me = {};
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
  wrap.setAttribute('aria-hidden', 'true'); wrap.className = 'fx-chest';
  const halo = div('position:absolute;inset:-6% -4%;opacity:.35'), light = div('position:absolute;width:44%;height:50%;opacity:0'), img = new Image();
  img.alt = ''; img.draggable = false; img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block';
  wrap.append(halo, img, light); host.appendChild(wrap);
  let anims = [], cur = null, opened = false, dead = false, box = null;
  const layout = () => { const w = host.clientWidth, h = host.clientHeight, s = Math.min(w / IW, h / IH); wrap.style.cssText += `;width:${IW * s}px;height:${IH * s}px;left:${(w - IW * s) / 2}px;top:${(h - IH * s) / 2}px`; };
  const show = r => {
    const T = TIERS[r]; img.src = chestImg(r).src; img.style.opacity = 1;
    halo.style.background = `radial-gradient(closest-side,${hex(T.c)}66,${hex(T.c)}00)`;
    light.style.cssText += `;left:${T.ex * 100 - 22}%;top:${T.ey * 100 - 25}%;background:radial-gradient(closest-side,${hex(T.hi)}cc,${hex(T.hi)}00)`;
  };
  const still = () => { anims.forEach(a => a.cancel()); anims = []; };
  layout(); show(rank);
  const ro = window.ResizeObserver ? new ResizeObserver(layout) : null; ro && ro.observe(host);
  const read = () => { // follow scroll and resize every frame; shift our particles by the same amount
    const r = wrap.getBoundingClientRect(), b = { x: r.left, y: r.top, w: r.width, h: r.height };
    if (box) { const dx = b.x - box.x, dy = b.y - box.y; if (dx || dy) for (const p of parts) if (p.owner === me) { p.x += dx; p.y += dy; p.ox += dx; p.oy += dy; if (p.to) { p.to.x += dx; p.to.y += dy; } } }
    return box = b;
  };
  const place = (m, x, y, w, h) => { m.position.set(x, y); m.scale.set(w, h); };
  const mesh = (r, to = r) => makeMesh(chestProg, chestUniforms(TIERS[r]), { uTexA: chestTex(r), uTexB: chestTex(to), uSampler: chestTex(r).style });
  /* One thing at a time: a new call fast-forwards the one that is running. */
  const run = (ms, step, done) => { cur && cur(); const c0 = new Set(clips), p = play(ms, step, () => { cur = null; done && done(); }, me); const c = [...clips].find(k => !c0.has(k)); cur = c ? c.end : null; return p; };
  const charge = (T, e, n, delay = 0) => { for (let i = 0; i < n; i++) { const a = rnd(0, TAU), d = box.w * rnd(.34, .56); spawn({ tex: 'streak', x: e.x + Math.cos(a) * d, y: e.y + Math.sin(a) * d, to: { ...e }, swirl: 1.1, size: rnd(20, 34), life: rnd(.16, .24), delay: delay + rnd(0, .06), tint: pick([T.c, C.cyan, C.bolt]), fade: .9, owner: me }); } };

  function glTap(to) {
    const up = to > rank, T = TIERS[rank], N = TIERS[up ? to : rank], m = mesh(rank, to), u = m.u;
    box = null; read(); still(); layers.chest.addChild(m);
    let hit = false;
    const E = () => ({ x: box.x + N.ex * box.w, y: box.y + N.ey * box.h });
    charge(T, E(), up ? 20 : 10);
    if (up) rank = to;
    return run(up ? 1250 : 560, t => {
      read(); img.style.opacity = 0;
      const k = seg(t, 0, .25), a = Math.max(0, t - .25), e = E(), W = box.w;
      const sq = up ? -.055 * inCubic(k) * (t < .25) + (t >= .25 ? .13 * Math.exp(-a * 6.5) * Math.cos(a * 17) : 0) : -.025 * inCubic(k) * (t < .25) + (t >= .25 ? -.022 * Math.exp(-a * 9) * Math.cos(a * 26) : 0);
      const sx = 1 + sq * (up ? .7 : -.5), sy = 1 + sq, foot = box.y + box.h * .9;
      place(m, box.x + W / 2, foot - (foot - box.y - box.h / 2) * sy, W * sx, box.h * sy);
      u.uHot = t < .25 ? k * k : Math.exp(-a * (up ? 3 : 8));
      if (up) { u.uP = seg(t, .27, .92); u.uTint = rgb(N.c); u.uEmb[0] = lerp(T.ex, N.ex, u.uP); u.uEmb[1] = lerp(T.ey, N.ey, u.uP); }
      if (t < .25 || hit) return;
      hit = true;
      if (!up) { spray(e.x, e.y, { sparks: 7, shards: 3, R: W * .22, tints: [T.c, C.cyan], owner: me }); ring({ x: e.x, y: e.y, R: W * .2, life: .28, ink: T.c, core: .6, a: .8, owner: me }); return; }
      const o = { owner: me, forks: 2 };
      bolt(e.x + rnd(-.1, .1) * W, box.y - W * .3, e.x, e.y, W * .022, o); // the strike
      for (let i = 0; i < 1 + to; i++) { const an = Math.PI * (.12 + .76 * (i + .5) / (1 + to)) * (i % 2 ? -1 : 1) + rnd(-.2, .2); bolt(e.x, e.y, e.x + Math.cos(an) * W * .52, e.y + Math.sin(an) * W * .42, W * .015, { ...o, forks: 1, delay: .03 }); }
      spawn({ tex: 'glow', layer: 'under', x: e.x, y: e.y, size: W * 1.7, s0: .5, s1: 1, life: .8, tint: N.c, a: .6, fade: .2, owner: me });
      ring({ x: e.x, y: e.y, R: W * .66, life: .62, ink: N.c, owner: me });
      spawn({ tex: 'star', x: e.x, y: e.y, size: W * .5, s0: .4, s1: 1.1, life: .3, spin: .8, tint: N.hi, fade: .3, owner: me });
      spray(e.x, e.y, { shards: 14 + to * 4, sparks: 14 + to * 3, R: W * .6, tints: [N.c, N.hi, N.c, C.cyan], owner: me });
      for (let i = 0; i < 7 + to; i++) spawn({ tex: 'star', x: box.x + rnd(.12, .88) * W, y: box.y + rnd(.12, .8) * box.h, size: rnd(14, 30), s0: 1.1, s1: .3, spin: 1.6, life: rnd(.3, .42), delay: rnd(.35, .62), in: .35, tint: N.hi, layer: i % 2 ? 'add' : 'main', owner: me });
    }, () => { m.destroy(); if (!dead) { show(rank); idle(); } });
  }

  function glOpen(count) {
    const T = TIERS[rank], group = layers.chest.addChild(new PIXI.Container()), back = mesh(rank), lid = mesh(rank), base = mesh(rank), pile = new PIXI.Container();
    group.addChild(back, lid, base); back.u.uMode = 3; lid.u.uMode = 0; base.u.uMode = 2; back.u.uIce = rgb(0xfffbe6);
    box = null; read(); still();
    const W0 = box.w, slots = pileSlots(count, W0), jewels = slots.map((s, i) => {
      const n = new PIXI.Sprite(tex.gem); n.anchor.set(.5); n.visible = false; n.zIndex = -s.row; pile.addChild(n);
      return { ...s, n, t0: .40 + i / slots.length * .5 + rnd(0, .03), x0: rnd(-.14, .14), h: rnd(.42, .78), w: rnd(-5, 5), hop: rnd(.04, .08) };
    });
    pile.sortableChildren = true;
    const beams = [0, 1, 2].map(i => spawn({ tex: 'beam', into: group, life: 9, in: .001, fade: .99, a: 0, tint: [T.c, T.hi, C.white][i], owner: me, h: 10 }));
    const flare = spawn({ tex: 'glow', into: group, life: 9, in: .001, fade: .99, a: 0, tint: T.hi, owner: me, h: 10 });
    group.addChild(pile);
    charge(T, { x: box.x + T.ex * box.w, y: box.y + T.ey * box.h }, 16);
    let pop = false;
    return run(2150, t => {
      const b = read(), { w: W, h: H } = b; img.style.opacity = 0;
      const k = seg(t, 0, .3), o = outBack(seg(t, .3, .62)), settle = t > .3 ? .05 * Math.exp(-(t - .3) * 7) * Math.cos((t - .3) * 20) : -.06 * smooth(k);
      const foot = b.y + H * .9, sy = 1 + settle, sx = 1 - settle * .6, Y = v => foot - (foot - (b.y + v * H)) * sy, open = t > .3;
      const glow = open ? Math.min(1, .55 + (t - .3) * 2) * (1 - .25 * seg(t, 1.5, 2.1)) : 0;
      // Lid: foreshortens and rises about its back hinge. Before opening it is the whole chest.
      const ls = open ? 1 - .24 * o : 1, gap = open ? .115 * o : 0;
      lid.u.uMode = open ? 1 : 0; base.visible = back.visible = open; lid.u.uHot = k * (open ? .55 : 1);
      place(lid, b.x + W / 2, Y(T.band - gap) - (T.band - .5) * H * ls * sy, W * sx * (open ? 1 - .02 * o : 1), H * ls * sy);
      place(base, b.x + W / 2, Y(.5), W * sx, H * sy); base.u.uHot = glow;
      const mw = [.665, .69, .715, .70][rank] * W; place(back, b.x + (rank ? .5 : .521) * W, Y(T.band - .075), mw * sx, .16 * H * sy); back.u.uHot = glow * 1.15; back.u.uOpen = open ? 1 : 0;
      if (open && !pop) {
        pop = true; const ex = b.x + W / 2, ey = Y(T.band - .06);
        ring({ x: ex, y: ey, R: W * .6, life: .55, ink: T.c, core: .5, owner: me }); spray(ex, ey, { shards: 10, sparks: 18, R: W * .55, tints: [T.c, T.hi, C.cyan], up: 1, owner: me });
      }
      const lit = seg(t, .32, .5) * (1 - smooth(seg(t, 1.35, 1.95)));
      beams.forEach((p, i) => { const bw = W * [.98, .74, .4][i] * (.82 + .18 * outCubic(seg(t, .32, .7))), bh = H * [.98, .92, .7][i] * outCubic(seg(t, .32, .6)); p.k0 = bw / 124; p.ky = bh / 120; p.x = b.x + W / 2; p.y = Y(T.band) - bh / 2; p.a = lit * [.42, .5, .35][i]; });
      flare.x = b.x + W / 2; flare.y = Y(T.band - .04); flare.k0 = W * .8 / 128; flare.ky = H * .3 / 128; flare.a = lit * .8;
      for (const j of jewels) {
        const g = 5.4, y0 = T.band - .06, yl = j.y, T1 = Math.sqrt(2 * j.h / g) + Math.sqrt(2 * (j.h + yl - y0) / g), s = t - j.t0, X = j.x, near = X * .93;
        if (s < 0) continue;
        const hopT = 2 * Math.sqrt(2 * j.hop / g), r = Math.min(s, T1), q = sat((s - T1) / hopT); let x, y;
        if (s < T1) { x = lerp(j.x0, near, s / T1); y = y0 - Math.sqrt(2 * g * j.h) * s + .5 * g * s * s; } else { x = lerp(near, X, q); y = yl - 4 * j.hop * q * (1 - q); }
        j.n.visible = true; j.n.position.set(b.x + W / 2 + x * W, b.y + y * H); j.n.rotation = j.rot + (T1 - r) * j.w + (1 - q) * .3 * (s >= T1);
        const sc = j.size * W / 120 * lerp(.45, 1, outCubic(sat(s / .22))), sqz = s > T1 && s < T1 + .09 ? .12 * Math.sin((s - T1) / .09 * Math.PI) : 0; j.n.scale.set(sc * (1 + sqz), sc * (1 - sqz));
        if (s > T1 && !j.lit) { j.lit = true; if (Math.random() < .5) spawn({ tex: 'star', x: j.n.x + rnd(-6, 6), y: j.n.y - 8, size: rnd(12, 22), s0: .6, s1: 1, life: .26, tint: C.ice, layer: 'add', owner: me }); }
      }
    }, () => {
      for (const p of [...beams, flare]) if (p) { p.life = .001; p.n.removeFromParent(); }
      opened = true;
      if (!dead) snapshot(group, slots);
      group.destroy({ children: true });
    });
  }
  /* The finished pose becomes a DOM bitmap: it scrolls natively and the GPU can sleep. */
  function snapshot(group, slots) {
    try {
      if (!live || document.hidden) throw 0;
      const w = box.w * 1.12, h = box.h * 1.3, r = app.renderer.resolution, k = Math.min(1, vw / w, vh / h), S = app.stage, c = document.createElement('canvas');
      const others = S.children.filter(l => l !== layers.chest && l.visible); // render the chest alone at the top-left, then copy it
      others.forEach(l => { l.visible = false; }); S.scale.set(k); S.position.set((box.w * .06 - box.x) * k, (box.h * .15 - box.y) * k);
      app.render(); c.width = Math.round(w * k * r); c.height = Math.round(h * k * r); c.getContext('2d').drawImage(canvas, 0, 0);
      others.forEach(l => { l.visible = true; }); S.scale.set(1); S.position.set(0, 0);
      c.style.cssText = 'position:absolute;left:-6%;top:-15%;width:112%;height:130%'; wrap.append(c); img.style.opacity = 0;
    } catch (e) { img.style.opacity = 1; domPile(slots); }
    halo.style.opacity = .6;
  }
  function domPile(slots, t = 0, drop = false) {
    slots.forEach((s, i) => {
      const g = div(`position:absolute;width:${s.size * 100}%;aspect-ratio:1;left:${50 + (s.x - s.size / 2) * 100}%;top:${(s.y - s.size * IW / IH / 2) * 100}%;transform:rotate(${s.rot}rad);z-index:${3 - s.row};${gemCSS()}`);
      wrap.append(g);
      if (t && g.animate) g.animate(drop ? [{ transform: `translate(${-s.x * wrap.clientWidth}px,${-wrap.clientHeight * .4}px) scale(.4)`, opacity: 0, easing: 'cubic-bezier(.2,.7,.5,1)' }, { transform: `translate(${-s.x * .5 * wrap.clientWidth}px,${-wrap.clientHeight * .75}px)`, opacity: 1, offset: .4, easing: 'cubic-bezier(.5,0,.9,.6)' }, { transform: `rotate(${s.rot}rad)`, opacity: 1 }] : [{ opacity: 0 }, { opacity: 1 }], { duration: t, delay: drop ? 150 + i * 14 : 0, fill: 'backwards' });
    });
  }
  function domTap(to) {
    const up = to > rank, q = quiet(calm); still();
    if (up) {
      const old = img.cloneNode(); wrap.insertBefore(old, light); rank = to; show(rank);
      if (old.animate) { old.animate([{ opacity: 1 }, { opacity: 0 }], { duration: q ? 260 : 450, fill: 'forwards', easing: 'ease-in-out' }); if (!q) img.animate([{ transform: 'scale(.95)' }, { transform: 'scale(1.06)', offset: .45 }, { transform: 'none' }], { duration: 520, easing: 'ease-out' }); }
      if (light.animate) light.animate([{ opacity: 0 }, { opacity: 1 }, { opacity: 0 }], { duration: q ? 290 : 560 });
      return run(q ? 300 : 560, null, () => { old.remove(); if (!dead) idle(); });
    }
    if (light.animate) light.animate([{ opacity: 0 }, { opacity: .8 }, { opacity: 0 }], { duration: 290 });
    return run(300, null, () => { if (!dead) idle(); });
  }
  function domOpen(count) {
    const q = quiet(calm), slots = pileSlots(count, wrap.clientWidth || 280); still(); opened = true;
    if (light.animate) light.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 280 }); light.style.opacity = .85; halo.style.opacity = .8;
    if (!q && img.animate) img.animate([{ transform: 'none' }, { transform: 'scale(1.03,.94) translateY(3%)', offset: .4 }, { transform: 'scale(.99,1.04) translateY(-2%)', offset: .7 }, { transform: 'none' }], { duration: 480, easing: 'ease-out' });
    domPile(slots, q ? 280 : 700, !q);
    return run(q ? 300 : 870 + slots.length * 14, null);
  }
  function idle() { // light only, compositor-driven, no rAF
    still();
    if (dead || opened) return;
    if (quiet(calm) || !light.animate) return;
    const o = { duration: 2600, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' };
    anims = [halo.animate([{ opacity: .3 }, { opacity: .85 }], o), light.animate([{ opacity: 0 }, { opacity: .5 }], o)];
  }
  Object.assign(me, {
    idle,
    tap(upTo) {
      if (dead || opened) return Promise.resolve();
      cur && cur();
      const to = Math.max(rank, Math.min(3, upTo | 0));
      return useGL(calm) && !document.hidden && ready(rank) && ready(to) ? glTap(to) : domTap(to);
    },
    open(count = 0) {
      if (dead || opened) return Promise.resolve();
      cur && cur();
      return useGL(calm) && !document.hidden && ready(rank) ? glOpen(count) : domOpen(count);
    },
    destroy() {
      if (dead) return;
      dead = true; cur && cur(); still(); ro && ro.disconnect(); chests.delete(me); wrap.remove(); host.style.position = was;
      for (const p of parts) if (p.owner === me) p.life = 0;
    }
  });
  chests.add(me);
  return me;
}
/* Resting places for the gem heap in front of the chest: a low mound, widest row first. x is relative to the centre. */
function pileSlots(count, w) {
  const n = Math.min(Math.max(0, count | 0), 30), size = Math.max(.085, Math.min(.115, 30 / w)), step = size * .80, out = [];
  let base = 1; while (base * 3 - 3 < n && base < Math.floor(.98 / step)) base++;
  if (n < 4) base = n;
  for (let row = 0, len = base; out.length < n; row++, len = Math.max(2, len - 2)) {
    const m = Math.min(len, n - out.length);
    for (let i = 0; i < m; i++) out.push({ row, size: size * rnd(.92, 1.08), x: (i - (m - 1) / 2) * step + rnd(-.008, .008), y: .955 - row * size * .72 + rnd(-.008, .008), rot: rnd(-.38, .38) });
  }
  return out.sort((a, b) => a.row - b.row || Math.random() - .5);
}

/* ---------- DOM fallback and calm mode ---------- */
let domLayer = null;
function dot(x, y, size, css, frames, ms, delay = 0) {
  if (!domLayer) { domLayer = document.createElement('div'); domLayer.id = 'fx-dom'; domLayer.setAttribute('aria-hidden', 'true'); domLayer.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:60;overflow:hidden'; document.body.appendChild(domLayer); }
  const d = document.createElement('div');
  d.style.cssText = `position:absolute;left:${x - size / 2}px;top:${y - size / 2}px;width:${size}px;height:${size}px;opacity:0;${css}`;
  domLayer.appendChild(d);
  if (d.animate) d.animate(frames, { duration: ms, delay, easing: 'ease-out', fill: 'both' });
  return play(ms + delay, null, () => { d.remove(); if (domLayer && !domLayer.firstChild) { domLayer.remove(); domLayer = null; } });
}
const softGlow = (x, y, size) => dot(x, y, size, `background:radial-gradient(closest-side,${hex(C.cyan)}aa,${hex(C.cyan)}00)`, [{ opacity: 0 }, { opacity: 1, offset: .35 }, { opacity: 0 }], 290);
const domRing = (x, y, size, delay = 0) => dot(x, y, size, `border-radius:50%;box-sizing:border-box;border:5px solid ${hex(C.cyan)}`, [{ transform: 'scale(.15)', opacity: 1 }, { transform: 'scale(1)', opacity: 0 }], 480, delay);
function domBurst(x, y, combo, calm) {
  if (document.hidden) return Promise.resolve();
  if (quiet(calm)) return softGlow(x, y, 200);
  const R = combo >= 4 ? 120 : combo >= 2 ? 100 : 80, n = combo >= 4 ? 14 : 9, all = [domRing(x, y, R * 2), dot(x, y, R, `background:radial-gradient(closest-side,${hex(C.ice)},${hex(C.cyan)}bb 45%,${hex(C.cyan)}00)`, [{ transform: 'scale(.4)', opacity: 1 }, { transform: 'scale(1.2)', opacity: 0 }], 380)];
  for (let i = 0; i < n; i++) {
    const a = (i + Math.random() * .7) / n * TAU, d = R * rnd(.7, 1.1), dx = Math.cos(a) * d, dy = Math.sin(a) * d;
    all.push(dot(x, y, rnd(9, 15), `background:${hex([C.cyan, C.bolt, C.teal][i % 3])};clip-path:polygon(50% 0,85% 45%,50% 100%,15% 55%)`, [{ transform: 'none', opacity: 1 }, { transform: `translate(${dx}px,${dy}px) rotate(${rnd(90, 240)}deg)`, opacity: 1, offset: .55 }, { transform: `translate(${dx * 1.15}px,${dy * 1.15 + 34}px) rotate(${rnd(240, 400)}deg) scale(.4)`, opacity: 0 }], rnd(520, 700)));
  }
  return Promise.all(all).then(() => {});
}
function domGems(x, y, tx, ty, count, calm, hit) {
  if (quiet(calm)) return softGlow(tx, ty, 90);
  const all = [];
  for (let i = 0; i < count; i++) {
    const a = -Math.PI / 2 + rnd(-1.2, 1.2), d = rnd(40, 95), sx = Math.cos(a) * d, sy = Math.sin(a) * d, T = 1000 + i * 16;
    all.push(dot(x, y, 25, gemCSS(), [{ transform: 'scale(.4)', opacity: 1 }, { transform: `translate(${sx}px,${sy}px)`, opacity: 1, offset: .22, easing: 'ease-in' }, { transform: `translate(${sx * 1.3}px,${rnd(45, 70)}px)`, opacity: 1, offset: .5, easing: 'ease-in' }, { transform: `translate(${tx - x}px,${ty - y}px) scale(.7)`, opacity: 1 }], T).then(hit));
  }
  return Promise.all(all).then(() => {});
}
function domPath(P, calm) {
  const e = P[P.length - 1];
  if (quiet(calm)) return softGlow(e.x, e.y, 110);
  let L = 0; const cum = P.map((p, i) => i ? L += Math.hypot(p.x - P[i - 1].x, p.y - P[i - 1].y) : 0);
  const fr = P.map((p, i) => ({ transform: `translate(${p.x - P[0].x}px,${p.y - P[0].y}px)`, opacity: 1, offset: cum[i] / (L || 1), easing: 'linear' }));
  return Promise.all([dot(P[0].x, P[0].y, 34, `background:radial-gradient(closest-side,#fff,${hex(C.bolt)} 40%,${hex(C.cyan)}00)`, fr, 600), domRing(e.x, e.y, 90, 580)]).then(() => {});
}

window.SprintFX = {
  load, burst, gems, complete, path, chest,
  stats: () => ({ webgl: live, renderer: live ? glKind : 'dom', frames: st.frames, active: parts.length + clips.size, avgMs: st.frames ? +(st.sum / st.frames).toFixed(2) : 0, worstMs: +st.worst.toFixed(2), cpuMs: st.frames ? +(st.cpu / st.frames).toFixed(2) : 0 }),
  stop: clearAll
};
})();
