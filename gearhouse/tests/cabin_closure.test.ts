// The cabin's closure and the cockpit's leak check (docs/systems/134)
import { describe, it, expect } from 'vitest';
import { designMesh } from '../render/car/design';
import { modelCabin } from '../render/car/bodies';
import { leakCheck, LOOK_RING } from '../render/car/cabinleak';
import { CABIN_CLOSURE } from '../render/car/closure';
import { DESIGN_P959, DESIGN_S180, normalise, type Design } from '../core/design';
import { stockN33 } from '../core/bodies';
import type { Mesh } from '../render/car/mesh';

const FRAME_A: Design = { ...DESIGN_P959, body: { ...DESIGN_P959.body, frame: { id: 'A959', dims: { overhangF: 40, wheelbase: 150, overhangR: 40, width: 60, roof: 40, ride: 0 } } } };
const cars: [string, () => Design][] = [['599', () => DESIGN_P959], ['N33', () => normalise(stockN33())], ['Kremlin', () => DESIGN_S180], ['frame A stretched', () => FRAME_A]];
const share = (d: Design) => { const W = designMesh(d, 0, 0, 0, 1), V = leakCheck(W.close ?? W, modelCabin(d)!, { w: 48, h: 30 });
  return { see: V.reduce((s, v) => s + v.seeThrough, 0) / V.length, bare: V.reduce((s, v) => s + v.share.bare, 0) / V.length }; };
const count = (M: Mesh, re: RegExp) => { let n = 0; for (let t = 0; t < M.n; t++) if (re.test(M.names![M.part[t]!]!)) n++; return n; };

describe('the cabin closure', () => {
  for (const [name, d] of cars) it(`${name}: from the driver's eye, all round, almost nothing of the outside or of bare skin shows`, () => {
    const s = share(d()); expect(s.see).toBeLessThan(0.005); expect(s.bare).toBeLessThan(0.02); });
  it('without it the check sees the 599\'s gaps (the tail lamps and the wells behind the seats, the bare roof)', () => {
    CABIN_CLOSURE.on = false; try { const s = share(DESIGN_P959); expect(s.see).toBeGreaterThan(0.02); expect(s.bare).toBeGreaterThan(0.1); } finally { CABIN_CLOSURE.on = true; } });
  it('the lining, the seals, the sills and the bulkhead are there; the door takes its seal and sill with it', () => {
    const M = designMesh(DESIGN_P959, 0, 0, 0, 1); expect(count(M, /Lining$/)).toBeGreaterThan(300); expect(count(M, /Seal$/)).toBeGreaterThan(100); expect(count(M, /^doorGlassBelt$/)).toBeGreaterThan(0); expect(count(M, /^cabinBulkhead$/)).toBe(2);
    const door = M.hinges!.find(h => h.id === 'doorL')!; expect(door.parts).toContain('doorGlassSeal'); expect(door.parts).toContain('doorGlassBelt'); });
  it("a door's inner skin copies only its painted skin (not the card in front of it), in the trim's dark colour", () => {
    const M = designMesh(DESIGN_P959, 0, 0, 0, 1), N = M.names!; let inner = 0, skin = 0, col = 0;
    for (let t = 0; t < M.n; t++) { const n = N[M.part[t]!]; if (n === 'doorLInner') { inner++; col = Math.max(col, M.col[t * 3]!); } if (n === 'door' && M.pos[t * 9 + 1]! > 0 && M.kind[t] === 1) skin++; }
    expect(inner).toBe(skin); expect(col).toBeLessThan(80); });
  it('the ring of looks covers the whole way round', () => { expect(LOOK_RING.map(l => l.yaw)).toEqual(expect.arrayContaining([0, 45, 90, 135, 180, -135, -90, -45])); });
});
