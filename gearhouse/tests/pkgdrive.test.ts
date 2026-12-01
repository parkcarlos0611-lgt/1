// The Blender package cars driven (docs/systems/139 §2-3e): each package (read from the source tree) builds a race-ready
// vehicle on its own wheels and hardpoints, and a mesh whose four wheels are bound to its suspension rig.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pkgData, pkgReady, pkgMesh, type CarPkg, type PkgFile } from '../render/car/pkg';
import { wheelsOf } from '../render/car/mesh';
import { poseRig } from '../render/car/suspension';
import { pkgCarSpec, pkgSusp, carFigures } from '../race/pkgcars';
import { stockE46, stockN33Pkg, stockN33, stockAE86 } from '../core/bodies';
import { designSpec } from '../race/design';
import { kinOn, kinRig } from '../race/kin';
import { Vehicle } from '../race/vehicle';
import { Track } from '../race/track';
import { carEyes } from '../ui/drivecam';
import { tierOf } from '../race/tiers';

const flat = new Track({ name: 'flat', pieces: [{ kind: 'straight', len: 8000, name: 'a' }, { kind: 'arc', radius: 400, turn: 180, name: 'b' }, { kind: 'straight', len: 8000, name: 'c' }, { kind: 'arc', radius: 400, turn: 180, name: 'd' }], start: { x: 0, y: 0, heading: 0 }, width: 30, easing: 30, banking: [], bumps: [], landmarks: [], joints: 12 });
/** the package fetched as the drive fetches it, from the source tree */
const fromTree = (u: string) => { const m = u.match(/^render\/car\/(\w+)\/pkg2\/(.+)$/); let v: unknown;
  try { v = m ? JSON.parse(readFileSync(join(__dirname, '..', 'render', 'car', m[1]!, 'pkg2', m[2]!), 'utf8')) : undefined; } catch { v = undefined; }
  return Promise.resolve({ ok: v !== undefined, json: async () => v }); };

describe('a package car on the road', () => {
  for (const [id, design] of [['e46', stockE46], ['n33', stockN33Pkg], ['ae86', stockAE86]] as const) {
    it(`${id}: a race-ready vehicle on the package's wheels and hardpoints, its mesh's four wheels on the rig`, async () => {
      const P = (await pkgData(id, fromTree))!; expect(P).toBeTruthy(); expect(pkgReady(id)).toBe(P);
      const d = design(), s = pkgCarSpec(d, P), S = pkgSusp(P)!, pkg = P.pkg as CarPkg;
      // the geometry is the package's: its hubs' wheelbase and track, the hub's height the tyre's radius
      const H = pkg.hubs!; expect(s.wheelbase).toBeCloseTo((H.RL![0] - H.FL![0]) / 1000, 2); expect(s.tyreR).toBeGreaterThan(id === 'ae86' ? 0.28 : 0.3); expect(s.tyreR).toBeLessThan(0.35);
      expect(s.track).toBeGreaterThan(1.3); expect(s.track).toBeLessThan(1.7);
      // the physics' corners are the picture's (the rig's), on the kinematic tables
      expect(s.kin?.corners).toBe(S.corners); expect(kinOn(s)).toBe(true); const K = kinRig(s.kin!, s.cgH, s.wheelbase); expect(K.corners.every(c => c)).toBe(true);
      expect(K.front.tables && K.rear.tables).toBeTruthy();
      // it drives: a standing start on the flat, straight and finite
      const c = new Vehicle(s, flat).place(100, 0, 0); for (let t = 0; t < 8; t += 1 / 200) c.step(1 / 200, { throttle: 1, brake: 0, steer: 0 });
      expect(Number.isFinite(c.speed)).toBe(true); expect(c.speed * 3.6).toBeGreaterThan(id === 'ae86' ? 80 : 100); expect(Math.abs(c.off)).toBeLessThan(2);
      // the mesh: four wheels named by their corners, each where the rig holds it (race and close-up models), the eye for the cabin camera
      const M = pkgMesh(P.pkg, P.files as Record<string, PkgFile>, { paint: d.body.paint, base: P.base });
      for (const X of [M, M.close!]) { const W = wheelsOf(X); expect(W).toHaveLength(4); const R = poseRig(X.susp!);
        for (const w of W) { const k = (w.front ? 0 : 2) + (w.hy > 0 ? 0 : 1), f = R.wheels[k]!.from; expect(Math.hypot(f[0] - w.hx, f[1] - w.hy, f[2] - w.hz)).toBeLessThan(2); } }
      expect(carEyes(M).seat).toEqual(pkg.interior!.anchors!.eye); expect(M.flushHull).toBe(true); expect((M.skin as { url?: string } | undefined)?.url).toMatch(/atlas(_frl)?\.png/);
    });
  }
  it('E46: its published figures over the design (343 PS at 7,900, six speeds, 3.62, a viscous rear differential, limited to 250), class S3', async () => {
    const P = (await pkgData('e46', fromTree))!, s = pkgCarSpec(stockE46(), P);
    expect(s).toMatchObject({ hp: 338, hpRpm: 7900, torquePeak: 365, redline: 8000, final: 3.62, mass: 1645, frontShare: 0.5, limiter: 250 });
    expect(s.gears).toEqual([4.23, 2.53, 1.67, 1.23, 1.0, 0.83]); expect(s.tech?.rearVisc).toBe(35); expect(s.tech?.rearLsd).toBeUndefined(); expect(s.tech?.drive).toBeUndefined();
    expect([s.tech?.tyreWF, s.tech?.tyreWR]).toEqual([0.225, 0.255]); expect(s.topKmh).toBe(250); expect(tierOf({ hp: s.hp, topKmh: s.topKmh }).id).toBe(stockE46().tier);
  });
  it('N33: the stock N33\'s machinery (engine, four-wheel drive, gears, mass) on the package\'s geometry', async () => {
    const P = (await pkgData('n33', fromTree))!, s = pkgCarSpec(stockN33Pkg(), P), t = designSpec(stockN33());
    for (const k of ['hp', 'torquePeak', 'mass', 'final', 'redline'] as const) expect(s[k]).toBe(t[k]);
    expect(s.gears).toEqual(t.gears); expect(s.tech?.drive).toEqual(t.tech?.drive); expect(s.wheelbase).not.toBe(t.wheelbase);
  });
  it('AE86: its published figures over the design (130 PS gross at 6,600, five speeds, 4.30, about 940 kg), class N2', async () => {
    const P = (await pkgData('ae86', fromTree))!, s = pkgCarSpec(stockAE86(), P);
    expect(s.hp).toBe(128); expect(s.hpRpm).toBe(6600); expect(s.redline).toBe(7600); expect(s.gears).toHaveLength(5); expect(s.final).toBe(4.3); expect(s.mass).toBe(1015);
    expect(stockAE86().tier).toBe('N2'); expect(s.topKmh).toBeGreaterThan(170); expect(s.topKmh).toBeLessThan(215);
  });
  // the garage's figures and the drive against the real cars (the period's tests): a standing start on the flat at full
  // throttle with the default assists (the gearbox's automatic shifting, the traction control where fitted), 0-100 km/h
  // within 0.7 s of the real car's range; the garage shows the kerb weight, the power and the times the drive gives
  const REAL = { ae86: { kerb: 940, hp: 128, zero: [8.5, 9.0], top: [180, 200] }, e46: { kerb: 1570, hp: 338, zero: [5.0, 5.3], top: [245, 251] },
    n33: { kerb: 1530, hp: 277, zero: [5.0, 5.5], top: [250, 275] } } as const;
  for (const [id, design] of [['ae86', stockAE86], ['e46', stockE46], ['n33', stockN33Pkg]] as const) {
    it(`${id}: the garage's figures are the car's own, and it drives like the real one (0-100 km/h, top speed)`, async () => {
      const R = REAL[id], before = carFigures(design());   /* the package not fetched: the published figures on the real car's geometry */
      expect(before.kerb).toBeCloseTo(R.kerb, -1); expect(Math.round(before.hp)).toBe(R.hp);
      const P = (await pkgData(id, fromTree))!, d = design(), s = pkgCarSpec(d, P), f = carFigures(d);
      expect(f.kerb).toBeCloseTo(R.kerb, -1); expect(f.zeroTo100).toBeGreaterThan(R.zero[0] - 0.7); expect(f.zeroTo100).toBeLessThan(R.zero[1] + 0.7);
      expect(f.topKmh).toBeGreaterThanOrEqual(R.top[0]); expect(f.topKmh).toBeLessThanOrEqual(R.top[1]);
      const c = new Vehicle(s, flat).place(100, 0, 0); let t = 0, t100 = 0;
      for (; t < 15 && !t100; t += 1 / 200) { c.step(1 / 200, { throttle: 1, brake: 0, steer: 0 }); if (c.speed * 3.6 >= 100) t100 = t; }
      expect(t100).toBeGreaterThan(R.zero[0] - 0.7); expect(t100).toBeLessThan(R.zero[1] + 0.7); expect(Math.abs(t100 - f.zeroTo100)).toBeLessThan(0.5);
    });
  }
});
