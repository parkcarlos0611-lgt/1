// The large saloon (docs/systems/119 K1): the frame "차체 C" from its hand-placed cage (cage.ts), subdivided once and
// finished as the other cage-built bodies are (render/car/p959/shell.ts), drawn with its narrow bands cut finer.
import { shellFrom, type Shell959 } from '../p959/shell';
import { subdivSkin, type Skin } from '../skin';
import { buildCage, type CageOpts } from './cage';
import { DIM, frameOf } from './frame';
export { buildCage, NR, NC, type CageOpts } from './cage';
export { DIM, frameOf, STOCK_FRAME, ZONES, type Frame } from './frame';

/** the shell: the cage subdivided, the arches trued with a lip and a well about the (stretched) hubs */
export function buildS180Shell(o: CageOpts = {}): Shell959 { const f = frameOf(o.dims);
  return shellFrom(buildCage(o), { arches: [{ x: f.archF[0], z: f.archF[1] }, { x: f.archR[0], z: f.archR[1] }], archR: DIM.archR }); }
export const s180Skin = (S: Shell959): Skin => subdivSkin({ P: S.P, F: S.F, N: S.N, tag: S.tag, nSub: S.nSub, parent: S.fine.parent });
