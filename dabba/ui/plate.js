/* The plate painter. Every dish picture in Dabba is drawn here from its real ingredient list, so swapping spinach for
   kale changes the picture too. No image files, no image model, nothing to download.
   spec: vessel|base|#colour|glyph:#colour,glyph:#colour|seed|rim */
const mixc = (hex, k) => { // k<0 darker, k>0 lighter
  const n = parseInt(hex.slice(1), 16), t = k < 0 ? 0 : 255, a = Math.abs(k);
  const f = (v) => Math.round(v + (t - v) * a);
  return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`;
};
function painter(g, seed) {
  let s = seed >>> 0;
  const R = (a = 1, b) => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    const u = ((t ^ (t >>> 14)) >>> 0) / 4294967296; return b === undefined ? u * a : a + u * (b - a); };
  const TAU = Math.PI * 2, SH = "rgba(58,8,30,.34)";
  const circ = (x, y, r, f) => { g.beginPath(); g.arc(x, y, r, 0, TAU); g.fillStyle = f; g.fill(); };
  const blob = (x, y, r, wob, n = 9) => { // smooth irregular closed shape
    const p = []; for (let i = 0; i < n; i++) { const a = i / n * TAU, q = r * (1 + R(-wob, wob)); p.push([x + Math.cos(a) * q, y + Math.sin(a) * q]); }
    g.beginPath(); for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; i ? g.quadraticCurveTo(a[0], a[1], m[0], m[1]) : g.moveTo((p[n - 1][0] + a[0]) / 2, (p[n - 1][1] + a[1]) / 2) || g.quadraticCurveTo(a[0], a[1], m[0], m[1]); }
    g.closePath(); };
  const inDisc = (cx, cy, r) => { const a = R(TAU), q = r * Math.sqrt(R()); return [cx + Math.cos(a) * q, cy + Math.sin(a) * q]; };
  const at = (x, y, rot, k, fn) => { g.save(); g.translate(x, y); g.rotate(rot); g.scale(k, k); fn(); g.restore(); };
  // draw a path twice: once as a hard shadow, once for real. The shadow offset is undone for rotation so light stays put.
  const solid = (path, fill, rot = 0, d = 9) => {
    const c = Math.cos(-rot), q = Math.sin(-rot), dx = d * .75, dy = d * 1.1;
    g.save(); g.translate(dx * c - dy * q, dx * q + dy * c); path(); g.fillStyle = SH; g.fill(); g.restore(); path(); g.fillStyle = fill; g.fill(); };
  const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

  const G = {
    coin(c, t) { solid(() => { g.beginPath(); g.arc(0, 0, 34, 0, TAU); }, mixc(c, -.18), t); circ(0, 0, 28, mixc(c, .28)); circ(0, 0, 15, mixc(c, .12));
      for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; circ(Math.cos(a) * 14, Math.sin(a) * 14, 2.6, mixc(c, .6)); } },
    ring(c, t) { g.lineWidth = 9; for (const [r, k] of [[38, 0], [23, .25]]) { g.save(); g.translate(4, 7); g.beginPath(); g.arc(0, 0, r, .3, 5.7); g.strokeStyle = SH; g.stroke(); g.restore();
        g.beginPath(); g.arc(0, 0, r, .3, 5.7); g.lineCap = "round"; g.strokeStyle = mixc(c, k); g.stroke(); g.lineWidth = 3; g.strokeStyle = mixc(c, .6); g.beginPath(); g.arc(0, 0, r - 2, 3.4, 4.9); g.stroke(); g.lineWidth = 8; } },
    ringlet(c, t) { g.lineWidth = 6; g.beginPath(); g.arc(3, 4, 12, 0, TAU); g.strokeStyle = SH; g.stroke(); g.beginPath(); g.arc(0, 0, 12, 0, TAU); g.strokeStyle = c; g.stroke(); g.beginPath(); g.arc(0, 0, 11, 3.6, 5); g.lineWidth = 3; g.strokeStyle = mixc(c, .55); g.stroke(); },
    tomato(c, t) { solid(() => { g.beginPath(); g.arc(0, 0, 44, 0, TAU); }, mixc(c, -.1), t); circ(0, 0, 38, mixc(c, .12)); for (let i = 0; i < 4; i++) at(0, 0, i * TAU / 4 + .3, 1, () => { g.beginPath(); g.ellipse(20, 0, 13, 10, 0, 0, TAU); g.fillStyle = mixc(c, -.2); g.fill(); for (const [x, y] of [[17, -4], [24, 3], [16, 5]]) { g.beginPath(); g.ellipse(x, y, 3.6, 2.2, .4, 0, TAU); g.fillStyle = "#FBE3A0"; g.fill(); } }); circ(-14, -18, 5, "rgba(255,255,255,.6)"); },
    chunk(c, t) { const w = R(26, 38), h = R(24, 34); solid(() => rr(-w, -h, w * 2, h * 2, 12), mixc(c, -.2), t); rr(-w, -h, w * 2 - 7, h * 2 - 9, 11); g.fillStyle = c; g.fill(); rr(-w + 7, -h + 6, w * .9, h * .5, 8); g.fillStyle = mixc(c, .3); g.fill(); for (let i = 0; i < 4; i++) circ(R(-w * .6, w * .6), R(-h * .5, h * .6), R(2, 4), mixc(c, -.28)); },
    cube(c, t) { solid(() => rr(-31, -29, 64, 60, 8), mixc(c, -.24), t); rr(-31, -29, 55, 50, 7); g.fillStyle = mixc(c, .1); g.fill(); rr(-26, -24, 26, 12, 5); g.fillStyle = mixc(c, .6); g.fill(); g.strokeStyle = "rgba(190,96,24,.65)"; g.lineWidth = 6; g.lineCap = "round"; g.beginPath(); g.moveTo(-18, 12); g.lineTo(13, 14); g.moveTo(-12, -2); g.lineTo(16, 0); g.stroke(); },
    strip(c, t) { const p = () => { g.beginPath(); g.moveTo(-50, -4); g.quadraticCurveTo(0, -38, 50, -8); g.quadraticCurveTo(56, 6, 46, 12); g.quadraticCurveTo(0, -14, -44, 16); g.quadraticCurveTo(-58, 8, -50, -4); g.closePath(); }; solid(p, mixc(c, -.06), t); g.beginPath(); g.moveTo(-40, -3); g.quadraticCurveTo(0, -30, 42, -5); g.strokeStyle = mixc(c, .45); g.lineWidth = 5; g.lineCap = "round"; g.stroke(); },
    stick(c, t) { solid(() => rr(-46, -9, 92, 18, 9), c, t, 7); rr(-40, -6, 76, 5, 3); g.fillStyle = mixc(c, .4); g.fill(); },
    leaf(c, t) { const p = () => { g.beginPath(); g.moveTo(-46, 4); g.bezierCurveTo(-30, -34, 18, -38, 48, 0); g.bezierCurveTo(20, 34, -26, 32, -46, 4); g.closePath(); }; solid(p, mixc(c, -.12), t); g.save(); p(); g.clip(); g.fillStyle = mixc(c, .16); g.fillRect(-60, -50, 120, 51); g.restore(); g.beginPath(); g.moveTo(-58, 6); g.quadraticCurveTo(0, -5, 44, 0); g.strokeStyle = mixc(c, .5); g.lineWidth = 3; g.stroke(); g.lineWidth = 1.8; for (const x of [-22, 0, 20]) { g.beginPath(); g.moveTo(x, -1); g.lineTo(x + 12, -17); g.moveTo(x, -1); g.lineTo(x + 12, 15); g.stroke(); } },
    herb(c, t) { for (let i = 0; i < 3; i++) at(0, 0, (i - 1) * .95 - 1.57, 1, () => { const p = () => { g.beginPath(); g.moveTo(0, 0); g.bezierCurveTo(8, -16, 26, -16, 32, -3); g.bezierCurveTo(30, 10, 10, 13, 0, 0); g.closePath(); }; solid(p, mixc(c, i === 1 ? .14 : -.06), t + (i - 1) * .95 - 1.57, 5); }); g.beginPath(); g.moveTo(0, 0); g.lineTo(-3, 22); g.strokeStyle = mixc(c, -.1); g.lineWidth = 3.5; g.stroke(); },
    floret(c, t) { solid(() => rr(-9, 4, 18, 42, 8), mixc(c, .5), t); for (const [x, y, r] of [[-22, 2, 20], [22, 2, 20], [0, -16, 25], [-12, -4, 18], [12, -4, 18]]) solid(() => { g.beginPath(); g.arc(x, y, r, 0, TAU); }, mixc(c, R(-.12, .06)), t, 5); for (let i = 0; i < 22; i++) { const a = R(TAU), q = R(30); circ(Math.cos(a) * q * 1.1, -8 + Math.sin(a) * q * .8, R(3, 5.5), mixc(c, R(-.2, .4))); } },
    mushroom(c, t) { const p = () => { g.beginPath(); g.moveTo(-42, 2); g.bezierCurveTo(-42, -46, 42, -46, 42, 2); g.quadraticCurveTo(30, 12, 13, 8); g.quadraticCurveTo(12, 30, 15, 38); g.quadraticCurveTo(0, 46, -15, 38); g.quadraticCurveTo(-12, 30, -13, 8); g.quadraticCurveTo(-30, 12, -42, 2); g.closePath(); }; solid(p, mixc(c, -.22), t); g.save(); g.scale(.82, .84); p(); g.fillStyle = mixc(c, .5); g.fill(); g.restore(); g.beginPath(); g.ellipse(0, 2, 24, 5, 0, 0, TAU); g.fillStyle = mixc(c, -.3); g.fill(); },
    pea(c, t) { solid(() => { g.beginPath(); g.arc(0, 0, 15, 0, TAU); }, c, t, 6); circ(-4, -5, 5, mixc(c, .5)); },
    bean(c, t) { const p = () => { g.beginPath(); g.ellipse(0, 0, 23, 17, 0, 0, TAU); }; solid(p, mixc(c, -.06), t, 7); g.beginPath(); g.ellipse(-5, -5, 11, 6, -.3, 0, TAU); g.fillStyle = mixc(c, .42); g.fill(); g.beginPath(); g.arc(9, 4, 5, 2, 4.6); g.strokeStyle = mixc(c, -.3); g.lineWidth = 2.5; g.stroke(); },
    lentil(c, t) { solid(() => { g.beginPath(); g.arc(0, 0, 8, 0, TAU); }, c, t, 3); circ(-2, -2, 3, mixc(c, .4)); },
    corn(c, t) { const p = () => { g.beginPath(); g.moveTo(-10, 12); g.quadraticCurveTo(-17, -10, 0, -13); g.quadraticCurveTo(17, -10, 10, 12); g.closePath(); }; solid(p, c, t, 5); circ(-3, -4, 4, mixc(c, .6)); },
    shred(c, t) { g.lineCap = "round"; for (const [col, o] of [[SH, 5], [mixc(c, R(-.14, .1)), 0]]) { g.beginPath(); g.moveTo(-34 + o * .7, 6 + o); g.quadraticCurveTo(0, -22 + o, 34 + o * .7, 4 + o); g.strokeStyle = col; g.lineWidth = 8; g.stroke(); } g.beginPath(); g.moveTo(-26, 3); g.quadraticCurveTo(0, -20, 24, 0); g.strokeStyle = mixc(c, .5); g.lineWidth = 2; g.stroke(); },
    chilli(c, t) { solid(() => { g.beginPath(); g.ellipse(0, 0, 19, 14, 0, 0, TAU); }, c, t, 6); g.beginPath(); g.ellipse(0, 0, 13, 9, 0, 0, TAU); g.fillStyle = mixc(c, .55); g.fill(); circ(-4, 0, 2.6, "#FFF3C4"); circ(5, 1, 2.6, "#FFF3C4"); },
    avocado(c, t) { for (let i = 0; i < 3; i++) at(0, i * 20 - 20, 0, 1, () => { const p = () => { g.beginPath(); g.moveTo(-52, 10); g.quadraticCurveTo(0, -42, 52, 10); g.quadraticCurveTo(0, -8, -52, 10); g.closePath(); }; solid(p, "#4B6B2C", t, 8); g.beginPath(); g.moveTo(-46, 7); g.quadraticCurveTo(0, -35, 46, 7); g.quadraticCurveTo(0, -9, -46, 7); g.fillStyle = mixc(c, .3); g.fill(); g.beginPath(); g.moveTo(-30, -5); g.quadraticCurveTo(0, -27, 30, -5); g.strokeStyle = "#F0EDA6"; g.lineWidth = 5; g.stroke(); }); },
    wedge(c, t) { const p = () => { g.beginPath(); g.arc(0, 0, 50, 0, Math.PI); g.closePath(); }; solid(p, mixc(c, -.08), t); g.beginPath(); g.arc(0, 2, 42, 0, Math.PI); g.closePath(); g.fillStyle = "#FFFBE6"; g.fill(); for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(0, 5); g.arc(0, 4, 37, i * Math.PI / 4 + .07, (i + 1) * Math.PI / 4 - .07); g.closePath(); g.fillStyle = mixc(c, .22); g.fill(); } },
    slice(c, t) { for (let i = 0; i < 3; i++) at(i * 17 - 17, 0, (i - 1) * .22, 1, () => { const p = () => { g.beginPath(); g.moveTo(0, -46); g.quadraticCurveTo(48, 0, 0, 46); g.quadraticCurveTo(14, 0, 0, -46); g.closePath(); }; solid(p, c, t, 7); g.beginPath(); g.moveTo(1, -37); g.quadraticCurveTo(34, 0, 1, 37); g.quadraticCurveTo(13, 0, 1, -37); g.fillStyle = "#FFF6DC"; g.fill(); }); },
    banana(c, t) { solid(() => { g.beginPath(); g.ellipse(0, 0, 34, 31, 0, 0, TAU); }, mixc(c, -.14), t); g.beginPath(); g.ellipse(-1, -2, 29, 26, 0, 0, TAU); g.fillStyle = mixc(c, .45); g.fill(); for (let i = 0; i < 3; i++) { const a = i * TAU / 3; g.beginPath(); g.ellipse(Math.cos(a) * 8, Math.sin(a) * 8, 3, 5, a, 0, TAU); g.fillStyle = "#B98A45"; g.fill(); } },
    berry(c, t) { const k = R() < .4 ? "#D8274B" : c; solid(() => { g.beginPath(); g.arc(0, 0, 25, 0, TAU); }, k, t, 8); circ(-7, -8, 8, mixc(k, .4)); g.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU, q = i % 2 ? 5 : 10; g.lineTo(5 + Math.cos(a) * q, 5 + Math.sin(a) * q); } g.closePath(); g.fillStyle = mixc(k, -.4); g.fill(); },
    nut(c, t) { const p = () => { g.beginPath(); g.moveTo(-22, 0); g.quadraticCurveTo(-12, -19, 16, -10); g.quadraticCurveTo(30, 0, 16, 10); g.quadraticCurveTo(-12, 18, -22, 0); g.closePath(); }; solid(p, c, t, 7); g.beginPath(); g.moveTo(-15, -1); g.quadraticCurveTo(0, -7, 18, 0); g.strokeStyle = mixc(c, -.3); g.lineWidth = 2.5; g.stroke(); g.beginPath(); g.ellipse(-3, -8, 9, 3, .1, 0, TAU); g.fillStyle = mixc(c, .5); g.fill(); },
    seed(c, t) { solid(() => { g.beginPath(); g.ellipse(0, 0, 11, 6, 0, 0, TAU); }, c, t, 4); g.beginPath(); g.ellipse(-2, -2, 5, 2, 0, 0, TAU); g.fillStyle = mixc(c, .45); g.fill(); },
    sesame(c, t) { solid(() => { g.beginPath(); g.ellipse(0, 0, 8, 4.6, 0, 0, TAU); }, c, t, 3); },
    pepper(c) { circ(0, 0, R(3, 6), c); },
    egg(c, t) { const r = R.keep; blob(0, 0, 92, .13, 8); g.save(); g.translate(8, 13); g.fillStyle = SH; g.fill(); g.restore(); g.fillStyle = "#FFFDF6"; g.fill(); g.lineWidth = 6; g.strokeStyle = "rgba(214,150,70,.35)"; g.stroke(); circ(9, 8, 38, "rgba(160,80,0,.22)"); circ(4, 2, 37, "#FF9F0F"); circ(1, -2, 31, c); g.beginPath(); g.ellipse(-9, -15, 12, 6, -.6, 0, TAU); g.fillStyle = "rgba(255,255,255,.85)"; g.fill(); },
    prawn(c, t) { g.lineCap = "round"; const a = (o, col, w) => { g.beginPath(); g.arc(o * .7, o, 27, .5, 4.9); g.strokeStyle = col; g.lineWidth = w; g.stroke(); }; a(8, SH, 25); a(0, c, 25); g.beginPath(); g.arc(0, 0, 31, .7, 4.7); g.strokeStyle = mixc(c, .5); g.lineWidth = 6; g.stroke(); for (let i = 0; i < 5; i++) { const q = .9 + i * .8; g.beginPath(); g.moveTo(Math.cos(q) * 17, Math.sin(q) * 17); g.lineTo(Math.cos(q + .1) * 38, Math.sin(q + .1) * 38); g.strokeStyle = mixc(c, -.2); g.lineWidth = 3; g.stroke(); } at(6, -30, -.2, 1, () => { g.beginPath(); g.moveTo(0, 0); g.lineTo(26, -14); g.lineTo(22, 2); g.lineTo(27, 14); g.closePath(); g.fillStyle = mixc(c, -.12); g.fill(); }); },
    fillet(c, t) { const p = () => { g.beginPath(); g.moveTo(-118, -14); g.bezierCurveTo(-90, -62, 70, -66, 122, -20); g.bezierCurveTo(136, 12, 110, 46, 60, 50); g.bezierCurveTo(-20, 62, -112, 52, -118, -14); g.closePath(); }; solid(p, mixc(c, -.12), t, 14); g.save(); p(); g.clip(); g.translate(-3, -7); p(); g.fillStyle = c; g.fill(); g.strokeStyle = mixc(c, .5); g.lineWidth = 6; for (let x = -120; x < 150; x += 30) { g.beginPath(); g.moveTo(x, -70); g.quadraticCurveTo(x + 34, 0, x - 4, 70); g.stroke(); } g.strokeStyle = "rgba(120,44,10,.45)"; g.lineWidth = 8; for (const x of [-60, 0, 60]) { g.beginPath(); g.moveTo(x - 26, 46); g.lineTo(x + 26, -48); g.stroke(); } g.restore(); },
    crumb(c, t) { blob(0, 0, R(12, 22), .25, 7); g.save(); g.translate(4, 7); g.fillStyle = SH; g.fill(); g.restore(); const k = mixc(c, R(-.15, .18)); g.fillStyle = k; g.fill(); circ(-4, -5, 4, mixc(c, .35)); },
    dollop(c, t) { blob(0, 0, 60, .1, 9); g.save(); g.translate(8, 12); g.fillStyle = SH; g.fill(); g.restore(); g.fillStyle = mixc(c, -.04); g.fill(); g.lineCap = "round"; g.beginPath(); for (let a = 0; a < 12; a += .3) g.lineTo(Math.cos(a) * a * 3.4, Math.sin(a) * a * 3.2); g.strokeStyle = "rgba(120,90,120,.18)"; g.lineWidth = 7; g.stroke(); },
    swirl(c, t) { g.lineCap = "round"; g.beginPath(); for (let a = 0; a < 15; a += .25) g.lineTo(Math.cos(a) * a * 11, Math.sin(a) * a * 9.5); g.strokeStyle = mixc(c, -.02); g.globalAlpha = .9; g.lineWidth = 11; g.stroke(); g.globalAlpha = 1; },
    drizzle(c, t) { g.lineCap = "round"; g.lineJoin = "round"; for (const [o, col, w] of [[5, SH, 8], [0, c, 9], [-2, mixc(c, .5), 2.5]]) { g.beginPath(); for (let q = 0; q <= 26; q += .4) g.lineTo(-190 + q * 14.5 + Math.sin(q * 1.25) * 34 + o * .6, Math.cos(q * 1.25) * 62 * Math.sin(q / 26 * 3.14) + o); g.strokeStyle = col; g.lineWidth = w; g.stroke(); } },
    blob(c, t) { blob(0, 0, 50, .12, 9); g.save(); g.translate(7, 11); g.fillStyle = SH; g.fill(); g.restore(); g.fillStyle = c; g.fill(); circ(-13, -15, 9, "#FFF"); g.beginPath(); g.arc(4, 6, 27, .4, 2); g.strokeStyle = "rgba(190,120,60,.35)"; g.lineWidth = 6; g.stroke(); },
    olive(c, t) { solid(() => { g.beginPath(); g.ellipse(0, 0, 23, 20, 0, 0, TAU); }, c, t, 7); circ(0, 0, 9, mixc(c, -.5)); g.beginPath(); g.ellipse(-9, -10, 6, 3, -.6, 0, TAU); g.fillStyle = "rgba(255,255,255,.6)"; g.fill(); },
    none() {},
  };
  // how many of each, how big, and whether they gather in one spot (0) or scatter over the plate (1)
  const N = { coin: [7, 1, .25], ring: [6, 1, .5], ringlet: [16, 1, .9], tomato: [5, 1, .2], chunk: [8, 1, .4], cube: [9, 1, .6], strip: [8, 1, .4], stick: [10, 1, .25], leaf: [7, 1, .3], herb: [11, 1, .95],
    floret: [6, 1.15, .3], mushroom: [8, 1, .5], pea: [26, .9, .9], bean: [26, 1, .7], lentil: [60, 1, .9], corn: [30, 1, .7], shred: [26, .9, .3], chilli: [9, 1, .9], avocado: [2, 1.1, 0], wedge: [2, 1.1, 0], slice: [3, 1.1, .1],
    banana: [7, 1, .1], berry: [10, 1, .3], nut: [15, 1, .7], seed: [26, 1, .7], sesame: [60, 1, 1], pepper: [50, 1, 1], egg: [2, 1.15, .1], prawn: [6, 1.2, .6], fillet: [1, 1.25, 0], crumb: [34, 1, .9], dollop: [1, 1.15, 0], swirl: [1, 1, 0], drizzle: [1, 1.1, 0], blob: [5, 1, .7], olive: [8, 1, .6], none: [0, 1, 0] };
  const OVER = new Set(["herb", "ringlet", "sesame", "pepper", "seed", "chilli", "nut", "swirl", "drizzle"]);

  function base(kind, c, cx, cy, F) {
    const fillDisc = (col, w = .02) => { blob(cx, cy, F, w, 18); g.fillStyle = col; g.fill(); };
    const mottled = (n, lo, hi, a, rmin, rmax) => { for (let i = 0; i < n; i++) { const [x, y] = inDisc(cx, cy, F * .95); g.globalAlpha = a; blob(x, y, R(rmin, rmax), .2, 8); g.fillStyle = mixc(c, R(lo, hi)); g.fill(); } g.globalAlpha = 1; };
    const grains = (n, len, w) => { g.lineCap = "round"; fillDisc(mixc(c, -.12)); for (let i = 0; i < n; i++) { const [x, y] = inDisc(cx, cy, F * .985), a = R(TAU), dx = Math.cos(a) * len, dy = Math.sin(a) * len; g.lineWidth = w; g.beginPath(); g.moveTo(x - dx + 2.5, y - dy + 4); g.lineTo(x + dx + 2.5, y + dy + 4); g.strokeStyle = "rgba(90,40,20,.22)"; g.stroke(); g.beginPath(); g.moveTo(x - dx, y - dy); g.lineTo(x + dx, y + dy); g.strokeStyle = mixc(c, R(-.07, .4)); g.stroke(); } };
    const strands = (n, w) => { g.lineCap = "round"; fillDisc(mixc(c, -.3)); for (let i = 0; i < n; i++) { const [x, y] = inDisc(cx, cy, F * .74), a = R(TAU), r = R(46, 140), st = R(TAU), ln = R(1.4, 3.6); for (const [o, col, k] of [[5, "rgba(80,30,10,.35)", w], [0, mixc(c, R(-.1, .2)), w], [-2.5, mixc(c, .55), w * .25]]) { g.beginPath(); g.ellipse(x + o * .6, y + o, r, r * R.e, a, st, st + ln); g.strokeStyle = col; g.lineWidth = k; g.stroke(); } } };
    R.e = .72;
    const pool = () => { g.save(); g.lineWidth = 26; g.strokeStyle = mixc(c, -.22); g.globalAlpha = .45; g.beginPath(); g.arc(cx, cy, F - 6, 0, TAU); g.stroke(); g.restore(); };
    const glints = (n) => { for (let i = 0; i < n; i++) { const [x, y] = inDisc(cx, cy, F * .85), r = R(4, 15); circ(x, y, r, mixc(c, .16)); g.beginPath(); g.arc(x, y, r * .7, 3.4, 4.8); g.strokeStyle = "rgba(255,255,255,.65)"; g.lineWidth = 2.5; g.stroke(); } };
    const disc = (x, y, r, spots) => { solid(() => blob(x, y, r, .025, 14), mixc(c, -.14), 0, 14); blob(x - 4, y - 6, r * .95, .025, 14); g.fillStyle = mixc(c, .12); g.fill(); for (let i = 0; i < spots; i++) { const [a, b] = inDisc(x, y, r * .82); g.globalAlpha = R(.25, .7); blob(a, b, R(6, 22), .3, 7); g.fillStyle = mixc(c, -.5); g.fill(); g.globalAlpha = 1; } };
    switch (kind) {
      case "curry": case "sauce": fillDisc(c); pool(); mottled(46, -.2, .14, .5, 16, 60); glints(34); break;
      case "soup": case "lassi": case "yogurt": fillDisc(c); pool(); mottled(9, -.04, .22, .4, 50, 120); g.lineCap = "round"; for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(cx, cy, F * (.3 + i * .17), R(TAU), R(TAU)); g.strokeStyle = mixc(c, .35); g.globalAlpha = .5; g.lineWidth = 9; g.stroke(); g.globalAlpha = 1; } kind === "soup" && glints(22); break;
      case "grain": grains(1500, 10, 8); break;
      case "rice": grains(1900, 13, 7.5); break;
      case "noodles": case "pasta": strands(kind === "pasta" ? 150 : 190, kind === "pasta" ? 17 : 11); break;
      case "porridge": case "risotto": case "mash": case "scramble": fillDisc(mixc(c, -.1)); pool(); for (let i = 0; i < (kind === "mash" ? 110 : 330); i++) { const [x, y] = inDisc(cx, cy, F * .95), r = kind === "porridge" ? R(13, 25) : R(14, 30); blob(x + 3, y + 5, r, .16, 7); g.fillStyle = "rgba(100,50,20,.13)"; g.fill(); blob(x, y, r, .16, 7); g.fillStyle = mixc(c, R(-.06, .28)); g.fill(); } break;
      case "salad": for (let i = 0; i < 46; i++) { const [x, y] = inDisc(cx, cy, F * .84), a = R(TAU); at(x, y, a, R(1, 1.7), () => G.leaf(mixhex(["#6FAF3D", "#8CC152", "#4C8F35", "#A5CF5F"][i % 4]), a)); } break;
      case "shredded": fillDisc(mixc(c, -.18)); for (let i = 0; i < 330; i++) { const [x, y] = inDisc(cx, cy, F * .9), a = R(TAU); at(x, y, a, R(.8, 1.4), () => G.shred(c, a)); } break;
      case "hash": case "traybake": case "bake": case "mince": if (kind !== "traybake") { fillDisc(mixc(c, -.25)); pool(); } if (kind === "bake") { fillDisc(c); mottled(40, -.25, .2, .6, 18, 60); glints(26); } else for (let i = 0; i < (kind === "mince" ? 300 : 70); i++) { const [x, y] = inDisc(cx, cy, F * .88), a = R(TAU); at(x, y, a, R(.8, 1.15), () => (kind === "mince" ? G.crumb : G.chunk)(c, a)); } break;
      case "omelette": solid(() => { g.beginPath(); g.ellipse(cx, cy + 20, F * .94, F * .66, -.35, 0, TAU); }, mixc(c, -.2), 0, 16); g.beginPath(); g.ellipse(cx - 6, cy + 8, F * .9, F * .6, -.35, 0, TAU); g.fillStyle = mixc(c, .12); g.fill(); g.save(); g.clip(); mottled(60, -.45, .25, .4, 10, 44); g.restore(); g.beginPath(); g.ellipse(cx - 6, cy + 8, F * .8, F * .44, -.35, 3.5, 5.6); g.strokeStyle = "rgba(255,255,255,.5)"; g.lineWidth = 10; g.lineCap = "round"; g.stroke(); break;
      case "flatbread": disc(cx + 70, cy + 70, F * .66, 26); disc(cx - 66, cy - 40, F * .7, 30); break;
      case "toast": for (const [x, y, a] of [[cx + 88, cy + 62, .3], [cx - 78, cy - 54, -.18]]) at(x, y, a, 1, () => { const p = () => { g.beginPath(); g.moveTo(-138, 130); g.lineTo(-134, -60); g.bezierCurveTo(-176, -150, -60, -158, 0, -142); g.bezierCurveTo(60, -158, 176, -150, 134, -60); g.lineTo(138, 130); g.quadraticCurveTo(0, 148, -138, 130); g.closePath(); }; solid(p, mixc(c, -.32), a, 17); g.save(); g.scale(.89, .89); p(); g.fillStyle = mixc(c, .3); g.fill(); g.clip(); for (let i = 0; i < 90; i++) { const [q, w] = inDisc(0, 0, 160); g.globalAlpha = .4; circ(q, w, R(4, 17), mixc(c, R(-.3, .5))); } g.globalAlpha = 1; g.restore(); }); break;
      case "tacos": for (const [i, x] of [[0, -150], [1, 0], [2, 150]]) at(cx + x, cy + (i % 2 ? -16 : 18), .12, 1, () => { solid(() => { g.beginPath(); g.ellipse(0, 0, 78, 205, 0, 0, TAU); }, mixc(c, -.12), .12, 16); g.beginPath(); g.ellipse(0, 0, 47, 180, 0, 0, TAU); g.fillStyle = "#5B2A1D"; g.fill(); for (let k = 0; k < 10; k++) { g.globalAlpha = .45; circ((k % 2 ? 1 : -1) * R(55, 68), R(-150, 150), R(5, 11), mixc(c, -.5)); } g.globalAlpha = 1; for (let k = 0; k < 26; k++) at(R(-30, 30), R(-160, 160), R(TAU), .9, () => G.shred("#8CC152", 0)); }); break;
      case "jacket": for (const [x, a] of [[-105, .12], [112, -.1]]) at(cx + x, cy, a, 1, () => { solid(() => { g.beginPath(); g.ellipse(0, 0, 112, 205, 0, 0, TAU); }, mixc(c, -.35), a, 17); g.beginPath(); g.ellipse(-3, -4, 98, 190, 0, 0, TAU); g.fillStyle = mixc(c, .5); g.fill(); g.save(); g.clip(); for (let i = 0; i < 80; i++) { const [q, w] = [R(-90, 90), R(-190, 190)]; g.globalAlpha = .5; circ(q, w, R(6, 18), mixc(c, R(.2, .75))); } g.restore(); g.globalAlpha = 1; }); break;
      case "scatter": break;
      default: fillDisc(c);
    }
  }
  const mixhex = (h) => h;

  function vessel(kind, rim, cx, cy) {
    const shade = (r, a, b) => { const q = g.createRadialGradient(cx - r * .4, cy - r * .5, r * .1, cx, cy, r); q.addColorStop(0, a); q.addColorStop(1, b); return q; };
    const cast = (p) => { g.save(); g.translate(40, 56); p(); g.fillStyle = "rgba(110,8,52,.30)"; g.fill(); g.restore(); };
    const round = (r) => () => { g.beginPath(); g.arc(cx, cy, r, 0, TAU); };
    if (kind === "karahi") {
      const ears = () => { for (const q of [-1, 1]) { g.beginPath(); g.roundRect(cx + q * 385 - 52, cy - 78, 104, 156, 46); g.roundRect(cx + q * 396 - 24, cy - 44, 48, 88, 22); g.fill("evenodd"); } };
      g.save(); g.translate(40, 56); g.fillStyle = "rgba(110,8,52,.30)"; ears(); round(372)(); g.fill(); g.restore();
      g.fillStyle = "#8C949C"; ears(); g.save(); g.translate(-3, -5); g.fillStyle = "#C3CAD0"; ears(); g.restore();
      circ(cx, cy, 372, "#8A929B"); circ(cx - 3, cy - 4, 366, shade(366, "#F4F7F9", "#AEB7BF")); circ(cx, cy, 336, "#6F7780"); circ(cx, cy, 331, shade(330, "#565E67", "#8B949D")); return 318;
    }
    if (kind === "tin") {
      cast(round(392)); circ(cx, cy, 392, "#8A929B"); circ(cx - 3, cy - 4, 387, shade(387, "#FFFFFF", "#B4BDC5")); g.lineWidth = 3; g.strokeStyle = "rgba(70,80,95,.35)"; for (const r of [372, 360]) { round(r)(); g.stroke(); }
      circ(cx, cy, 350, "#7C858E"); circ(cx, cy, 345, shade(345, "#6B747D", "#A3ACB4")); return 334;
    }
    if (kind === "bowl") {
      cast(round(378)); circ(cx, cy, 378, mixc(rim, -.25)); circ(cx - 3, cy - 4, 373, rim); g.lineWidth = 10; g.strokeStyle = mixc(rim, .35); round(360)(); g.stroke(); circ(cx, cy, 340, mixc(rim, -.4)); circ(cx + 3, cy + 5, 334, mixc(rim, .12)); return 322;
    }
    cast(round(412)); circ(cx, cy, 412, mixc(rim, -.15)); circ(cx - 2, cy - 3, 409, rim); circ(cx, cy, 394, shade(394, "#FFFFFF", "#EDEAF0")); g.save(); g.globalAlpha = .9; g.setLineDash([2, 22]); g.lineCap = "round"; g.lineWidth = 9; g.strokeStyle = rim; round(366)(); g.stroke(); g.restore();
    circ(cx + 2, cy + 4, 330, "rgba(90,60,110,.16)"); circ(cx, cy, 327, shade(327, "#F3EFF4", "#FFFFFF")); return kind === "flat" ? 327 : 300;
  }

  return function paint(spec) {
    const [v, b, col, shown, , rim] = spec.split("|"), cx = 478, cy = 470, heap = v === "heap"; // heap: loose food, no plate
    const F = heap ? 400 : vessel(v, rim || "#1C3FAA", cx, cy);
    const loose = ["omelette", "flatbread", "toast", "tacos", "jacket", "scatter", "traybake"].includes(b);
    g.save(); g.beginPath(); g.arc(cx, cy, loose ? F * 1.16 : F, 0, TAU); g.clip();
    base(b, col, cx, cy, F);
    const items = (shown ? shown.split(",") : []).map((x) => x.split(":")).filter(([k]) => G[k] && k !== "none");
    items.sort((p, q) => OVER.has(p[0]) - OVER.has(q[0]));
    const big = items.filter(([k]) => !OVER.has(k)).length || 1, turn = R(TAU);
    let bi = 0;
    const placed = [];
    for (const [k, c] of items) {
      const [n0, s0, spread0] = N[k], n = heap ? Math.min(n0, k === "egg" ? 2 : k === "sesame" || k === "lentil" ? 40 : 11) : n0, size = heap ? s0 * ({ egg: 1.5, fillet: 2, blob: 2, avocado: 2.6, pea: 2.6, corn: 2.8, bean: 2.3, seed: 2.8, nut: 2.6, herb: 2.6, ringlet: 2.8, sesame: 2.4, lentil: 2.6, crumb: 2.4, chilli: 2.6, olive: 2.4, shred: 2.7, berry: 2.2 }[k] || 1.95) * 1.3 : s0, spread = heap ? .7 : spread0, over = OVER.has(k), a = turn + (over ? R(TAU) : bi++ / big * TAU), d = big === 1 && !over ? .12 : .5;
      const ox = cx + Math.cos(a) * F * d, oy = cy + Math.sin(a) * F * d, reach = F * (.3 + .58 * spread);
      if (k === "swirl" || k === "drizzle") { at(cx, cy, R(TAU), 1, () => G[k](c, 0)); continue; }
      for (let i = 0; i < n; i++) {
        let x, y, tries = 0; const gap = (heap ? 1.25 : 1) * (over || n > 20 ? 14 : 46) * size * (k === "egg" ? 2.4 : 1);
        do { [x, y] = spread > .6 ? inDisc(cx, cy, F * .84) : inDisc(ox, oy, reach); } while ((Math.hypot(x - cx, y - cy) > F * .86 || placed.some((p) => p[2] === k && Math.hypot(p[0] - x, p[1] - y) < gap)) && ++tries < 24);
        if (tries >= 24 && n > 3) continue;
        placed.push([x, y, k]);
        const r = k === "egg" || k === "floret" || k === "mushroom" ? R(-.5, .5) : R(TAU);
        at(x, y, r, size * R(.9, 1.12), () => G[k](c, r));
      }
    }
    g.restore();
    if (heap) return;
    g.lineCap = "round"; g.strokeStyle = "rgba(255,255,255,.75)"; g.lineWidth = 9; g.beginPath(); g.arc(cx, cy, v === "bowl" ? 366 : v === "karahi" ? 352 : 380, 3.55, 4.35); g.stroke();
  };
}
const plateSeed = (t) => { let h = 2166136261; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); return h >>> 0; };
const plateCache = (window.__dabbaPlates ??= new Map());
function paintPlate(cv, onlyKnown) {
  const spec = cv.dataset.plate, px = Math.min(1100, Math.round((cv.clientWidth || 300) * Math.min(2, window.devicePixelRatio || 1))), key = spec + "@" + px;
  if (!px || cv.dataset.done === key) return;
  let art = plateCache.get(key);
  if (!art && onlyKnown) return;
  if (!art) { art = document.createElement("canvas"); art.width = art.height = px; const g = art.getContext("2d"); g.scale(px / 1000, px / 1000); painter(g, plateSeed(spec))(spec); if (plateCache.size > 160) plateCache.clear(); plateCache.set(key, art); }
  cv.width = cv.height = px; cv.getContext("2d").drawImage(art, 0, 0); cv.dataset.done = key;
}
