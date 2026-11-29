// The large saloon's gate pictures (docs/systems/119 K1): the body drawn through the photographs' own cameras (a
// perspective camera fitted to marks read off each photograph) and square on from the front, the side, the rear and
// above for the line drawing. tools/ref/kremlin_gate.py lays the pictures over the photographs and the drawing.
//   npx tsx tools/ref/kremlin_gate.ts <out dir> [fit] [form] [stock] [trim=tsar|olympic] [report]
// fit: fit the cameras again from the marks and print them; form: continuous shading (to judge the surfaces);
// stock: the car as the game builds it (its stock parts on); the drawing code is the N33 gate's (tools/ref/n33_gate.ts)
import { mkdirSync, writeFileSync } from 'node:fs';
import { deflateSync } from 'node:zlib';
import { Build, KINDS, type Mesh, type MeshLine } from '../../render/car/mesh';
import { emitShellFine } from '../../render/car/n33/emit';
import { p959Lines } from '../../render/car/p959/lines';
import { wheel } from '../../render/car/p959/parts';
import { edgeUse, type Shell959 } from '../../render/car/p959/shell';
import { measure } from '../../render/car/p959/check';
import { buildS180Shell, s180Model, DIM } from '../../render/car/s180';
import { makeAtlas, autoAtlasUV } from '../../render/live/style';

type V3d = [number, number, number];
const out = process.argv[2] ?? '.', FORM = process.argv.includes('form'), STOCK = process.argv.includes('stock'); mkdirSync(out, { recursive: true });
function png(path: string, w: number, h: number, rgb: Uint8Array) { const raw = Buffer.alloc((w * 3 + 1) * h); for (let y = 0; y < h; y++) rgb.subarray(y * w * 3, (y + 1) * w * 3).forEach((v, i) => { raw[y * (w * 3 + 1) + 1 + i] = v; });
  const crcT = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; }), crc = (b: Buffer) => { let c = 0xffffffff; for (const v of b) c = crcT[(c ^ v) & 255]! ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  const chunk = (t: string, d: Buffer) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]), cr = Buffer.alloc(4); cr.writeUInt32BE(crc(td)); return Buffer.concat([l, td, cr]); };
  const hd = Buffer.alloc(13); hd.writeUInt32BE(w, 0); hd.writeUInt32BE(h, 4); hd[8] = 8; hd[9] = 2; writeFileSync(path, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))])); }
const dot = (a: V3d, b: V3d) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], crs = (a: V3d, b: V3d): V3d => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], un = (a: V3d): V3d => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };


// ---- the model: the shell with its stock glass and four wheels of the real size
let S: Shell959, M: Mesh, NN: Float32Array, shellTris: number, FINE = { triangles: 0, slivers: 0, divided: 0 };
const TRIM = process.argv.includes('trim=tsar') ? 'tsar' as const : 'olympic' as const, OFF = process.argv.includes('nobumper');
if (STOCK) { const m = s180Model({ glass: 'stock', trim: TRIM, paint: TRIM === 'tsar' ? '#e9e6dc' : '#b9bdc3', ...(OFF ? { bumperF: false, bumperR: false } : {}) }); S = m.shell; M = m.mesh; NN = m.normals; shellTris = m.shellTris;
  console.log(`stock ${TRIM}: ${M.n} triangles: shell ${m.shellTris}, inner body ${m.innerTris}, parts and wheels ${m.partTris}`); }
else { S = buildS180Shell({ glass: 'stock' }); const b = new Build(), nn: number[] = [];
  FINE = emitShellFine(b, S, '#b9bdc3', nn, (panel, t, deg) => console.log(`   thin ${panel} ${deg.toFixed(1)} deg: ${t.map(p => p.map(Math.round).join(' ')).join(' | ')}`));
  for (const s of [1, -1]) for (const [x, tr, front] of [[DIM.axleF, DIM.trackF, true], [DIM.axleR, DIM.trackR, false]] as const)
    wheel(b, { name: 'hub', o: [x, s * (tr / 2 + 107.5), DIM.hubZ], tyreR: DIM.tyreR, rimR: DIM.rimR, width: 215, archR: DIM.archR, front }, 'n5', true);
  M = b.mesh(DIM.length); NN = new Float32Array(nn); shellTris = nn.length / 9; M.lines = p959Lines(S, false) as MeshLine[]; }
// the atlas coordinates as the game lays them (render/live/gpu.ts styleUp): a mesh's own where it has them, the grilles' found ones elsewhere
const AUTO = autoAtlasUV(M.pos, M.kind, M.n), UV0 = M.uv && M.uv.length === M.n * 9 ? M.uv : null, UV = UV0 && AUTO ? AUTO.map((v, i) => UV0[i - i % 9 + 2]! > 0 ? UV0[i]! : v) : UV0 ?? AUTO, ATLAS = makeAtlas(2048), KIND_LENS = KINDS.indexOf('lens');
const KIND_CHROME = KINDS.indexOf('chrome'), CLEAR = (t: number) => M.kind[t] === KINDS.indexOf('glass') && /Lens$/.test(M.names?.[M.part[t]!] ?? '');
// the parts' corners' normals as the game finds them (render/live/gpu.ts smoothNormals): averaged over the faces of the same part that meet there within 40 degrees
const SMOOTH = (() => { const S = new Float32Array(M.n * 9), at = new Map<string, number[]>(), fn = (t: number): V3d => { const q = [0, 1, 2].map(k => [M.pos[t * 9 + k * 3]!, M.pos[t * 9 + k * 3 + 1]!, M.pos[t * 9 + k * 3 + 2]!] as V3d); return un(crs([q[1]![0] - q[0]![0], q[1]![1] - q[0]![1], q[1]![2] - q[0]![2]], [q[2]![0] - q[0]![0], q[2]![1] - q[0]![1], q[2]![2] - q[0]![2]])); }, FN: V3d[] = [];
  for (let t = 0; t < M.n; t++) { FN.push(fn(t)); if (M.kind[t] !== KIND_CHROME) continue; for (let k = 0; k < 3; k++) { const key = `${Math.round(M.pos[t * 9 + k * 3]! * 2)},${Math.round(M.pos[t * 9 + k * 3 + 1]! * 2)},${Math.round(M.pos[t * 9 + k * 3 + 2]! * 2)},${M.part[t]}`, l = at.get(key); if (l) l.push(t); else at.set(key, [t]); S.set(FN[t]!, t * 9 + k * 3); } }
  for (const l of at.values()) for (const t of l) { let n: V3d = [0, 0, 0]; for (const u of l) if (dot(FN[t]!, FN[u]!) > -0.3) n = [n[0] + FN[u]![0], n[1] + FN[u]![1], n[2] + FN[u]![2]]; n = un(n); for (let k = 0; k < 3; k++) { const key = `${Math.round(M.pos[t * 9 + k * 3]! * 2)},${Math.round(M.pos[t * 9 + k * 3 + 1]! * 2)},${Math.round(M.pos[t * 9 + k * 3 + 2]! * 2)},${M.part[t]}`; if (at.get(key) === l) S.set(n, t * 9 + k * 3); } }
  return S; })();
/** the game's chrome (render/live/renderer.ts chromeBall; its corners rounded as render/live/gpu.ts smoothNormals does):
 *  the mirrored ray's height picks a band of neutral silver: a light grey sky, the horizon's white glare, a black band,
 *  the dark then mid-grey ground; the sun a white star; a dark base smokes it. Without the game's sweep over flat faces */
function chromeBall(base: V3d, n: V3d, v: V3d, l: V3d): V3d { const d = dot(n, v), r: V3d = [2 * d * n[0] - v[0], 2 * d * n[1] - v[1], 2 * d * n[2] - v[2]], z = r[2] * 0.85 - 0.14, mx = Math.max(1e-3, base[0], base[1], base[2]), lm = (0.3 * base[0] + 0.59 * base[1] + 0.11 * base[2]) / 255;
  const sm = 0.3 + 0.7 * Math.min(1, Math.max(0, (lm - 0.12) / 0.43)), tint = base.map(c => (1 + (c / mx - 1) * 0.25) * sm);
  let c: V3d = z > 0.42 ? [0.66, 0.69, 0.74] : z > 0.13 ? [0.84, 0.86, 0.90] : z > -0.01 ? [1, 1, 1] : z > -0.36 ? [0.02, 0.022, 0.028] : z > -0.62 ? [0.24, 0.24, 0.25] : [0.52, 0.51, 0.50]; const rl = dot(r, l); if (rl > 0.985) c = [1, 1, 1]; else if (rl > 0.93) c = [c[0] + (1 - c[0]) * 0.35, c[1] + (1 - c[1]) * 0.35, c[2] + (1 - c[2]) * 0.35];
  return [Math.min(255, 255 * c[0] * tint[0]!), Math.min(255, 255 * c[1] * tint[1]!), Math.min(255, 255 * c[2] * tint[2]!)]; }
const KIND_PAINT = KINDS.indexOf('paint'), KIND_GLASS = KINDS.indexOf('glass'), KIND_TYRE = KINDS.indexOf('tyre'), BG = [206, 202, 192];

// ---- cameras. A photograph's: the eye, the way it looks (yaw from the car's axis, pitch down, roll), the focal
//      length in the photograph's pixels. The car's visible side is -y in a photograph with its nose on the left.
interface Cam { w: number; h: number; pr: (p: V3d) => V3d; fwd: V3d; /** a perspective camera's eye (the chrome's mirror needs the way to it) */ eye?: V3d }
interface Shot { name: string; w: number; h: number; p: number[]; marks: [V3d, [number, number]][]; /** taken from behind the car */ rear?: boolean }
const persp = (w: number, h: number, q: number[], k = 1): Cam => { const [ex, ey, ez, yaw, pitch, roll, lf] = q as [number, number, number, number, number, number, number], f = Math.exp(lf) * k;
  const fwd: V3d = [Math.cos(pitch) * Math.cos(yaw), Math.cos(pitch) * Math.sin(yaw), -Math.sin(pitch)], r0 = un(crs(fwd, [0, 0, 1])), u0 = crs(r0, fwd), cr = Math.cos(roll), sr = Math.sin(roll);
  const right: V3d = [r0[0] * cr + u0[0] * sr, r0[1] * cr + u0[1] * sr, r0[2] * cr + u0[2] * sr], up: V3d = [u0[0] * cr - r0[0] * sr, u0[1] * cr - r0[1] * sr, u0[2] * cr - r0[2] * sr];
  return { w: w * k, h: h * k, fwd, eye: [ex, ey, ez], pr: p => { const d: V3d = [p[0] - ex, p[1] - ey, p[2] - ez], z = Math.max(1, dot(d, fwd)); return [w * k / 2 + f * dot(d, right) / z, h * k / 2 - f * dot(d, up) / z, z]; } }; };
/** square on: the blueprint's views at k pixels a millimetre */
const ortho = (w: number, h: number, fwd: V3d, at: V3d, k: number): Cam => { const right = un(crs(fwd, [0, 0, 1])), up = crs(right, fwd); return { w, h, fwd, pr: p => { const d: V3d = [p[0] - at[0], p[1] - at[1], p[2] - at[2]]; return [w / 2 + dot(d, right) * k, h / 2 - dot(d, up) * k, dot(d, fwd) + 1e5]; } }; };
// the marks: a point of the car and where the photograph shows it (the photograph's pixels)
const marks = (s: number, m: [V3d, [number, number]][]): [V3d, [number, number]][] => m.map(([p, q]) => [[p[0], p[1] * s, p[2]], q]);
const wheelMarks = (x: number, y: number, r: number, m: { top?: [number, number]; bottom?: [number, number]; front?: [number, number]; rear?: [number, number] }): [V3d, [number, number]][] =>
  [[[x, y, DIM.hubZ + r], m.top], [[x, y, DIM.hubZ - r], m.bottom], [[x - r, y, DIM.hubZ], m.front], [[x + r, y, DIM.hubZ], m.rear]].filter(e => e[1]) as [V3d, [number, number]][];
// the marks' places on the car (mm): the hubs' caps and the tyres' feet on the visible side, the glass's corners, the badges
const HUB_Y = 850, FOOT_Y = 872, hubF: V3d = [DIM.axleF, HUB_Y, DIM.hubZ], hubR: V3d = [DIM.axleR, HUB_Y, DIM.hubZ], footF: V3d = [DIM.axleF, FOOT_Y, 0], footR: V3d = [DIM.axleR, FOOT_Y, 0];
const SHOTS: Shot[] = [
  // the silver car from the front (its right flank): hubs, tyres' feet, the screen's corners, the grille's emblem
  { name: 'front_silver', w: 1024, h: 768, p: [-14771.3, 9585.5, 1518.8, -0.5176, 0.0206, 0.0207, 8.4897], marks: marks(1, [[hubF, [477, 603]], [hubR, [143, 567]], [footF, [473, 690]], [footR, [140, 628]],
    [[2078, 545, 1392], [390, 317]], [[2078, -545, 1392], [640, 320]], [[1345, 700, 1010], [437, 417]], [[2494, 598, 1412], [317, 307]], [[110, 0, 690], [777, 522]]]) },
  // the white car from behind (its right flank): hubs, tyres' feet, the back window's corners, the lid's badge
  { name: 'rear_white', w: 1000, h: 750, rear: true, p: [11919.8, 9113.8, 775.3, -2.3576, 0.0028, 0.0021, 7.9044], marks: marks(1, [[hubR, [502, 473]], [hubF, [898, 455]], [footR, [500, 543]], [footF, [897, 520]],
    [[3560, 600, 1368], [470, 235]], [[3560, -600, 1368], [293, 235]], [[4195, 683, 1102], [377, 295]], [[4195, -683, 1102], [180, 295]], [[2494, 598, 1412], [623, 230]], [[4740, 0, 985], [170, 317]], [[2490, 808, 1000], [670, 317]], [[3600, 800, 1014], [500, 308]], [[1375, 800, 984], [817, 335]]]) },
  // the pearl car (the formal trim) from the front, close and wide (its left flank): hubs, tyres' feet, the screen's corners, the belt at the pillars, the emblem
  { name: 'front_pearl', w: 1024, h: 768, p: [-2109.2, -3019.0, 933.7, 0.6709, 0.0822, 0.0146, 7.1491], marks: marks(-1, [[hubF, [547, 475]], [hubR, [919, 420]], [footR, [919, 480]],
    [[2078, 545, 1392], [690, 162]], [[2078, -545, 1392], [465, 170]], [[2490, 808, 1000], [802, 262]], [[1375, 800, 984], [655, 275]], [[2494, 598, 1412], [770, 165]], [[110, 0, 690], [162, 365]]]) },
  // the dark car (the formal trim) from behind (its left flank): hubs, tyres' feet, the belt at the rear door glass's point, the back window's corners, the lid's badge, the plate, the exhausts' tips
  { name: 'rear_dark', w: 1000, h: 750, rear: true, p: [8767.8, -2870.4, 648.4, 2.6496, -0.0361, -0.0550, 7.4419], marks: marks(-1, [[hubR, [302.3, 549.8]], [hubF, [82.3, 531.2]], [footR, [308.8, 655.4]], [footF, [83.6, 599.8]], 
    [[3600, 800, 1014], [311.3, 326.8]], [[4195, 683, 1102], [430, 292]], [[4195, -683, 1102], [780, 280]], [[3560, 600, 1368], [360.5, 229.8]], [[3560, -600, 1368], [650, 225]], [[4740, 0, 985], [723.3, 303.3]], [[4800, 0, 806], [726.7, 373.3]], [[4790, 600, 308], [546.7, 561.7]], [[4790, -600, 308], [900, 528.3]]]) },
];
if (process.argv.includes('fit')) for (const s of SHOTS) { if (process.argv.includes('fitrear') && !s.rear) continue; if (process.argv.includes('fitdark') && s.name !== 'rear_dark') continue; const err = (q: number[]) => { const c = persp(s.w, s.h, q); let e = 0; for (const [p, m] of s.marks) { const a = c.pr(p); e += (a[0] - m[0]) ** 2 + (a[1] - m[1]) ** 2; } return e; };
  // Nelder-Mead from a few starts round a guess (the eye ahead of the nose on the visible side, at head height)
  let best: number[] = [], be = Infinity; const side = s.marks[0]![0][1] < 0 ? -1 : 1;
  for (let st = 0; st < 40; st++) { const rnd = (a: number) => (Math.sin(st * 12.9898 + a * 78.233) * 43758.5453 % 1) * 2, e0: V3d = [(s.rear ? 8000 : -3000) + 1500 * rnd(1), side * (4500 + 1500 * rnd(2)), 1400 + 400 * rnd(3)], to: V3d = [1800 - e0[0], -e0[1], 600 - e0[2]], l = Math.hypot(...to);
    let x = [e0[0], e0[1], e0[2], Math.atan2(to[1], to[0]), -Math.asin(to[2] / l), 0, Math.log(s.w * (1 + 0.8 * rnd(4)))], sx: number[][] = [x, ...x.map((_, i) => x.map((v, j) => j === i ? v + (i < 3 ? 400 : 0.08) : v))];
    for (let it = 0; it < 4000; it++) { sx.sort((a, c) => err(a) - err(c)); const n = x.length, cen = x.map((_, j) => sx.slice(0, n).reduce((t, v) => t + v[j]!, 0) / n), w = sx[n]!, refl = cen.map((c, j) => 2 * c - w[j]!);
      if (err(refl) < err(sx[0]!)) { const ex = cen.map((c, j) => 3 * c - 2 * w[j]!); sx[n] = err(ex) < err(refl) ? ex : refl; } else if (err(refl) < err(sx[n - 1]!)) sx[n] = refl; else { const con = cen.map((c, j) => (c + w[j]!) / 2); if (err(con) < err(w)) sx[n] = con; else sx = sx.map((v, i) => i ? v.map((q, j) => (q + sx[0]![j]!) / 2) : v); } }
    x = sx[0]!; if (err(x) < be) { be = err(x); best = x; } }
  const c = persp(s.w, s.h, best); console.log(`${s.name}: p: [${best.map((v, i) => v.toFixed(i < 3 ? 1 : 4)).join(', ')}]  rms ${Math.sqrt(be / s.marks.length).toFixed(1)} px, focal ${Math.exp(best[6]!).toFixed(0)} px`);
  for (const [p, m] of s.marks) { const a = c.pr(p); console.log(`   ${p.map(v => Math.round(v)).join(' ')}: photo ${m.join(' ')}, model ${a[0].toFixed(0)} ${a[1].toFixed(0)}`); } s.p = best; }

// ---- the drawing: the game's manner in small (two tones, a dark line round the car and between its parts, the drawn
//      lines on top), at twice the size and halved
function draw(c: Cam, lines = true): Uint8Array { const SS = 2, w = Math.round(c.w), h = Math.round(c.h), W = w / SS | 0, H = h / SS | 0, fwd = c.fwd, right = un(crs(fwd, [0, 0, 1])), up = crs(right, fwd);
  const zb = new Float32Array(w * h).fill(Infinity), id = new Int16Array(w * h).fill(-1), img = new Float32Array(w * h * 3);
  const LK = [-0.5, 0.62, 0.5], light = un([right[0] * LK[0]! + up[0] * LK[1]! - fwd[0] * LK[2]!, right[1] * LK[0]! + up[1] * LK[1]! - fwd[1] * LK[2]!, right[2] * LK[0]! + up[2] * LK[1]! - fwd[2] * LK[2]!]);
  const clear: number[] = [];
  for (let t = 0; t < M.n; t++) { if (CLEAR(t)) { clear.push(t); continue; } const q = [0, 1, 2].map(k => [M.pos[t * 9 + k * 3]!, M.pos[t * 9 + k * 3 + 1]!, M.pos[t * 9 + k * 3 + 2]!] as V3d), sc = q.map(c.pr), fnm = un(crs([q[1]![0] - q[0]![0], q[1]![1] - q[0]![1], q[1]![2] - q[0]![2]], [q[2]![0] - q[0]![0], q[2]![1] - q[0]![1], q[2]![2] - q[0]![2]]));
    const [A, B, C] = sc as [V3d, V3d, V3d], den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]); if (Math.abs(den) < 1e-9) continue;
    const ff: V3d = dot(fnm, fwd) > 0 ? [-fnm[0], -fnm[1], -fnm[2]] : fnm, kind = M.kind[t]!, flip = dot(fnm, fwd) > 0 ? -1 : 1, ns = t < shellTris ? [0, 1, 2].map(k => [NN[t * 9 + k * 3]!, NN[t * 9 + k * 3 + 1]!, NN[t * 9 + k * 3 + 2]!] as V3d) : kind === KIND_CHROME ? [0, 1, 2].map(k => [SMOOTH[t * 9 + k * 3]! * flip, SMOOTH[t * 9 + k * 3 + 1]! * flip, SMOOTH[t * 9 + k * 3 + 2]! * flip] as V3d) : [ff, ff, ff], base: V3d = [M.col[t * 3]!, M.col[t * 3 + 1]!, M.col[t * 3 + 2]!];
    const x0 = Math.max(0, Math.floor(Math.min(A[0], B[0], C[0]))), x1 = Math.min(w - 1, Math.ceil(Math.max(A[0], B[0], C[0]))), y0 = Math.max(0, Math.floor(Math.min(A[1], B[1], C[1]))), y1 = Math.min(h - 1, Math.ceil(Math.max(A[1], B[1], C[1])));
    for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) { const X = px + 0.5, Y = py + 0.5, l0 = ((B[1] - C[1]) * (X - C[0]) + (C[0] - B[0]) * (Y - C[1])) / den, l1 = ((C[1] - A[1]) * (X - C[0]) + (A[0] - C[0]) * (Y - C[1])) / den, l2 = 1 - l0 - l1; if (l0 < -1e-5 || l1 < -1e-5 || l2 < -1e-5) continue;
      const d = 1 / (l0 / A[2] + l1 / B[2] + l2 / C[2]), zi = py * w + px; if (d >= zb[zi]!) continue; zb[zi] = d; id[zi] = M.part[t]!;
      const n = un([ns[0]![0] * l0 + ns[1]![0] * l1 + ns[2]![0] * l2, ns[0]![1] * l0 + ns[1]![1] * l1 + ns[2]![1] * l2, ns[0]![2] * l0 + ns[1]![2] * l1 + ns[2]![2] * l2]);
      const nl = dot(n, light), lit = FORM ? 0.15 + 0.85 * Math.max(0, nl) : Math.max(0, Math.min(1, (nl - 0.18) / 0.08));
      const sh: V3d = kind === KIND_GLASS ? [0.9, 0.95, 1] : FORM && kind === KIND_PAINT ? [0.35 + 0.65 * lit, 0.35 + 0.65 * lit, 0.37 + 0.63 * lit] : [0.56 + 0.44 * lit, 0.6 + 0.4 * lit, 0.68 + 0.32 * lit], g = kind === KIND_TYRE ? 0.9 : 1;
      // a picture from the style's atlas (the lamps' insides, the plates), as the game lays it: over the face's colour; a lens shows it unshaded
      let bc = base, own = false; if (UV && UV[t * 9 + 2]! > 0.5) { const u = UV[t * 9]! * l0 + UV[t * 9 + 3]! * l1 + UV[t * 9 + 6]! * l2, v = UV[t * 9 + 1]! * l0 + UV[t * 9 + 4]! * l1 + UV[t * 9 + 7]! * l2, ci = Math.round(UV[t * 9 + 2]!) - 1, R = ATLAS.rects.subarray(ci * 4, ci * 4 + 4);
        const fx = (R[0]! + (0.004 + (u - Math.floor(u)) * 0.992) * R[2]!) * ATLAS.S, fy = (R[1]! + (0.004 + (v - Math.floor(v)) * 0.992) * R[3]!) * ATLAS.S, ao = (Math.min(ATLAS.S - 1, Math.floor(fy)) * ATLAS.S + Math.min(ATLAS.S - 1, Math.floor(fx))) * 4, al = ATLAS.data[ao + 3]! / 255;
        bc = [base[0] * (1 - al) + ATLAS.data[ao]! * al, base[1] * (1 - al) + ATLAS.data[ao + 1]! * al, base[2] * (1 - al) + ATLAS.data[ao + 2]! * al]; own = al > 0.5 && kind === KIND_LENS; }
      if (kind === KIND_CHROME && !FORM) { const w0 = l0 / A[2] * d, w1 = l1 / B[2] * d, w2 = l2 / C[2] * d, P: V3d = [q[0]![0] * w0 + q[1]![0] * w1 + q[2]![0] * w2, q[0]![1] * w0 + q[1]![1] * w1 + q[2]![1] * w2, q[0]![2] * w0 + q[1]![2] * w1 + q[2]![2] * w2];
        const v = c.eye ? un([c.eye[0] - P[0], c.eye[1] - P[1], c.eye[2] - P[2]]) : [-fwd[0], -fwd[1], -fwd[2]] as V3d, cc = chromeBall(base, n, v, light); img[zi * 3] = cc[0]; img[zi * 3 + 1] = cc[1]; img[zi * 3 + 2] = cc[2]; continue; }
      for (let k = 0; k < 3; k++) img[zi * 3 + k] = own ? bc[k]! : Math.min(255, bc[k]! * sh[k]! * g); } }
  // a lamp's clear cover (glass in a part named ...Lens, as the game draws it see-through): a faint pale wash over what stands behind it, a white streak where it mirrors the light
  for (const t of clear) { const q = [0, 1, 2].map(k => [M.pos[t * 9 + k * 3]!, M.pos[t * 9 + k * 3 + 1]!, M.pos[t * 9 + k * 3 + 2]!] as V3d), sc = q.map(c.pr), fnm = un(crs([q[1]![0] - q[0]![0], q[1]![1] - q[0]![1], q[1]![2] - q[0]![2]], [q[2]![0] - q[0]![0], q[2]![1] - q[0]![1], q[2]![2] - q[0]![2]])); if (dot(fnm, fwd) > 0) continue;
    const [A, B, C] = sc as [V3d, V3d, V3d], den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]); if (Math.abs(den) < 1e-9) continue; const hl = dot(fnm, un([light[0] - fwd[0], light[1] - fwd[1], light[2] - fwd[2]])) > 0.93 ? 0.5 : 0.12;
    const x0 = Math.max(0, Math.floor(Math.min(A[0], B[0], C[0]))), x1 = Math.min(w - 1, Math.ceil(Math.max(A[0], B[0], C[0]))), y0 = Math.max(0, Math.floor(Math.min(A[1], B[1], C[1]))), y1 = Math.min(h - 1, Math.ceil(Math.max(A[1], B[1], C[1])));
    for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) { const X = px + 0.5, Y = py + 0.5, l0 = ((B[1] - C[1]) * (X - C[0]) + (C[0] - B[0]) * (Y - C[1])) / den, l1 = ((C[1] - A[1]) * (X - C[0]) + (A[0] - C[0]) * (Y - C[1])) / den, l2 = 1 - l0 - l1; if (l0 < -1e-5 || l1 < -1e-5 || l2 < -1e-5) continue;
      const d = 1 / (l0 / A[2] + l1 / B[2] + l2 / C[2]), zi = py * w + px; if (d >= zb[zi]!) continue; img[zi * 3] = img[zi * 3]! * (1 - hl) + 236 * hl; img[zi * 3 + 1] = img[zi * 3 + 1]! * (1 - hl) + 244 * hl; img[zi * 3 + 2] = img[zi * 3 + 2]! * (1 - hl) + 255 * hl; } }
  const ink = (zi: number, a = 1) => { for (let k = 0; k < 3; k++) img[zi * 3 + k] = img[zi * 3 + k]! * (1 - a) + 22 * a; };
  for (let i = 0; i < w * h; i++) if (!Number.isFinite(zb[i]!)) { img[i * 3] = BG[0]!; img[i * 3 + 1] = BG[1]!; img[i * 3 + 2] = BG[2]!; }
  const mark = new Uint8Array(w * h);
  for (let py = 2; py < h - 2; py++) for (let px = 2; px < w - 2; px++) { const zi = py * w + px, z = zb[zi]!; if (!Number.isFinite(z)) continue;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) { const zj = zi + dy * w + dx, z2 = zb[zj]!; if (!Number.isFinite(z2) || z2 - z > 90) mark[zi] = 2; else if (id[zj] !== id[zi] && z <= z2 && !mark[zi]) mark[zi] = 1; } }
  for (let py = 3; py < h - 3; py++) for (let px = 3; px < w - 3; px++) { let m = 0; for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const v = mark[(py + dy) * w + px + dx]!; if (v === 2 && dx * dx + dy * dy <= 5) m = 2; else if (v === 1 && Math.abs(dx) + Math.abs(dy) <= 1 && !m) m = 1; } if (m) ink(py * w + px); }
  const seg = (a: V3d, b2: V3d, wpx: number, tol: number) => { const A = c.pr(a), B = c.pr(b2), n = Math.max(1, Math.ceil(Math.hypot(B[0] - A[0], B[1] - A[1]) * 1.5));
    for (let i = 0; i <= n; i++) { const t = i / n, x = A[0] + (B[0] - A[0]) * t, yv = A[1] + (B[1] - A[1]) * t, d = A[2] + (B[2] - A[2]) * t, r = wpx / 2;
      for (let py = Math.floor(yv - r); py <= Math.ceil(yv + r); py++) for (let px = Math.floor(x - r); px <= Math.ceil(x + r); px++) { if (px < 0 || py < 0 || px >= w || py >= h || Math.hypot(px + 0.5 - x, py + 0.5 - yv) > r) continue; const zi = py * w + px; if (d > zb[zi]! + tol) continue; ink(zi); } } };
  if (lines && M.lines) for (const l of M.lines) { const n = l.pts.length; for (let q = 0; q + 1 < n || (l.closed && q < n); q++) seg(l.pts[q]! as V3d, l.pts[(q + 1) % n]! as V3d, 2.6 * (l.w ?? 1), 18); }
  const o2 = new Uint8Array(W * H * 3); for (let py = 0; py < H; py++) for (let px = 0; px < W; px++) for (let k = 0; k < 3; k++) { let s = 0; for (let dy = 0; dy < SS; dy++) for (let dx = 0; dx < SS; dx++) s += img[((py * SS + dy) * w + px * SS + dx) * 3 + k]!; o2[(py * W + px) * 3 + k] = s / (SS * SS); }
  return o2; }


const tagName = STOCK ? `stock_${TRIM}${OFF ? '_off' : ''}${FORM ? 'form' : ''}` : FORM ? 'form' : 'shell';
// close: a window of a photograph (its pixels) drawn four times the size, for one part's same-angle picture (tools/ref/kremlin_gate.py close)
const WINDOWS: Record<string, [string, number, number, number, number][]> = { front_silver: [['head', 450, 440, 700, 580], ['face', 430, 400, 1010, 740], ['grille', 640, 460, 900, 590], ['bumper', 530, 570, 830, 670]], front_pearl: [['head', 250, 280, 500, 420], ['face', 0, 240, 520, 640], ['grille', 80, 280, 340, 440], ['bumper', 180, 430, 480, 560]], rear_white: [['tail', 200, 310, 380, 410], ['rear', 20, 240, 560, 600]], rear_dark: [['tail', 410, 310, 640, 430], ['rear', 280, 190, 960, 640]] };
if (process.argv.includes('close')) { for (const s of SHOTS) for (const [nm, x0, y0, x1, y1] of WINDOWS[s.name] ?? []) { const c0 = persp(s.w, s.h, s.p, 1), Z = x1 - x0 > 300 ? 4 : 8, c: Cam = { ...c0, w: (x1 - x0) * Z, h: (y1 - y0) * Z, pr: p => { const a = c0.pr(p); return [(a[0] - x0) * Z, (a[1] - y0) * Z, a[2]]; } };
    png(`${out}/${tagName}_${s.name}_${nm}.png`, (x1 - x0) * Z / 2, (y1 - y0) * Z / 2, draw(c)); } process.exit(0); }
for (const s of SHOTS) { const k = 2 * Math.min(1, 1300 / s.w), c = persp(s.w, s.h, s.p, k); png(`${out}/${tagName}_${s.name}.png`, Math.round(c.w) / 2 | 0, Math.round(c.h) / 2 | 0, draw(c)); }
// square on, for the line drawing (9.34 mm a pixel there; here four times that size, drawn at eight times and halved):
// the picture's centre on the car's middle (x 2420, z 700) for the side and the plan, on the centre line for the ends
const KO = 8 / 9.34;
png(`${out}/${tagName}_side.png`, 2200, 720, draw(ortho(4400, 1440, [0, 1, 0], [2420, 0, 700], KO)));
png(`${out}/${tagName}_front.png`, 900, 720, draw(ortho(1800, 1440, [1, 0, 0], [0, 0, 700], KO)));
png(`${out}/${tagName}_rear.png`, 900, 720, draw(ortho(1800, 1440, [-1, 0, 0], [0, 0, 700], KO)));
png(`${out}/${tagName}_plan.png`, 900, 2200, draw(ortho(1800, 4400, [0.0001, 0, -1], [2420, 0, 700], KO)));

const use = [...edgeUse(S.F).values()], tris = (f: (t: (typeof S.tag)[number]) => boolean) => S.F.reduce((s, f2, k) => s + (f(S.tag[k]!) ? f2.length - 2 : 0), 0);
console.log(`drawn mesh: ${FINE.triangles} shell triangles (${FINE.divided} edges divided), thin painted triangles ${FINE.slivers}`);
console.log(`cage: ${S.cage.P.length} points, ${S.cage.F.length} faces; shell: ${S.F.length} faces, ${tris(() => true)} triangles (outer ${tris(t => !/wheelWell|floor/.test(t.panel))}); edges open ${use.filter(u => u === 1).length}, over-used ${use.filter(u => u > 2).length}`);
if (process.argv.includes('report')) { const R = measure(S, []);
  console.log(`paint edges: < 8 deg ${R.smooth}, 8-20 ${R.soft}, 20-35 not creased ${R.mushy.length}, >= 35 not creased ${R.unmarked.length}; slivers ${R.slivers}`);
  for (const e of [...R.mushy, ...R.unmarked].filter(e => e.at[1] >= 0).sort((a, c) => c.deg - a.deg).slice(0, 60)) console.log(`   ${e.panel} ${e.deg.toFixed(1)} deg at ${e.at.map(v => Math.round(v)).join(' ')}`); }
