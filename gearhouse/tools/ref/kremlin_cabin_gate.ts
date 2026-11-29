// The large saloon's cabin gate pictures (docs/systems/119 K2): the interior drawn alone through a camera set by hand
// where a reference photograph's stood (the eye, the point it looks at, the field of view), flat and outlined as the
// game draws it, with the interior's sheet on the faces that carry a picture. tools/ref/kremlin_cabin_gate.py lays the
// picture beside the photograph and over it.
//   npx tsx tools/ref/kremlin_cabin_gate.ts <out.png> eye=x,y,z at=x,y,z [fov=50] [roll=0] [w=800] [h=536] [trim=tsar|olympic]
//       [driver] [night] [ycut=<y: nothing past it on that side>] [hide=<regex of part names>] [only=<regex>] [report]
import { writeFileSync } from 'node:fs';
import { deflateSync } from 'node:zlib';
import { KINDS, type Mesh } from '../../render/car/mesh';
import { kremlinCabin, kremlinCabinBudget, kremlinGauges } from '../../render/car/s180/cabin';
import { interiorSheet, SHEET } from '../../render/car/interior/atlas';

type V3 = [number, number, number];
const arg = (k: string, d: string) => (process.argv.slice(3).find(a => a.startsWith(k + '=')) ?? `${k}=${d}`).slice(k.length + 1), has = (k: string) => process.argv.slice(3).includes(k);
const out = process.argv[2]!, eye = arg('eye', '2900,1500,1100').split(',').map(Number) as V3, at = arg('at', '3300,0,700').split(',').map(Number) as V3, fov = +arg('fov', '50'), W = +arg('w', '800'), H = +arg('h', '536'), SS = 2;
const YCUT = arg('ycut', '') ? +arg('ycut', '') : null;
const trim = arg('trim', 'tsar') as 'tsar' | 'olympic', hide = arg('hide', ''), only = arg('only', ''), NIGHT = has('night');
const M: Mesh = kremlinCabin({ trim, driver: has('driver'), colour: arg('colour', 'black') as 'black' | 'tan' });   // colour=tan: the leather in a pale colour, to read the shapes against a pale photograph
if (has('report')) { console.log(JSON.stringify(kremlinCabinBudget(M))); const c: Record<string, number> = {}; for (let t = 0; t < M.n; t++) { const n = M.names?.[M.part[t]!] ?? ''; c[n] = (c[n] ?? 0) + 1; } console.log(Object.entries(c).sort((a, b) => b[1] - a[1]).map(([n, v]) => `${n} ${v}`).join(', ')); }
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], crs = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], un = (a: V3): V3 => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
// the car's axes are left-handed (x back, y to the left, z up): the picture's right is up x forward
const w = W * SS, h = H * SS, fwd = un(sub(at, eye)), r0 = un(crs([0, 0, 1], fwd)), u0 = crs(fwd, r0), roll = +arg('roll', '0') * Math.PI / 180, right: V3 = [0, 1, 2].map(k => r0[k]! * Math.cos(roll) + u0[k]! * Math.sin(roll)) as V3, up: V3 = [0, 1, 2].map(k => -r0[k]! * Math.sin(roll) + u0[k]! * Math.cos(roll)) as V3, foc = h / 2 / Math.tan(fov * Math.PI / 360), NEAR = 30;
const cam = (p: V3): V3 => { const d = sub(p, eye); return [dot(d, right), dot(d, up), dot(d, fwd)]; }, scr = (c: V3): V3 => [w / 2 + c[0] / c[2] * foc, h / 2 - c[1] / c[2] * foc, c[2]];
const img = new Float32Array(w * h * 3), zb = new Float32Array(w * h).fill(1e9), id = new Int32Array(w * h).fill(-1), BG: V3 = NIGHT ? [10, 10, 14] : [196, 190, 174]; for (let i = 0; i < w * h; i++) img.set(BG, i * 3);
const SW = 1024, sheet = interiorSheet(SW, kremlinGauges(trim)), light = un([-0.35, 0.3, 0.88]), GLOW = KINDS.indexOf('glow'), hideRe = hide ? new RegExp(hide) : null, onlyRe = only ? new RegExp(only) : null;
void SHEET;
/** a triangle cut at the near plane (camera space), each corner carrying its picture's place */
type Cv = { c: V3; uv: [number, number] };
function clip(P: Cv[]): Cv[] { const o: Cv[] = []; for (let i = 0; i < P.length; i++) { const a = P[i]!, b = P[(i + 1) % P.length]!, ia = a.c[2] >= NEAR, ib = b.c[2] >= NEAR; if (ia) o.push(a);
    if (ia !== ib) { const t = (NEAR - a.c[2]) / (b.c[2] - a.c[2]); o.push({ c: [a.c[0] + (b.c[0] - a.c[0]) * t, a.c[1] + (b.c[1] - a.c[1]) * t, NEAR], uv: [a.uv[0] + (b.uv[0] - a.uv[0]) * t, a.uv[1] + (b.uv[1] - a.uv[1]) * t] }); } } return o; }
for (let t = 0; t < M.n; t++) { const name = M.names?.[M.part[t]!] ?? ''; if (hideRe?.test(name) || (onlyRe && !onlyRe.test(name))) continue;
  const q = [0, 1, 2].map(k => [M.pos[t * 9 + k * 3]!, M.pos[t * 9 + k * 3 + 1]!, M.pos[t * 9 + k * 3 + 2]!] as V3), n = un(crs(sub(q[1]!, q[0]!), sub(q[2]!, q[0]!)));
  if (dot(n, sub(q[0]!, eye)) > 0) continue;                                    // facing away
  if (YCUT !== null && (YCUT < 0 ? (q[0]![1] + q[1]![1] + q[2]![1]) / 3 < YCUT : (q[0]![1] + q[1]![1] + q[2]![1]) / 3 > YCUT)) continue;   // the near side's trim out of the way (a photograph through an open door)
  const tex = !!M.uv && M.uv[t * 9 + 2]! > 0.5, poly = clip(q.map((p, k) => ({ c: cam(p), uv: tex ? [M.uv![t * 9 + k * 3]!, M.uv![t * 9 + k * 3 + 1]!] : [0, 0] as [number, number] }))); if (poly.length < 3) continue;
  const base: V3 = [M.col[t * 3]!, M.col[t * 3 + 1]!, M.col[t * 3 + 2]!], nl = dot(n, light), lit = 0.66 + 0.34 * Math.round(Math.max(0, Math.min(1, nl * 0.75 + 0.3)) * 4) / 4, glow = M.kind[t] === GLOW;
  for (let k = 1; k + 1 < poly.length; k++) { const T = [poly[0]!, poly[k]!, poly[k + 1]!], [A, B, C] = T.map(v => scr(v.c)) as [V3, V3, V3], den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]); if (Math.abs(den) < 1e-9) continue;
    const x0 = Math.max(0, Math.floor(Math.min(A[0], B[0], C[0]))), x1 = Math.min(w - 1, Math.ceil(Math.max(A[0], B[0], C[0]))), y0 = Math.max(0, Math.floor(Math.min(A[1], B[1], C[1]))), y1 = Math.min(h - 1, Math.ceil(Math.max(A[1], B[1], C[1])));
    for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) { const X = px + 0.5, Y = py + 0.5, l0 = ((B[1] - C[1]) * (X - C[0]) + (C[0] - B[0]) * (Y - C[1])) / den, l1 = ((C[1] - A[1]) * (X - C[0]) + (A[0] - C[0]) * (Y - C[1])) / den, l2 = 1 - l0 - l1; if (l0 < -1e-5 || l1 < -1e-5 || l2 < -1e-5) continue;
      const d = 1 / (l0 / A[2] + l1 / B[2] + l2 / C[2]), zi = py * w + px; if (d >= zb[zi]!) continue; zb[zi] = d; id[zi] = M.part[t]!;
      let c = base, own = false; if (tex) { const w0 = l0 / A[2] * d, w1 = l1 / B[2] * d, w2 = l2 / C[2] * d, u = T[0]!.uv[0] * w0 + T[1]!.uv[0] * w1 + T[2]!.uv[0] * w2, v = T[0]!.uv[1] * w0 + T[1]!.uv[1] * w1 + T[2]!.uv[1] * w2;
        const o = (Math.min(SW / 2 - 1, Math.max(0, Math.floor(v * SW / 2))) * SW + Math.min(SW - 1, Math.max(0, Math.floor(u * SW)))) * 4, al = sheet[o + 3]! / 255; c = [base[0] * (1 - al) + sheet[o]! * al, base[1] * (1 - al) + sheet[o + 1]! * al, base[2] * (1 - al) + sheet[o + 2]! * al]; own = al > 0.3; }
      // at night the instruments' bright marks glow in their own colour and everything else falls dark (docs/systems/127 §5)
      const k2 = NIGHT ? (glow && (own || !tex) && Math.max(c[0], c[1], c[2]) > 90 ? 1.25 : 0.16) : lit;
      img[zi * 3] = Math.min(255, c[0] * k2); img[zi * 3 + 1] = Math.min(255, c[1] * k2); img[zi * 3 + 2] = Math.min(255, c[2] * k2); } } }
// the outline: where the part changes or the depth jumps; then the drawn lines (seams) where nothing stands before them
const edge = new Uint8Array(w * h); for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x, z = zb[i]!; if (id[i]! < 0 && id[i + 1]! < 0 && id[i + w]! < 0) continue;
  if (id[i] !== id[i + 1] || id[i] !== id[i + w] || Math.abs(zb[i + 1]! - z) > 0.04 * z + 6 || Math.abs(zb[i + w]! - z) > 0.04 * z + 6) edge[i] = 1; }
const ink = (x: number, y: number, r: number, a: number) => { for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const i = (Y * w + X) * 3; img[i] = img[i]! * (1 - a) + 16 * a; img[i + 1] = img[i + 1]! * (1 - a) + 16 * a; img[i + 2] = img[i + 2]! * (1 - a) + 20 * a; } };
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (edge[y * w + x]) ink(x, y, 1, NIGHT ? 0.2 : 0.75);
for (const L of M.lines ?? []) { const P = L.closed ? [...L.pts, L.pts[0]!] : L.pts; for (let i = 0; i + 1 < P.length; i++) { const a = cam(P[i] as V3), b = cam(P[i + 1] as V3); if (a[2] < NEAR || b[2] < NEAR) continue; const A = scr(a), B = scr(b), n = Math.ceil(Math.hypot(B[0] - A[0], B[1] - A[1]));
    for (let s = 0; s <= n; s++) { const t = s / (n || 1), x = Math.round(A[0] + (B[0] - A[0]) * t), y = Math.round(A[1] + (B[1] - A[1]) * t), z = 1 / (1 / A[2] + (1 / B[2] - 1 / A[2]) * t); if (x < 0 || y < 0 || x >= w || y >= h || z > zb[y * w + x]! + 14) continue; ink(x, y, (L.w ?? 1) >= 1.5 ? 1 : 0, NIGHT ? 0.15 : 0.8); } } }
// down to the picture's size
const rgb = new Uint8Array(W * H * 3); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let k = 0; k < 3; k++) { let s = 0; for (let j = 0; j < SS; j++) for (let i = 0; i < SS; i++) s += img[((y * SS + j) * w + x * SS + i) * 3 + k]!; rgb[(y * W + x) * 3 + k] = Math.round(s / SS / SS); }
const raw = Buffer.alloc((W * 3 + 1) * H); for (let y = 0; y < H; y++) rgb.subarray(y * W * 3, (y + 1) * W * 3).forEach((v, i) => { raw[y * (W * 3 + 1) + 1 + i] = v; });
const crcT = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; }), crc = (b: Buffer) => { let c = 0xffffffff; for (const v of b) c = crcT[(c ^ v) & 255]! ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (t: string, d: Buffer) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]), cr = Buffer.alloc(4); cr.writeUInt32BE(crc(td)); return Buffer.concat([l, td, cr]); };
const hd = Buffer.alloc(13); hd.writeUInt32BE(W, 0); hd.writeUInt32BE(H, 4); hd[8] = 8; hd[9] = 2; writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
console.log(out, 'triangles', M.n);
