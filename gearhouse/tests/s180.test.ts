// The large saloon's body (docs/systems/119 K1): the shell's budget and soundness, its panels and hinges, its two
// trims' parts, the bumpers off, the frame's stretch at both ends of each range.
import { describe, expect, it } from 'vitest';
import { Build } from '../render/car/mesh';
import { emitShellFine } from '../render/car/n33/emit';
import { edgeUse } from '../render/car/p959/shell';
import { measure } from '../render/car/p959/check';
import { buildS180Shell, s180Model, s180Skin, s180Hinges, DIM, frameOf } from '../render/car/s180';
import { stockParts } from '../render/car/attach/stock';
import { FRAMES, FRAME_OF_BASE, FRAME_DIMS, NO_FRAME_DIMS, isFrameId } from '../core/frames';
import { MODEL_BODIES } from '../render/car/bodies';
import { DESIGN_S180 } from '../core/design';

describe('the large saloon (차체 C)', () => {
  const S = buildS180Shell({ glass: 'stock' });
  it('is one closed surface within the shell budget, with no thin triangle and no unmarked fold', () => {
    const use = [...edgeUse(S.F).values()]; expect(use.filter(u => u !== 2)).toEqual([]);
    const st = emitShellFine(new Build(), S, '#b8bcc2'); expect(st.slivers).toBe(0); expect(st.triangles).toBeGreaterThan(3500); expect(st.triangles).toBeLessThanOrEqual(6000);
    const R = measure(S, []); expect(R.unmarked.length).toBe(0); expect(R.mushy.length).toBeLessThanOrEqual(12); });
  it('keeps the car\'s measurements', () => { let x0 = 1e9, x1 = -1e9, y1 = 0, z1 = 0; for (const p of S.P) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); z1 = Math.max(z1, p[2]); }
    expect(Math.abs(x1 - x0 - DIM.length)).toBeLessThan(25); expect(Math.abs(2 * y1 - DIM.width)).toBeLessThan(15); expect(Math.abs(z1 - DIM.height)).toBeLessThan(15); });
  it('has its panels as named parts and a hinge for each', () => { const M = s180Model({ glass: 'stock', trim: 'tsar' }).mesh, names = new Set(M.names ?? []);
    for (const h of s180Hinges()) { for (const p of h.parts) expect(names.has(p), p).toBe(true); expect(Math.hypot(h.axis[1][0] - h.axis[0][0], h.axis[1][1] - h.axis[0][1], h.axis[1][2] - h.axis[0][2])).toBeGreaterThan(300); }
    expect(M.hinges!.map(h => h.id).sort()).toEqual(['bonnet', 'boot', 'doorFL', 'doorFR', 'doorRL', 'doorRR']); });
  it('builds both trims, the lump, and a car with its bumpers off (the inner body shown)', () => { const lump = s180Model({ glass: null, trim: null }), t = s180Model({ glass: 'stock', trim: 'tsar' }), o = s180Model({ glass: 'stock', trim: 'olympic' }), off = s180Model({ glass: 'stock', trim: 'olympic', bumperF: false, bumperR: false });
    expect(lump.partTris).toBeLessThan(t.partTris); expect(t.mesh.n).not.toBe(o.mesh.n); expect(off.shellTris).toBeLessThan(o.shellTris); expect(off.innerTris).toBeGreaterThan(o.innerTris);
    const names = new Set(off.mesh.names ?? []); for (const n of ['bumperBeam', 'radiatorCore', 'bumperFInner', 'bumperRInner', 'engineBay', 'bootFloor', 'doorShut', 'cabinTub']) expect(names.has(n), n).toBe(true); expect(names.has('fogLamp')).toBe(false);
    for (const m of [t, o]) { expect(m.mesh.uv).toBeTruthy(); for (const n of ['repeater', 'cowl', 'bumperIntake']) expect(new Set(m.mesh.names ?? []).has(n), n).toBe(true); }
    const four = (m: typeof t) => { let c = 0; for (let k = 0; k < m.mesh.n; k++) if (/^tyre|^rim$|^wheel/.test(m.mesh.names![m.mesh.part[k]!]!)) c++; return c; }; expect(four(o)).toBeLessThan(1300); expect(four(t)).toBeLessThan(1400); });
  it('stretches within its frame\'s ranges without a thin triangle or an unmarked fold', () => { expect(FRAME_OF_BASE.s180).toBe('C180'); expect(isFrameId('C180')).toBe(true);
    for (const k of FRAME_DIMS) for (const v of FRAMES.C180.ranges[k]) { const dims = { ...NO_FRAME_DIMS, [k]: v }, Z = buildS180Shell({ glass: 'stock', dims }), st = emitShellFine(new Build(), Z, '#b8bcc2'); expect(st.slivers, `${k} ${v}`).toBe(0); expect(measure(Z, []).unmarked.length, `${k} ${v}`).toBe(0);
      if (k === 'wheelbase') expect(frameOf(dims).wheelbase).toBeCloseTo(DIM.wheelbase + v, 3); } });
  it('is wired as a model body with its stock aims on the skin', () => { const skin = s180Skin(S), ps = stockParts('s180', skin); expect(ps.map(p => p.id).sort()).toEqual(['fuelLid']);
    const M = MODEL_BODIES.s180.mesh({ ...DESIGN_S180, body: { ...DESIGN_S180.body, model: { ...DESIGN_S180.body.model!, trim: 'olympic' } } }); expect(M.n).toBeGreaterThan(8000); expect(M.hinges?.length).toBe(6); });
});
