import { describe, it, expect } from 'vitest';
import { raceSpec } from '../race/cars';
import { Vehicle } from '../race/vehicle';
import { Track } from '../race/track';
import { Interp } from '../ui/interp';

const flat = new Track({ name: 'flat', pieces: [{ kind: 'straight', len: 8000, name: 'a' }, { kind: 'arc', radius: 400, turn: 180, name: 'b' }, { kind: 'straight', len: 8000, name: 'c' }, { kind: 'arc', radius: 400, turn: 180, name: 'd' }], start: { x: 0, y: 0, heading: 0 }, width: 30, easing: 30, banking: [], bumps: [], landmarks: [], joints: 12 });
const DT = 1 / 200;

/** the drive's loop (ui/drive.ts frame) at a screen's rate: the car's drawn x each frame, with or without the blend */
function frames(hz: number, blend: boolean): number[] {
  const car = new Vehicle(raceSpec('f355'), flat).place(300, 0, 150 / 3.6), ip = new Interp(), xs: number[] = []; let acc = 0;
  for (let f = 0; f < hz; f++) { acc += 1 / hz; while (acc >= DT) { acc -= DT; ip.keep(car); car.step(DT, { throttle: 0.4, brake: 0, steer: 0 }); }
    if (blend) ip.apply([car], acc / DT); xs.push(car.x); ip.restore(); }
  return xs;
}
const unevenness = (xs: number[]) => { const d = xs.slice(1).map((x, k) => x - xs[k]!).slice(10), m = d.reduce((a, b) => a + b) / d.length; return Math.sqrt(d.reduce((a, b) => a + (b - m) ** 2, 0) / d.length) / m; };

describe('the drawn pose between physics steps (docs/systems/131 item 2)', () => {
  it('moves the car evenly each frame at 60 and 144 Hz, where the last step alone judders', () => {
    for (const hz of [60, 144]) { const raw = unevenness(frames(hz, false)), smooth = unevenness(frames(hz, true));
      expect(raw).toBeGreaterThan(0.1); expect(smooth).toBeLessThan(0.01); }
  });
  it('puts the physics back after the frame, and draws a jump where it lands', () => {
    const car = new Vehicle(raceSpec('f355'), flat).place(300, 0, 30), ip = new Interp(); ip.keep(car); car.step(DT, { throttle: 0, brake: 0, steer: 0 });
    const x = car.x, q = car.q; ip.apply([car], 0.5); expect(car.x).toBeLessThan(x); ip.restore(); expect(car.x).toBe(x); expect(car.q).toEqual(q);
    ip.keep(car); car.place(900, 0, 0); ip.apply([car], 0.5); expect(car.s).toBeCloseTo(900, 3); ip.restore();
  });
});
