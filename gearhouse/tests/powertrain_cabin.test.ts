// Nothing of the powertrain stands in the cabin (docs/systems/117 §26): for every model body and its stretched frames,
// at each detail, no vertex of an engine-bay part (the engine, its ancillaries: the oil cooler and its lines, the
// radiator's pipes, the tanks; the drivetrain and the exhaust) lies inside the cabin's box (dash to rear wells, floor
// to roof, between the doors), less the tunnel down its middle, where the gearbox, the shafts and the pipes belong.
import { describe, it, expect } from 'vitest';
import { designMesh } from '../render/car/design';
import { modelCabin } from '../render/car/bodies';
import { PART_KIND } from '../render/car/powertrain/style';
import { DESIGN_P959, DESIGN_S180, normalise, type Design } from '../core/design';
import { stockN33 } from '../core/bodies';
import type { Mesh } from '../render/car/mesh';
import type { CabinAnchors } from '../render/car/interior';
import { underTunnel } from '../render/car/interior/anchors';

const SUSP = /^(wishbone|upright|hubFlange|caliper|brakeDisc|tieRod|toeLink|damper|spring|antiRoll|arb)/;
const PT = new Set(Object.keys(PART_KIND).filter(n => !SUSP.test(n)));
/** the powertrain's vertices inside the cabin's box, by part (a margin of `m` mm off each wall) */
export function inCabin(M: Mesh, A: CabinAnchors, m = 20): Record<string, number> {
  const names = M.names ?? [], out: Record<string, number> = {}, x0 = A.dashX + m, x1 = A.rearX - m, z0 = A.floorZ + m, z1 = A.roofZ - m;
  for (let t = 0; t < M.n; t++) { const nm = names[M.part[t]!] ?? ''; if (!PT.has(nm)) continue;
    for (let k = 0; k < 3; k++) { const x = M.pos[t * 9 + k * 3]!, y = M.pos[t * 9 + k * 3 + 1]!, z = M.pos[t * 9 + k * 3 + 2]!;
      const h = (A.wellX !== undefined && x > A.wellX ? A.rearHalf ?? A.half : A.half) - m;   // between the rear wells, the cabin narrows
      if (x < x0 || x > x1 || Math.abs(y) > h || z < z0 || z > z1) continue;
      if (underTunnel(A, x, y, z, m)) continue;   // the tunnel's (its cover's section at x, as the cabin draws it)
      out[nm] = (out[nm] ?? 0) + 1; } }
  return out; }

const CARS: Record<string, () => Design> = {
  p959: () => DESIGN_P959, n33: () => normalise(stockN33()), kremlin: () => DESIGN_S180,
  frameA: () => ({ ...DESIGN_P959, body: { ...DESIGN_P959.body, frame: { id: 'A959', dims: { overhangF: 40, wheelbase: 150, overhangR: 40, width: 60, roof: 40, ride: 0 } } } }),
  n33Long: () => { const d = normalise(stockN33()); return { ...d, body: { ...d.body, frame: { id: 'B33', dims: { overhangF: 40, wheelbase: 150, overhangR: 40, width: 60, roof: 40, ride: 0 } } } }; } };

/** what still breaks the box (this list may only shrink; docs/systems/117 §26): nothing. The front-engined car's
 *  gearbox, transfer case and pipes run down its tall tunnel to the rear axle, the rear-engined car's tanks and subframe
 *  stand behind its rear wall and its transaxle's nose under the rear bulkhead's step */
const KNOWN: Record<string, string[]> = {};

describe('no powertrain in the cabin', () => {
  for (const [id, mk] of Object.entries(CARS)) for (const det of [0, 1, 2] as const) it(`${id} at detail ${det}`, () => {
    const d = mk(), M = designMesh(d, 0, 0, 0, det), A = modelCabin(d)!;
    for (const m of [M, M.close].filter((v): v is Mesh => !!v)) { const hit = Object.keys(inCabin(m, A));
      expect(hit.filter(n => !(KNOWN[id] ?? []).includes(n))).toEqual([]);
      expect(hit).not.toContain('oilCooler'); expect(hit).not.toContain('oilLine'); expect(hit).not.toContain('coolantHose'); } });
});
