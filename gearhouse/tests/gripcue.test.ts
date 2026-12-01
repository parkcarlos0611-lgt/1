import { describe, it, expect } from 'vitest';
import { raceSpec } from '../race/cars';
import { Vehicle, tyrePeak } from '../race/vehicle';
import { Track } from '../race/track';
import { gripCue, rumbleOf } from '../ui/gripcue';

const flat = new Track({ name: 'flat', pieces: [{ kind: 'straight', len: 8000, name: 'a' }, { kind: 'arc', radius: 400, turn: 180, name: 'b' }, { kind: 'straight', len: 8000, name: 'c' }, { kind: 'arc', radius: 400, turn: 180, name: 'd' }], start: { x: 0, y: 0, heading: 0 }, width: 30, easing: 30, banking: [], bumps: [], landmarks: [], joints: 12 });
const dt = 1 / 200;

describe('the grip cues against each tyre\'s peak (docs/systems/131 item 3)', () => {
  it('scrubs from 0.6 of the peak to the peak and squeals past it, on a radial and a cross-ply alike', () => {
    for (const id of ['f355', 'mb540k']) { const car = new Vehicle(raceSpec(id), flat).place(300, 0, 20), P = tyrePeak(car.tyre);
      car.load = [4000, 4000, 4000, 4000]; const at = (k: number) => { car.slipA[0] = -Math.atan(Math.tan(P.angle) * k); car.slipX[0] = 0; return gripCue(car, 0); };
      expect(at(0.55).scrub).toBe(0); expect(at(0.8).scrub).toBeCloseTo(0.5, 1); expect(at(1).scrub).toBeCloseTo(1, 1); expect(at(1).amount).toBeCloseTo(0, 2);
      expect(at(1.3).amount).toBeCloseTo(0.5, 1); expect(at(1.7).amount).toBe(1); expect(at(1).front).toBe(true); expect(gripCue(car, 2).front).toBe(false); }
  });
  it('tops the scrub where the tyre\'s side force tops out, in a slow ramp of the steering', () => {
    for (const id of ['f355', 'mb540k']) { const car = new Vehicle(raceSpec(id), flat).place(300, 0, 70 / 3.6); let tF = 0, best = 0, tS = -1;
      for (let t = 0; t < 6; t += dt) { car.step(dt, { throttle: 0.35, brake: 0, steer: Math.min(1.6, t / 3) }); const use = Math.abs(car.tfy[0]!) / (car.muW[0]! * car.load[0]!), k = gripCue(car, 0);
        if (use > best + 1e-4) { best = use; tF = t; } if (tS < 0 && (k.scrub ?? 0) > 0.97) tS = t; }
      if (process.env.LOG) console.log(id, tS.toFixed(2), tF.toFixed(2), best.toFixed(3));
      expect(tS).toBeGreaterThan(0); expect(Math.abs(tS - tF)).toBeLessThan(0.35); }
  });
  it('squeals on a kerb or a painted line off the edge, not on the grass or the gravel', () => {
    const car = new Vehicle(raceSpec('f355'), flat).place(300, 0, 20), P = tyrePeak(car.tyre); car.load = [4000, 4000, 4000, 4000]; car.slipA[0] = -Math.atan(Math.tan(P.angle) * 1.5); car.slipX[0] = 0; car.onGrass[0] = true;
    for (const [kind, sq] of [['kerb', true], ['paint', true], ['grass', false], ['gravel', false]] as const) { (car.offSurf as unknown[])[0] = { kind }; expect(gripCue(car, 0).amount > 0).toBe(sq); } });
  it('rumbles light for the front\'s scrub, heavy for a lock, the ABS, a kerb and a spin', () => {
    const side = (scrub: number, amount = 0, kind: 'side' | 'lock' | 'spin' = 'side') => ({ amount, scrub, kind, load: 1 });
    const base = { kerb: [false, false, false, false], speed: 25, abs: false, t: 0.01 };
    expect(rumbleOf({ ...base, cues: [side(0), side(0), side(0), side(0)] })).toEqual({ strong: 0, weak: 0 });
    const sc = rumbleOf({ ...base, cues: [side(1), side(0), side(0), side(0)] }); expect(sc.weak).toBeGreaterThan(0.1); expect(sc.strong).toBe(0);
    expect(rumbleOf({ ...base, cues: [side(0, 1, 'lock'), side(0), side(0), side(0)] }).strong).toBeGreaterThan(0.4);
    expect(rumbleOf({ ...base, cues: [side(0), side(0), side(0), side(0, 1, 'spin')] }).strong).toBeGreaterThan(0.2);
    expect(rumbleOf({ ...base, abs: true, cues: [side(0), side(0), side(0), side(0)] }).strong).toBeGreaterThan(0.4);
    expect(rumbleOf({ ...base, kerb: [true, false, false, false], cues: [side(0), side(0), side(0), side(0)] }).strong).toBeGreaterThan(0.2);
  });
});
