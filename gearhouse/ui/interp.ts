// The drawn state between physics steps (docs/systems/131 item 2). The physics runs at a fixed 200 Hz; a screen at 60
// or 144 Hz gets three or four, one or two steps a frame in turn, so a car drawn where its last step left it judders.
// Before each step the car's pose is kept; for the frame the car is put, for the drawing alone, part way from that
// pose to the new one (alpha = the accumulator's left-over time over the step), and put back after.
import type { Vehicle } from '../race/vehicle';

type Q = [number, number, number, number];
interface Pose { p: number[]; q: Q; s: number; off: number; zb: number; pitch: number; roll: number; tilt: number; steer: number; sw: number; travel: number[]; camber: number[] }
const take = (c: Vehicle): Pose => ({ p: [...c.p], q: [...c.q] as Q, s: c.s, off: c.off, zb: c.zb, pitch: c.pitch, roll: c.roll, tilt: c.tilt, steer: c.steer, sw: c.sw, travel: [...c.travel], camber: [...c.camber] });
function put(c: Vehicle, o: Pose): void { for (let k = 0; k < 3; k++) c.p[k] = o.p[k]!; c.q = o.q; c.s = o.s; c.off = o.off; c.zb = o.zb; c.pitch = o.pitch; c.roll = o.roll; c.tilt = o.tilt; c.steer = o.steer; c.sw = o.sw;
  for (let i = 0; i < 4; i++) { c.travel[i] = o.travel[i]!; c.camber[i] = o.camber[i]!; } }
const mix = (a: number, b: number, t: number) => a + (b - a) * t;

export class Interp {
  private prev = new WeakMap<Vehicle, Pose>(); private held: [Vehicle, Pose][] = [];
  /** before a physics step: the pose the step starts from */
  keep(c: Vehicle): void { this.prev.set(c, take(c)); }
  /** for the frame's drawing: each car part way (alpha 0..1) from its last step's start to its end; a jump (a reset, a
   *  new lap's distance) drawn where it is now */
  apply(cars: Vehicle[], alpha: number): void { this.restore(); const t = Math.max(0, Math.min(1, alpha));
    for (const c of cars) { const a = this.prev.get(c); if (!a) continue; const b = take(c); this.held.push([c, b]);
      if (Math.hypot(b.p[0]! - a.p[0]!, b.p[1]! - a.p[1]!, b.p[2]! - a.p[2]!) > 3 || Math.abs(b.s - a.s) > 3) continue;
      const d = a.q[0] * b.q[0] + a.q[1] * b.q[1] + a.q[2] * b.q[2] + a.q[3] * b.q[3], sg = d < 0 ? -1 : 1, q = [0, 1, 2, 3].map(k => mix(a.q[k]! * sg, b.q[k]!, t)), l = Math.hypot(...q) || 1;
      put(c, { p: [0, 1, 2].map(k => mix(a.p[k]!, b.p[k]!, t)), q: q.map(v => v / l) as Q, s: mix(a.s, b.s, t), off: mix(a.off, b.off, t), zb: mix(a.zb, b.zb, t), pitch: mix(a.pitch, b.pitch, t), roll: mix(a.roll, b.roll, t), tilt: mix(a.tilt, b.tilt, t),
        steer: mix(a.steer, b.steer, t), sw: mix(a.sw, b.sw, t), travel: a.travel.map((v, i) => mix(v, b.travel[i]!, t)), camber: a.camber.map((v, i) => mix(v, b.camber[i]!, t)) }); } }
  /** the physics' own pose back on every car moved by apply */
  restore(): void { for (const [c, o] of this.held) put(c, o); this.held.length = 0; }
}
