// The race AI's driver (docs/systems/133 step 2): a driver model that follows the car's racing line and speed profile
// (race/ai/line.ts, race/ai/profile.ts) through the same controls the player has: steering (a share of the useful
// lock, as the player's input reaches the car), throttle, brake and the gear lever. No help from the physics: the
// car is the same Vehicle the player drives. Steering is pure pursuit on the line with a catch for a slide; the pedals
// follow the profile's planned acceleration with a feedback on the speed, so the braking eases off as the bend comes
// (trail braking, as the profile planned it); the right foot feels the driven wheels' slip against the tyre's peak
// and eases off (traction-limited throttle), the left one feels a wheel locking on a car without anti-lock; the gears
// are changed by hand where the box is manual (up where the next gear pulls harder, down on the brakes while the
// revs allow). Skill (pace, consistency, mistakes) and racecraft live in race/ai/skill.ts and race/ai/craft.ts.
import type { Track } from '../track';
import { usefulLock, tyrePeak, type Vehicle, type Controls } from '../vehicle';
import { torqueAt } from '../cars';
import { racingLine, lineAt, type RacingLine } from './line';
import { carLimits, optimiseLine, speedProfile, type CarLimits, type SpeedProfile } from './profile';
import { lapVariation, type AiSkill } from './skill';

const G = 9.81, DT = 1 / 200;
/** the lines worked out for a track and car (a field of one make shares one) */
const LINES = new Map<string, { L: RacingLine; C: CarLimits }>();
export function lineFor(T: Track, car: Vehicle): { L: RacingLine; C: CarLimits } {
  const c = car.spec, key = JSON.stringify([T.spec.id ?? T.spec.name, T.length, c.mass, c.hp, c.cdA, c.gears, c.final, c.wheelbase, c.frontShare, c.brakeG, c.tech ?? null, car.tyre.mu, car.box.hw]); let e = LINES.get(key);   // by what the line reads: a one-make field shares one let e = LINES.get(key);
  if (!e) { const C = carLimits(car.spec, car.tyre), L = racingLine(T, car.box.hw, C.mu, C.vTop); optimiseLine(T, L, C); e = { L, C }; LINES.set(key, e); if (LINES.size > 24) LINES.delete(LINES.keys().next().value!); }
  return e; }

export class Pilot {
  L: RacingLine | null = null; C: CarLimits | null = null; P: SpeedProfile | null = null;
  /** the offset the racecraft asks for on top of the line (m), as it is now and as wanted */ dev = 0; devWant = 0;
  /** side by side (race/ai/craft.ts): a lane held at a fixed offset from the centre line instead of the line (m; null none), as it is now and as wanted */ lane: number | null = null; laneWant: number | null = null;
  /** a speed the racecraft caps it at (m/s; Infinity none) */ cap = Infinity;
  private prevGear = 1; private lastT = 0; private lastB = 0; private thrK = 1; private brkK = 1; private dwell = 0; private gearUp: number[] = []; private gearWant = 1;
  readonly skill: AiSkill; readonly rnd: () => number = Math.random;
  /** the side of the next bend it is covering (race/ai/craft.ts; 0 none) */ defending = 0;
  /** the race's draws this driver came from (race/race.ts SKILL), kept for the standings and the tests */ dare = 0.7; pace = 1;
  /** the bends it overcooked (stations), one entry a mistake */ readonly mistakesMade: number[] = [];
  /** skill: race/ai/skill.ts (pace the share of grip planned; by default a steady, quick driver who makes no mistakes);
   *  trail: the share of the grip left in a bend it plans to brake with */
  constructor(readonly track: Track, skill: Partial<AiSkill> = {}, seed = 1, public trail = 0.35) {
    this.skill = { pace: 0.88, brake: 0.9, consistency: 1, mistakes: 0, aggression: 0.5, defence: 0.5, ...skill };
    let r = (seed >>> 0) % 2147483647 || 1; (this as { rnd: () => number }).rnd = () => { r = (r * 16807) % 2147483647; return r / 2147483647; }; }
  get grip(): number { return this.skill.pace; }
  /** the profile again: the learned grip times this lap's own variation (race/ai/skill.ts); the first lap is driven at
   *  95 % of the plan (the tyres and the driver warming to the track) */
  plan(gripAt?: Float32Array): void { const n = this.L!.n, v = new Float32Array(n), base = this.P ?? speedProfile(this.L!, this.C!, this.grip, this.skill.brake, undefined, this.trail);
    const z = lapVariation(v, base.ax, this.skill, this.rnd); if (z >= 0) this.mistakesMade.push(z); if (gripAt) for (let i = 0; i < n; i++) v[i] = v[i]! * gripAt[i]!;
    this.P = speedProfile(this.L!, this.C!, this.grip * (this.laps ? 1 : 0.95), this.skill.brake, v, this.trail); }
  /** worked out ahead (the race does it as it sets up, not at the start signal) */
  ready(car: Vehicle): void { if (!this.P) this.prepare(car); }
  private prepare(car: Vehicle): void { const e = lineFor(this.track, car); this.L = e.L; this.C = e.C; this.plan();
    const s = car.spec, g = s.gears; this.gearUp = g.map((r, i) => { if (i === g.length - 1) return s.redline * 0.98;   /* up where the next gear pulls harder at the same speed, at most near the redline */
      const n = g[i + 1]!; for (let rpm = s.torqueRpm; rpm < s.redline * 0.98; rpm += 25) if (torqueAt(s, rpm * n / r) * n > torqueAt(s, rpm) * r) return rpm; return s.redline * 0.98; });
    if ((s.tech?.gearbox ?? 'manual') !== 'auto') car.auto = false; this.gearWant = car.gear; }
  /** learning the track (a practice lap's lesson, kept): where the car runs wide of the line on the outside of a bend
   *  by more than a metre, or the tail steps out, the grip it plans with over the approach and the bend is taken down 3 % at the lap's end;
   *  where it held the line it creeps back (0.5 % a lap) toward its full plan */
  private wide: Float32Array | null = null; gripAt: Float32Array | null = null; private lastS = -1; laps = 0;
  private learn(car: Vehicle, k: number, slide: number): void { const L = this.L!, n = L.n; if (!this.wide) { this.wide = new Float32Array(n); this.gripAt = new Float32Array(n).fill(1); }
    const i = Math.floor(((car.s % this.track.length) + this.track.length) % this.track.length / L.ds) % n, out = -Math.sign(k) * (car.off - this.offAt(car.s));
    if (Math.abs(this.dev) < 0.3 && this.lane === null && Math.abs(k) > 1e-3) this.wide[i] = Math.max(this.wide[i]!, out, slide);
    if (this.lastS >= 0 && car.s < this.lastS - this.track.length / 2) { this.laps++; let changed = false; const g = this.gripAt!;
      for (let j = 0; j < n; j++) if (this.wide[j]! > 1) { for (let q = -60; q <= 15; q++) { const m = (j + q + n) % n; if (g[m]! > 0.8) { g[m] = Math.max(0.8, g[m]! * (q < -45 ? 0.99 : 0.97)); changed = true; } } }
      if (!changed) for (let j = 0; j < n; j++) g[j] = Math.min(1, g[j]! * 1.005);
      this.wide.fill(0); this.plan(g); }
    this.lastS = car.s; }
  /** the line's offset with the racecraft's, at track distance s */
  offAt(s: number): number { const W2 = this.track.spec.width / 2 - 1.2; return Math.max(-W2, Math.min(W2, this.lane ?? lineAt(this.L!, this.L!.off, s) + this.dev)); }
  drive(car: Vehicle): Controls {
    if (!this.P) this.prepare(car); const T = this.track, L = this.L!, P = this.P!, C = this.C!, v = car.speed, s = car.s;
    // the racecraft's offset, moved toward at most 2.5 m/s across (a car's width in under a second)
    { const st = 2.5 * DT; if (this.laneWant !== null) { const at = this.lane ?? this.offAt(s); this.lane = at + Math.max(-st, Math.min(st, this.laneWant - at)); }
      else if (this.lane !== null) { this.dev = this.lane - lineAt(L, L.off, s); this.lane = null; }   // back from the lane: from where it is, toward the line
      this.dev += Math.max(-st, Math.min(st, this.devWant - this.dev)); }
    // ---- steering: pure pursuit on the line, from the rear axle ----
    const ld = 5 + v * 0.32, h = car.yaw, rx = car.x - Math.cos(h) * car.spec.wheelbase * 0.5, ry = car.y - Math.sin(h) * car.spec.wheelbase * 0.5;
    const p = T.point(s + ld, this.offAt(s + ld)), dx = p.x - rx, dy = p.y - ry, a = Math.atan2(dy, dx) - h, al = Math.atan2(Math.sin(a), Math.cos(a));
    let delta = Math.atan(2 * car.spec.wheelbase * Math.sin(al) / Math.max(3, Math.hypot(dx, dy)));
    // the wheels kept within the front tyres' peak of where the front axle is going (as a driver feels the wheel go
    // light): never asked past the peak (it only pushes wide), and in a slide that turns them into it, a catch
    const kLine = lineAt(L, L.k, s), over = car.r - v * kLine, beta = Math.atan2(car.vy, Math.max(5, car.vx)), pk = tyrePeak(car.tyre);
    // the tail out (the rear past its peak, further gone than the front): the wheels turned toward where the front is going
    // (the catch, as the player's steering does with hands off), only a little of the line's wish on top
    const saF = Math.max(Math.abs(car.slipA[0]!), Math.abs(car.slipA[1]!)) / pk.angle, saR = Math.max(Math.abs(car.slipA[2]!), Math.abs(car.slipA[3]!)) / pk.angle;
    if (v > 8 && car.vx > 2) { const bF = Math.atan2(car.vy + car.r * car.wheelAt(0)[0], car.vx), tail = saR > 1.1 && saR > saF + 0.2, aS = pk.angle * (tail ? 0.5 : 1.05);
      delta = bF + Math.max(-aS, Math.min(aS, delta - bF)); }
    // a damper on the yaw: the body turning faster or slower than the line does at this speed
    delta -= (Math.abs(beta) > pk.angle ? 0.15 : 0.06) * (car.r - v * kLine);
    const lock = usefulLock(car.spec, v, car.tyre.mu), most = car.spec.steerLock * Math.PI / 180 / lock;
    // ---- speed: the profile a moment ahead (the feet's lag), its planned acceleration and a feedback on the speed ----
    const ah = s + v * 0.15, vt = Math.min(this.cap, lineAt(L, P.v, ah)), at = lineAt(L, P.ax, ah);
    const res = 0.5 * 1.2 * C.cdA * v * v / C.mass + C.crr * G, aCmd = (vt < this.cap ? at : 0) + 2.5 * (vt - v);
    let throttle = 0, brake = 0; const aE = Math.max(0.5, C.force(v) / C.mass);
    // in a bend near the limit the throttle is never snapped shut (a lift there swings the tail out): it holds a part
    // throttle against the drag unless well over the speed, and the brake only comes in past a margin
    const latUse = Math.abs(kLine) * v * v / (car.tyre.mu * G), bend = latUse > 0.35, hold = bend && vt - v > -2.5 ? Math.min(0.5, res / aE * 0.7) : 0;
    const band = bend ? 1.5 + v * 0.04 : 0.3;   // fast bends: lifting rather than braking
    if (aCmd > -res - band) throttle = Math.max(hold, Math.min(1, (aCmd + res) / aE));
    else brake = Math.max(0, Math.min(1, (-aCmd - res - band) / C.brakeA)) * (v > vt + 3 ? 1 : Math.max(0, Math.min(1, (1 - latUse) / 0.6)));   // on the brakes in a bend only as the turn leaves room
    // the feet's own speed: on and off the pedals in about a fifth of a second (off the throttle slower in a bend)
    { const tu = 6 * DT, td = (bend ? 2.5 : 7) * DT, bu = (bend ? 3 : 8) * DT; throttle = Math.max(this.lastT - td, Math.min(this.lastT + tu, throttle)); brake = Math.min(this.lastB + bu, brake); this.lastT = throttle; this.lastB = brake; }
    // the right foot: the driven wheels spinning past the tyre's peak, or the tail stepping out, and it eases off
    const X = car.spec.tech, spin = Math.max(car.slipX[2]!, car.slipX[3]!, X?.drive ? Math.max(car.slipX[0]!, car.slipX[1]!) : 0);
    // and the front tyres past their peak with the throttle open (pushing wide on the exit): it waits for the front to bite
    this.thrK = Math.max(0.2, Math.min(1, this.thrK + (spin > pk.slip * 1.3 || (saR > 1.3 && (saR > saF || saF > 1.3)) || (saF > 1.05 && throttle > 0.15) ? -5 : 1.5) * DT));
    // the left foot: a front wheel locking (without anti-lock), or the tail going light into the bend, and it lets the pedal up a little
    const lockF = Math.min(car.slipX[0]!, car.slipX[1]!); this.brkK = Math.max(0.35, Math.min(1, this.brkK + ((!X?.abs && lockF < -pk.slip * 1.6) || (saR > 1.15 && saR > saF) ? -6 : 3) * DT));
    this.learn(car, kLine, saR > 1.6 && saR > saF ? 2 : 0);
    // ---- gears by hand (a manual or paddle box) ----
    let gear: number | undefined; if (!car.auto && car.gearboxType !== 'auto') { const g = car.spec.gears, n = g.length, wv = (car.w[0]! + car.w[1]! + car.w[2]! + car.w[3]!) / 4 * car.spec.tyreR; this.dwell -= DT;
      if (!car.shifting && this.dwell <= 0) { const rpmIn = (k: number) => Math.max(0, wv) / car.spec.tyreR * g[k - 1]! * car.spec.final * 30 / Math.PI;
        let w = car.gear; if (v < 3) w = 1;
        else if (car.gear < n && rpmIn(car.gear) > this.gearUp[car.gear - 1]! && throttle > 0.05) w = car.gear + 1;
        else if (car.gear > 1 && Math.abs(beta) < pk.angle * 1.5) { const down = rpmIn(car.gear - 1); if ((brake > 0.05 || (throttle > 0.3 && !bend)) && down < (brake > 0.05 ? car.spec.redline * 0.8 : this.gearUp[car.gear - 2]! * 0.92)) w = car.gear - 1; }
        if (w !== car.gear) { this.dwell = 0.35; this.gearWant = w; } else this.gearWant = car.gear; }
      gear = this.gearWant;
      // heel and toe: on a downshift, while the clutch is out, a blip of throttle brings the revs up to the lower gear's
      // (else the rear wheels take the engine's jolt on the brakes)
      if (car.shifting && car.gear < this.prevGear) { const want = Math.max(0, wv) / car.spec.tyreR * g[car.gear - 1]! * car.spec.final * 30 / Math.PI; if (car.rpm < want - 150) throttle = Math.max(throttle, Math.min(1, (want - car.rpm) / 1500)); }
      if (!car.shifting) this.prevGear = car.gear; }
    return { steer: Math.max(-most, Math.min(most, delta / lock)), throttle: throttle * this.thrK, brake: brake * this.brkK, ...(gear !== undefined ? { gear } : {}) }; }
}
