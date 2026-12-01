// The speed profile (docs/systems/133 step 1): how fast a car can go at each station of its racing line, from that
// car's own figures: its tyres' grip (with the downforce its wings, floor and venturis add at speed, and the bank's
// tilt and a crest's lightness), its engine through its gears against its drag and rolling resistance, its traction
// on the driven wheels, its brakes. A point mass on a friction ellipse: the cornering limit at each station, then a
// pass forward (what the engine can add, sharing the grip with the turn) and a pass backward (what the brakes can
// take off, sharing likewise: trail braking falls out of it), the lower of the three kept. The same numbers give the
// planned longitudinal acceleration the driver model follows, and the ideal lap time.
import { torqueAt, type RaceSpec } from '../cars';
import type { Tyre } from '../vehicle';
import { shape, type RacingLine } from './line';
import type { Track } from '../track';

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
  const raw = (v: number) => { let best = 0; for (const g of gears) { const rpm = Math.max(spec.launchRpm ?? spec.torqueRpm * 0.6, v / R * g * spec.final * 30 / Math.PI); if (rpm > red) continue; best = Math.max(best, torqueAt(spec, rpm) * g * spec.final * eff / R); } return best; };
  // tabulated every quarter metre a second (the profile asks it at every station)
  const tab = new Float32Array(801); for (let q = 0; q <= 800; q++) tab[q] = raw(q / 4);
  const force = (v: number) => { const t = Math.max(0, Math.min(799.999, v * 4)), q = Math.floor(t), f = t - q; return tab[q]! * (1 - f) + tab[q + 1]! * f; };
  // the top speed where the engine's push meets the drag
  let vTop = 5; for (let v = 5; v < 150; v += 0.5) { const drag = 0.5 * RHO * (spec.cdA + (X?.wing && v * 3.6 > X.wing.up ? X.wing.cdA : 0) + (X?.underbody?.cdA ?? 0)) * v * v + spec.crr * spec.mass * G; if (force(v) > drag) vTop = v; else break; }
  return { mass: spec.mass, mu: tyre.mu, clA: body, wingUp: X?.wing ? X.wing.up / 3.6 : Infinity, wingClA: X?.wing?.clA ?? 0, cdA: spec.cdA + (X?.underbody?.cdA ?? 0), crr: spec.crr,
    brakeA: spec.brakeG * G, driven: awd ? 1 : 1 - spec.frontShare, cgH: spec.cgH, wheelbase: spec.wheelbase, rwd: !awd || front < 0.5, force, vTop }; }

/** the downforce at v, per unit mass (m/s²) */
const down = (C: CarLimits, v: number) => 0.5 * RHO * (C.clA + (v > C.wingUp ? C.wingClA : 0)) * v * v / C.mass;
const drag = (C: CarLimits, v: number) => 0.5 * RHO * C.cdA * v * v / C.mass + C.crr * G;

export interface SpeedProfile { /** the speed at each station (m/s) */ v: Float32Array; /** the planned acceleration along the line (m/s², braking −) */ ax: Float32Array; /** the cornering limit alone */ vc: Float32Array; /** one lap's time on the profile (s) */ lap: number; }
/** the profile on line L for car C, using `grip` of the tyres' grip (per station: `gripAt` multiplies it, a driver's
 *  per-corner confidence), `brake` of the brakes, `trail` of the grip left in a bend for braking */
export function speedProfile(L: RacingLine, C: CarLimits, grip = 1, brake = 1, gripAt?: Float32Array, trail = 1): SpeedProfile {
  const n = L.n, vc = new Float32Array(n), v = new Float32Array(n), ax = new Float32Array(n);
  const mu = (i: number) => C.mu * grip * (gripAt ? gripAt[i]! : 1);
  // the normal acceleration pressing the tyres, and what the turn takes across the road, at speed u
  const nrm = (i: number, u: number) => Math.max(0.5, G * Math.cos(L.tilt[i]!) + u * u * Math.abs(L.k[i]!) * Math.sin(L.tilt[i]!) + down(C, u) + u * u * L.kv[i]!);
  const lat = (i: number, u: number) => Math.abs(u * u * Math.abs(L.k[i]!) * Math.cos(L.tilt[i]!) - G * Math.sin(L.tilt[i]!));
  // the cornering limit in closed form: u²(|k| cos θ − μ|k| sin θ − μ c − μ kv) = g (sin θ + μ cos θ), c the downforce per u²
  // (with the wing up if the answer is over the speed it rises at)
  for (let i = 0; i < n; i++) { const m = mu(i), k = Math.abs(L.k[i]!), th = L.tilt[i]!, ct = Math.cos(th), st = Math.sin(th), num = G * (st + m * ct);
    const solve = (c: number) => { const den = k * ct - m * k * st - m * c - m * L.kv[i]!; return den <= 1e-9 ? C.vTop : Math.min(C.vTop, Math.sqrt(Math.max(0, num) / den)); };
    let u = solve(0.5 * RHO * C.clA / C.mass); if (u > C.wingUp) u = Math.max(C.wingUp, solve(0.5 * RHO * (C.clA + C.wingClA) / C.mass));
    vc[i] = Math.max(3, u); }
  // what the tyres have left along the line once the turn has taken its share
  const along = (i: number, u: number) => { const N = mu(i) * nrm(i, u), y = Math.min(N, lat(i, u)); return Math.sqrt(Math.max(0, N * N - y * y)); };
  const accel = (i: number, u: number) => { const tyre = along(i, u) * (C.driven + (C.rwd ? 0.5 * C.cgH / C.wheelbase : 0)); return Math.min(tyre, C.force(u) / C.mass) - drag(C, u); };
  // trail: the share of the ellipse the brakes may use while the car turns (1 all of it; less for a car that grows loose on the brakes in a bend)
  const decel = (i: number, u: number) => { const N = mu(i) * nrm(i, u), y = Math.min(1, lat(i, u) / N); return Math.min(along(i, u) * (1 - (1 - trail) * y), C.brakeA * brake) + drag(C, u); };
  let i0 = 0; for (let i = 1; i < n; i++) if (vc[i]! < vc[i0]!) i0 = i;
  v.set(vc);
  // forward from the slowest point, then backward from it, each once round
  for (let k = 0; k < n; k++) { const i = (i0 + k) % n, j = (i + 1) % n, u = v[i]!; v[j] = Math.min(v[j]!, Math.sqrt(Math.max(0, u * u + 2 * L.seg[i]! * Math.max(0, accel(i, u))))); }
  for (let k = 0; k < n; k++) { const j = (i0 - k + n) % n, i = (j - 1 + n) % n, u = v[j]!; v[i] = Math.min(v[i]!, Math.sqrt(u * u + 2 * L.seg[i]! * decel(j, u))); }
  let lap = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n; ax[i] = (v[j]! ** 2 - v[i]! ** 2) / (2 * Math.max(0.1, L.seg[i]!)); lap += 2 * L.seg[i]! / (v[i]! + v[j]!); }
  return { v, ax, vc, lap }; }

/** the line made quicker for car C (docs/systems/133 step 1): the minimum-curvature line spreads a hairpin's turn into
 *  the straights and runs it tighter at the apex than the time-best line does, so it is worked on by trial: a smooth
 *  bump of offset (a cosine window 10 to 60 stations long, up to 1.5 m) laid on at random, kept if the profile's lap is
 *  quicker. Seeded, so the same car on the same track gets the same line. */
export function optimiseLine(T: Track, L: RacingLine, C: CarLimits, trials = 500, grip = 1, seed = 7): SpeedProfile {
  let r = seed; const rnd = () => { r = (r * 16807) % 2147483647; return r / 2147483647; };
  let best = speedProfile(L, C, grip); const n = L.n, save = new Float32Array(n);
  // trials where the profile is slowest (the bends) more often: a station drawn by how far under the top speed it runs
  const wgt = new Float32Array(n); let tot = 0; for (let i = 0; i < n; i++) { tot += 0.05 + Math.max(0, 1 - best.v[i]! / C.vTop) ** 2; wgt[i] = tot; }
  const pick = () => { const x = rnd() * tot; let lo = 0, hi = n - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (wgt[m]! < x) lo = m + 1; else hi = m; } return lo; };
  for (let t = 0; t < trials; t++) { const c = pick(), h = 5 + Math.floor(rnd() * 26), a = (rnd() * 2 - 1) * (0.3 + rnd() * 1.2);
    for (let q = -h; q <= h; q++) { const i = (c + q + n) % n; save[i] = L.off[i]!; L.off[i] = Math.max(L.lo[i]!, Math.min(L.hi[i]!, L.off[i]! + a * 0.5 * (1 + Math.cos(Math.PI * q / h)))); }
    shape(T, L, c - h, c + h); const P = speedProfile(L, C, grip);
    if (P.lap < best.lap - 1e-4) best = P; else { for (let q = -h; q <= h; q++) { const i = (c + q + n) % n; L.off[i] = save[i]!; } shape(T, L, c - h, c + h); } }
  return best; }
