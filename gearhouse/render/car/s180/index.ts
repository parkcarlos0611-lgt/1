// The large saloon (docs/systems/119 K1): the frame "차체 C" from its hand-placed cage (cage.ts), subdivided once and
// finished as the other cage-built bodies are (render/car/p959/shell.ts), drawn with its narrow bands cut finer.
import { Build, type Mesh, type MeshLine, type V } from '../mesh';
import { shellFrom, type Shell959 } from '../p959/shell';
import type { P959Model } from '../p959';
import { p959Lines } from '../p959/lines';
import { emitShellFine } from '../n33/emit';
import type { PanelHinge } from '../hinge';
import type { Mark } from '../p959/sockets';
import { innerBody } from './inner';
import { bootSpoiler, bumperFront, bumperRear, cowl, repeater, garnish, grille, headLamp, mirror, sideTrim, tailLamp, wheel, type Layer, type Trim } from './parts';
import { STOCK_FRAME, type Frame } from './frame';
import { subdivSkin, type Skin } from '../skin';
import { buildCage, type CageOpts } from './cage';
import { DIM, frameOf } from './frame';
export { buildCage, NR, NC, type CageOpts } from './cage';
export { DIM, frameOf, STOCK_FRAME, ZONES, type Frame } from './frame';

/** the shell: the cage subdivided, the arches trued with a lip and a well about the (stretched) hubs */
export function buildS180Shell(o: CageOpts = {}): Shell959 { const f = frameOf(o.dims);
  return shellFrom(buildCage(o), { arches: [{ x: f.archF[0], z: f.archF[1] }, { x: f.archR[0], z: f.archR[1] }], archR: DIM.archR }); }
export const s180Skin = (S: Shell959): Skin => subdivSkin({ P: S.P, F: S.F, N: S.N, tag: S.tag, nSub: S.nSub, parent: S.fine.parent });

/** the wheels' hubs on the stretched car (the tyre's outer face half a width out of the track), on the ground */
export interface S180Hub { name: string; o: V; tyreR: number; rimR: number; width: number; archR: number; front: boolean }
export function s180Hubs(f: Frame = STOCK_FRAME, tyres: [number, number] = [215, 215]): S180Hub[] { const out: S180Hub[] = [];
  for (const s of [1, -1]) { out.push({ name: s > 0 ? 'hubFL' : 'hubFR', o: [f.axleF, s * (DIM.trackF / 2 * f.kY + tyres[0] / 2), DIM.hubZ], tyreR: DIM.tyreR, rimR: DIM.rimR, width: tyres[0], archR: DIM.archR, front: true });
    out.push({ name: s > 0 ? 'hubRL' : 'hubRR', o: [f.axleR, s * (DIM.trackR / 2 * f.kY + tyres[1] / 2), DIM.hubZ], tyreR: DIM.tyreR, rimR: DIM.rimR, width: tyres[1], archR: DIM.archR, front: false }); }
  return out; }
/** the plates' own places: the front bumper's middle, the boot lid's recess */
export const s180Marks = (f: Frame = STOCK_FRAME): Mark[] => [{ name: 'plateF', o: f.at([0, 0, 372]), n: [-1, 0, 0], w: 335, h: 170 }, { name: 'plateR', o: f.at([4800, 0, 806]), n: [1, 0, 0], w: 335, h: 170 }];

/** the opening panels (docs/systems/127 §6, render/car/hinge.ts): the four doors on their leading edges, the bonnet on
 *  the cowl, the boot lid on its leading edge under the back window. Both sides' doors share their parts' names (`side`) */
export function s180Hinges(f: Frame = STOCK_FRAME, trim?: Trim | null): PanelHinge[] { const at = f.at, y = (v: number) => v * f.kY, out: PanelHinge[] = [];
  for (const s of [1, -1] as const) { const L = s > 0 ? 'L' : 'R';
    out.push({ id: 'doorF' + L, kind: 'door', parts: ['doorF', 'doorFGlass', 'doorFCard', 'mirror', 'mirrorGlass', 'handleF', 'rubStripF'], side: s, axis: [[at([1372, 0, 320])[0], s * y(872), at([0, 0, 320])[2]], [at([1378, 0, 960])[0], s * y(840), at([0, 0, 960])[2]]], open: s * 65 });
    out.push({ id: 'doorR' + L, kind: 'door', parts: ['doorR', 'doorRGlass', 'doorRCard', 'handleR', 'rubStripR'], side: s, axis: [[at([2500, 0, 320])[0], s * y(876), at([0, 0, 320])[2]], [at([2500, 0, 960])[0], s * y(846), at([0, 0, 960])[2]]], open: s * 62 }); }
  out.push({ id: 'bonnet', kind: 'bonnet', parts: ['bonnet'], axis: [[at([1300, 0, 1022])[0], -y(600), at([0, 0, 1022])[2]], [at([1300, 0, 1022])[0], y(600), at([0, 0, 1022])[2]]], open: 55, bay: 240 });
  out.push({ id: 'boot', kind: 'boot', parts: ['bootLid', 'garnish', 'plateRecess', ...(trim === 'olympic' ? ['bootSpoiler'] : [])], axis: [[at([4285, 0, 1104])[0], -y(560), at([0, 0, 1104])[2]], [at([4285, 0, 1104])[0], y(560), at([0, 0, 1104])[2]]], open: -60, bay: 380 });
  return out; }

export interface S180Opts extends CageOpts { paint?: string; /** the stock parts of a trim (none: the lump alone, on plain steel wheels) */ trim?: Trim | null; /** leave the wheels out */ bare?: boolean; tyres?: [number, number];
  /** a bumper taken off (docs/systems/119 §5-2): the body's inner panel, the beam and what stands behind it are shown */ bumperF?: boolean; bumperR?: boolean; /** an interior set is drawn by the caller: no cabin tub */ interior?: boolean }
/** the lump as the builder's first step shows it */
export const S180_LUMP: S180Opts = { glass: null, trim: null };
export interface S180Model extends P959Model { /** the triangles of the inner body (not the outer shell's) and of the stock parts */ innerTris: number; partTris: number }
export function s180Model(o: S180Opts = {}): S180Model { const fr = frameOf(o.dims), S = buildS180Shell({ ...o, bumper: o.bumper ?? o.trim ?? 'blank', skirts: o.skirts ?? o.trim === 'olympic', ...(o.trim ? { grille: o.trim } : {}) }), b = new Build(), nn: number[] = [], paint = o.paint ?? '#b8bcc2', offF = o.bumperF === false, offR = o.bumperR === false;
  // the shell, without a bumper that is off
  const keep = S.F.map((_, k) => !(offF && S.tag[k]!.region === 'bumperF') && !(offR && S.tag[k]!.region === 'bumperR')), drawn: Shell959 = offF || offR ? { ...S, F: S.F.filter((_, k) => keep[k]), tag: S.tag.filter((_, k) => keep[k]), N: S.N.filter((_, k) => keep[k]) } : S;
  emitShellFine(b, drawn, paint, nn); const shellTris = nn.length / 9;
  const innerTris = innerBody(b, S, fr, { paint, noBumperF: offF, noBumperR: offR, interior: o.interior, grille: !!o.trim }), n0 = shellTris + innerTris;
  if (o.trim) { const skin = s180Skin(S), t = o.trim; grille(b, skin, fr, t, paint); garnish(b, skin, fr); if (t === 'olympic') bootSpoiler(b, skin, fr, paint); if (!offF) bumperFront(b, skin, fr, t, paint); if (!offR) bumperRear(b, skin, fr, t);
    cowl(b, skin, fr);
    for (const s of [1, -1] as const) { const L: Layer = { b, skin, f: fr, s }; headLamp(L); tailLamp(L, t); mirror(L, paint); sideTrim(L, t, paint); repeater(L); } }
  if (!o.bare) for (const h of s180Hubs(fr, o.tyres)) wheel(b, h, o.trim ?? 'steel');
  const M: Mesh = b.mesh(o.dims ? fr.length : DIM.length); M.lines = p959Lines(S, !o.glass).filter(l => !(offF && /^(frontBumperSeam|bumperEdgeF)/.test(l.name)) && !(offR && /^(rearBumperSeam|bumperEdgeR)/.test(l.name))) as MeshLine[];
  M.creases = [...S.crease].map(k => { const [a, c] = k.split('|').map(Number) as [number, number]; return [S.P[a]!, S.P[c]!] as [V, V]; }); M.hinges = s180Hinges(fr, o.trim);
  return { mesh: M, shell: S, normals: new Float32Array(nn), shellTris, innerTris, partTris: M.n - n0 }; }
export const s180Mesh = (o: S180Opts = {}): Mesh => s180Model(o).mesh;
export type { Trim };
