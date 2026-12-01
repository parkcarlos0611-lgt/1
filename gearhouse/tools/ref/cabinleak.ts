// The cockpit's leak check (docs/systems/134): from the driver's eye, a ring of looks for the 599, the N33, the Kremlin
// and a stretched frame-A car (the generic interior on a stretched lump), each look's rays sorted (render/car/cabinleak.ts)
// and the see-through share printed; with an output path, one leak map a car (rows: the cars, columns: the looks).
//   npx tsx tools/ref/cabinleak.ts [out.png] [w=96 h=60] [cars=p959,n33,kremlin,frameA] [closure=0]
import { writeFileSync } from 'node:fs';
import { deflateSync } from 'node:zlib';
import { designMesh } from '../../render/car/design';
import { modelCabin } from '../../render/car/bodies';
import { leakCheck, LEAK_CLASSES, LEAK_RGB, LOOK_RING } from '../../render/car/cabinleak';
import { CABIN_CLOSURE } from '../../render/car/closure';
import { DESIGN_P959, DESIGN_S180, normalise, type Design } from '../../core/design';
import { stockN33 } from '../../core/bodies';

const args = process.argv.slice(2), q = Object.fromEntries(args.filter(a => a.includes('=')).map(a => a.split('='))), out = args.find(a => !a.includes('='));
const W = +(q.w ?? 96), H = +(q.h ?? 60); if (q.closure === '0') CABIN_CLOSURE.on = false;   // closure=0: the cabin as it was before its closure
const CARS: Record<string, () => Design> = {
  p959: () => DESIGN_P959, n33: () => normalise(stockN33()), kremlin: () => DESIGN_S180,
  frameA: () => ({ ...DESIGN_P959, body: { ...DESIGN_P959.body, frame: { id: 'A959', dims: { overhangF: 40, wheelbase: 150, overhangR: 40, width: 60, roof: 40, ride: 0 } } } }) };
const ids = (q.cars ?? Object.keys(CARS).join(',')).split(',');
const rows: Uint8Array[][] = [];
for (const id of ids) { const d = CARS[id]!(), whole = designMesh(d, 0, 0, 0, 1), M = whole.close ?? whole, A = modelCabin(d)!;
  const V = leakCheck(M, A, { w: W, h: H }); rows.push(V.map(v => v.cls));
  const tot = (k: 'seeThrough' | 'bare') => V.reduce((s, v) => s + (k === 'bare' ? v.share.bare : v.seeThrough), 0) / V.length;
  console.log(`${id.padEnd(8)} see-through ${(tot('seeThrough') * 100).toFixed(2)} %  bare skin ${(tot('bare') * 100).toFixed(2)} %`);
  for (const v of V) { const top = Object.entries(v.leakParts).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, n]) => `${k} ${n}`).join(', ');
    console.log(`   ${v.look.name.padEnd(12)} see ${(v.seeThrough * 100).toFixed(1).padStart(5)} %  bare ${(v.share.bare * 100).toFixed(1).padStart(5)} %  ${top}`); } }
if (out) { const gap = 2, n = LOOK_RING.length, PW = n * (W + gap), PH = rows.length * (H + gap), rgb = new Uint8Array(PW * PH * 3).fill(255);
  rows.forEach((r, ri) => r.forEach((cls, li) => { for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const c = LEAK_RGB[LEAK_CLASSES[cls[j * W + i]!]!], o = ((ri * (H + gap) + j) * PW + li * (W + gap) + i) * 3; rgb[o] = c[0]; rgb[o + 1] = c[1]; rgb[o + 2] = c[2]; } }));
  const raw = Buffer.alloc((PW * 3 + 1) * PH); for (let y = 0; y < PH; y++) Buffer.from(rgb.subarray(y * PW * 3, (y + 1) * PW * 3)).copy(raw, y * (PW * 3 + 1) + 1);
  const crc = (b: Buffer) => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1; } return ~c >>> 0; };
  const chunk = (t: string, d: Buffer) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]), c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
  const hd = Buffer.alloc(13); hd.writeUInt32BE(PW, 0); hd.writeUInt32BE(PH, 4); hd[8] = 8; hd[9] = 2;
  writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))])); console.log('wrote', out); }
