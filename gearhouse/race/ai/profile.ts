// The speed profile (docs/systems/133 step 1): how fast a car can go at each station of its racing line, from that
// car's own figures: its tyres' grip (with the downforce its wings, floor and venturis add at speed, and the bank's
// tilt and a crest's lightness), its engine through its gears against its drag and rolling resistance, its traction
// on the driven wheels, its brakes. A point mass on a friction ellipse: the cornering limit at each station, then a
// pass forward (what the engine can add, sharing the grip with the turn) and a pass backward (what the brakes can
// take off, sharing likewise: trail braking falls out of it), the lower of the three kept. The same numbers give the
// planned longitudinal acceleration the driver model follows, and the ideal lap time.
import { torqueAt, type RaceSpec } from '../cars';
import type { Tyre } from '../vehicle';
import type { RacingLine } from './line';

const G = 9.81, RHO = 1.2;
/** a car's figures as the profile reads them */
export interface CarLimits {
  mass: number; mu: number; /** the downforce's lift area at full speed (m², the wing up) */ clA: number; /** the speed (m/s) the wing rises over */ wingUp: number; wingClA: number;
  cdA: number; crr: number; brakeA: number; /** share of the weight on the driven wheels */ driven: number; cgH: number; wheelbase: number; rwd: boolean;
  /** the most the engine can push at speed v (N), the best gear for it */ force(v: number): number; vTop: number;
}
/** the limits of a car from its spec and tyres */
export function carLimits(spec: RaceSpec, tyre: Tyre): CarLimits {
  const X = spec.tech;
  const body = (X?.wing?.body ?? 0) + (X?.ground?.clA ?? 0) + (X?.underbody?.clA ?? 0) + (X?.aero ? X.aero.clF + X.aero.clR : 0);
  const awd = !!X?.drive, front = X?.drive?.vary ? X.drive.front + (X.drive.vary.max - X.drive.front) * 0.5 : X?.drive?.front ?? 0;
  const gears = spec.gears, R = spec.tyreR, eff = spec.eff, red = spec.redline * 0.99;
  const force = (v: number) => { let best = 0; for (const g of gears) { const rpm = Math.max(spec.launchRpm ?? spec.torqueRpm * 0.6, v / R * g * spec.final * 30 / Math.PI); if (rpm > red) continue; best = Math.max(best, torqueAt(spec, rpm) * g * spec.final * eff / R); } return best; };
  // the top speed where the engine's push meets the drag
  let vTop = 5; for (let v = 5; v < 150; v += 0.5) { const drag = 0.5 * RHO * (spec.cdA + (X?.wing && v * 3.6 > X.wing.up ? X.wing.cdA : 0) + (X?.underbody?.cdA ?? 0)) * v * v + spec.crr * spec.mass * G; if (force(v) > drag) vTop = v; else break; }
  return { mass: spec.mass, mu: tyre.mu, clA: body, wingUp: X?.wing ? X.wing.up / 3.6 : Infinity, wingClA: X?.wing?.clA ?? 0, cdA: spec.cdA + (X?.underbody?.cdA ?? 0), crr: spec.crr,
    brakeA: spec.brakeG * G, driven: awd ? 1 : 1 - spec.frontShare, cgH: spec.cgH, wheelbase: spec.wheelbase, rwd: !awd || front < 0.5, force, vTop }; }

/** the downforce at v, per unit mass (m/s²) */
const down = (C: CarLimits, v: number) => 0.5 * RHO * (C.clA + (v > C.wingUp ? C.wingClA : 0)) * v * v / C.mass;
const drag = (C: CarLimits, v: number) => 0.5 * RHO * C.cdA * v * v / C.mass + C.crr * G;

export interface SpeedProfile { /** the speed at each station (m/s) */ v: Float32Array; /** the planned acceleration along the line (m/s², braking −) */ ax: Float32Array; /** the cornering limit alone */ vc: Float32Array; /** one lap's time on the profile (s) */ lap: number; }
/** the profile on line L for car C, using `grip` of the tyres' grip (per station: `gripAt` multiplies it, a driver's
 *  per-corner confidence), `brake` of the brakes */
export function speedProfile(L: RacingLine, C: CarLimits, grip = 1, brake = 1, gripAt?: Float32Array): SpeedProfile {
  const n = L.n, vc = new Float32Array(n), v = new Float32Array(n), ax = new Float32Array(n);
  const mu = (i: number) => C.mu * grip * (gripAt ? gripAt[i]! : 1);
  // the normal acceleration pressing the tyres, and what the turn takes across the road, at speed u
  const nrm = (i: number, u: number) => Math.max(0.5, G * Math.cos(L.tilt[i]!) + u * u * Math.abs(L.k[i]!) * Math.sin(L.tilt[i]!) + down(C, u) + u * u * L.kv[i]!);
  const lat = (i: number, u: number) => Math.abs(u * u * Math.abs(L.k[i]!) * Math.cos(L.tilt[i]!) - G * Math.sin(L.tilt[i]!));
  for (let i = 0; i < n; i++) { let u = C.vTop; if (lat(i, u) > mu(i) * nrm(i, u)) { let a = 0, b = u; for (let q = 0; q < 40; q++) { const m = (a + b) / 2; if (lat(i, m) <= mu(i) * nrm(i, m)) a = m; else b = m; } u = a; }
    vc[i] = Math.max(3, u); }
  // what the tyres have left along the line once the turn has taken its share
  const along = (i: number, u: number) => { const N = mu(i) * nrm(i, u), y = Math.min(N, lat(i, u)); return Math.sqrt(Math.max(0, N * N - y * y)); };
  const accel = (i: number, u: number) => { const tyre = along(i, u) * (C.driven + (C.rwd ? 0.5 * C.cgH / C.wheelbase : 0)); return Math.min(tyre, C.force(u) / C.mass) - drag(C, u); };
  const decel = (i: number, u: number) => Math.min(along(i, u), C.brakeA * brake) + drag(C, u);
  let i0 = 0; for (let i = 1; i < n; i++) if (vc[i]! < vc[i0]!) i0 = i;
  v.set(vc);
  // forward from the slowest point, then backward from it, each once round
  for (let k = 0; k < n; k++) { const i = (i0 + k) % n, j = (i + 1) % n, u = v[i]!; v[j] = Math.min(v[j]!, Math.sqrt(Math.max(0, u * u + 2 * L.seg[i]! * Math.max(0, accel(i, u))))); }
  for (let k = 0; k < n; k++) { const j = (i0 - k + n) % n, i = (j - 1 + n) % n, u = v[j]!; v[i] = Math.min(v[i]!, Math.sqrt(u * u + 2 * L.seg[i]! * decel(j, u))); }
  let lap = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n; ax[i] = (v[j]! ** 2 - v[i]! ** 2) / (2 * Math.max(0.1, L.seg[i]!)); lap += 2 * L.seg[i]! / (v[i]! + v[j]!); }
  return { v, ax, vc, lap }; }
