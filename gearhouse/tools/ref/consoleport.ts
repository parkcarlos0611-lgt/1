// The TS interior's centre stack and console plate (render/car/interior, docs/systems/109 §4 and 117 R2) handed to the
// Blender interior kit (tools/blender/carlib/interior.py, docs/systems/139 §2-2c) as a shared part: this runs the TS
// builder, keeps the stack's items (the stack slab, the two vents, the button row, the three round gauges, the climate
// panel, the radio, the stock dash's rocker-switch panel with its lighter) and the tunnel's switch plate, each in its own local numbers, and packs the sheet regions they use
// into one strip that the kit pastes into its picture. The kit fits the items to a car's stack and console numbers.
//   npx tsx tools/ref/consoleport.ts   -> tools/blender/carlib/ts_console.json + ts_console.png
import { writeFileSync } from 'node:fs'; import { deflateSync } from 'node:zlib';
import { interiorMesh, P959_CABIN, REGIONS, SHEET, interiorSheet, type CabinAnchors, type Region } from '../../render/car/interior';

// the strip: where each region goes in the kit's picture (kit px, its top-left), STRIP_Y down from the top
const STRIP_Y = 866, STRIP_H = 158;
const PACK: Partial<Record<Region, [number, number]>> = { radio: [0, 0], console: [0, 78], vent: [198, 0], climate: [198, 86], stackButtons: [268, 86], podV: [334, 0], podA: [404, 0], podB: [538, 0], switches: [672, 0] };
const W = SHEET.W, H = SHEET.H, sheet = interiorSheet(W);
// the strip over a dark ground (a region with no ground of its own lets the part's colour through: the parts here are near black)
const strip = new Uint8Array(1024 * STRIP_H * 4); for (let i = 0; i < strip.length; i += 4) strip.set([255, 255, 255, 255], i);
for (const [r, [px, py]] of Object.entries(PACK) as [Region, [number, number]][]) { const [x, y, w, h] = REGIONS[r];
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const s = ((y + j) * W + x + i) * 4, d = ((py + j) * 1024 + px + i) * 4, a = sheet[s + 3]! / 255;
    for (let c = 0; c < 3; c++) strip[d + c] = Math.round(sheet[s + c]! * a + 18 * (1 - a)); strip[d + 3] = 255; } }
/** a sheet uv (0..1, v down) to the kit's picture px */
function kitPx(u: number, v: number): [number, number] { const sx = u * W, sy = v * H;
  for (const [r, [px, py]] of Object.entries(PACK) as [Region, [number, number]][]) { const [x, y, w, h] = REGIONS[r]; if (sx >= x - 0.01 && sx <= x + w + 0.01 && sy >= y - 0.01 && sy <= y + h + 0.01) return [+(px + sx - x).toFixed(2), +(STRIP_Y + py + sy - y).toFixed(2)]; }
  throw new Error(`uv ${u} ${v} outside the packed regions`); }

// which parts make which item; the vents only the stack's two (not the dash ends')
const ITEMS: [string, RegExp][] = [['stack', /^dashStack$/], ['vents', /^dashVent$/], ['buttons', /^dashStackButtons$/], ['gauges', /^gaugeConsole(Face)?\d$/], ['climate', /^dashClimate$/], ['radio', /^dashRadio$/], ['rockers', /^dashSwitches$/], ['switches', /^tunnelConsole$/]];
type Tri = { p: number[]; px?: number[]; rgb: number[] };
function items(A: CabinAnchors): Record<string, Tri[]> { const M = interiorMesh({ cabin: A, binnacle: 'four', consoleGauges: true, driver: false, shellTrim: false, cage: false, passengerSeat: false });
  const out: Record<string, Tri[]> = {}, tz = A.hip[0] - 245;
  for (let t = 0; t < M.n; t++) { const nm = M.names?.[M.part[t]!] ?? '', it = ITEMS.find(([, re]) => re.test(nm))?.[0]; if (!it) continue;
    // the stack's items in the dash frame's numbers (origin the dash face's plane at its top, on the centre line); the switch plate about its own middle
    const o = it === 'switches' ? [tz, 0, A.tunnelZ + 7] : [A.dashX, 0, A.dashTopZ], p = Array.from(M.pos.subarray(t * 9, t * 9 + 9)).map((v, i) => +(v - o[i % 3]!).toFixed(2));
    if (it === 'vents' && Math.max(...[1, 4, 7].map(i => Math.abs(p[i]!))) > 200) continue;
    const uv = M.uv?.subarray(t * 9, t * 9 + 9), tri: Tri = { p, rgb: Array.from(M.col.subarray(t * 3, t * 3 + 3)) };
    if (uv && uv[2]! > 0) tri.px = [0, 3, 6].flatMap(i => kitPx(uv[i]!, uv[i + 1]!));
    (out[it] ??= []).push(tri); }
  return out; }
const doc = { note: 'made by tools/ref/consoleport.ts from render/car/interior; points mm (x back, y left, z up) in each item\'s local numbers; px: the kit picture\'s px', strip: { y: STRIP_Y, h: STRIP_H, w: 1024 },
  L: items(P959_CABIN), R: items({ ...P959_CABIN, side: -1, hip: [P959_CABIN.hip[0], -P959_CABIN.hip[1], P959_CABIN.hip[2]], wheel: [P959_CABIN.wheel[0], -P959_CABIN.wheel[1], P959_CABIN.wheel[2]] }) };
writeFileSync('tools/blender/carlib/ts_console.json', JSON.stringify(doc));
// the strip as a PNG
const T = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc = (b: Buffer) => { let c = 0xffffffff; for (const v of b) c = T[(c ^ v) & 255]! ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (t: string, d: Buffer) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]), r = Buffer.alloc(4); r.writeUInt32BE(crc(td)); return Buffer.concat([l, td, r]); };
const hdr = Buffer.alloc(13); hdr.writeUInt32BE(1024, 0); hdr.writeUInt32BE(STRIP_H, 4); hdr[8] = 8; hdr[9] = 6;
const raw = Buffer.alloc((1024 * 4 + 1) * STRIP_H); for (let j = 0; j < STRIP_H; j++) Buffer.from(strip.buffer, j * 4096, 4096).copy(raw, j * 4097 + 1);
writeFileSync('tools/blender/carlib/ts_console.png', Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]));
for (const s of ['L', 'R'] as const) console.log(s, Object.entries(doc[s]).map(([k, v]) => `${k} ${v.length}`).join(', '));
