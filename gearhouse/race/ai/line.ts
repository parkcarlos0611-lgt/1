// The racing line (docs/systems/133 step 1): a path across the track worked out once per track and car, as offsets
// from the centre line at stations every DS metres. On level ground it is the minimum-curvature line (out wide before
// a bend, the inside at its apex, out wide on the exit), found by relaxing each station toward where its neighbours'
// second differences vanish, within the edges less the car's half width and a margin. On a banking it rides at the
// height where the bank gives the most speed with the least climb (what the old driver did), and the relaxation joins
// the two smoothly. The line's curvature and bank tilt per station feed the speed profile (race/ai/profile.ts).
import type { Track } from '../track';

export const DS = 2;   // m between stations
export interface RacingLine {
  /** stations: n per lap; at station i the track's s is i * DS */ n: number; ds: number;
  /** the offset (m, + left) from the centre line */ off: Float32Array;
  /** the line's points in the world */ x: Float32Array; y: Float32Array;
  /** its signed curvature (1/m, + left), its length from station i to i + 1 (m) */ k: Float32Array; seg: Float32Array;
  /** the bank's tilt at the line toward the bend's inside (rad, + helps), the road's vertical curvature along it (1/m, crest −) */ tilt: Float32Array; kv: Float32Array;
  /** the edges the line may use (m): within them the car's half width and a margin */ lo: Float32Array; hi: Float32Array;
  /** the centre line's points and its normals (to the left) at the stations */ cx: Float32Array; cy: Float32Array; nx: Float32Array; ny: Float32Array;
}

/** the curvature through three points (signed, + turning left) */
export function curv3(ax: number, ay: number, bx: number, by: number, cx: number, cy: number): number {
  const ux = bx - ax, uy = by - ay, vx = cx - bx, vy = cy - by, wx = cx - ax, wy = cy - ay, cr = ux * vy - uy * vx, d = Math.hypot(ux, uy) * Math.hypot(vx, vy) * Math.hypot(wx, wy);
  return d > 1e-9 ? 2 * cr / d : 0; }

/** the offsets a banking asks for at each station (NaN where the road is level): for a car that turns with `mu` and
 *  tops out at vTop (m/s), the lowest height on the bank where it may carry 98 % of the most the bank allows here */
function bankHeights(T: Track, n: number, mu: number, vTop: number, lo: Float32Array, hi: Float32Array): Float32Array {
  const G = 9.81, want = new Float32Array(n).fill(NaN);
  for (let i = 0; i < n; i++) { const s = i * DS, bk = T.bankAt(s); if (!bk.b) continue; const k = Math.abs(T.at(s).k), side = T.at(s).k >= 0 ? 1 : -1; if (k < 1e-5) { want[i] = 0; continue; }
    const at = (o: number) => { const th = Math.atan(-side * T.slope(s, o).across), kk = k / Math.max(0.2, 1 - side * k * o), den = kk * (Math.cos(th) - mu * Math.sin(th)); return den <= 0 ? vTop : Math.min(vTop, Math.sqrt(G * (Math.sin(th) + mu * Math.cos(th)) / den)); };
    let vMax = 0; for (let o = lo[i]!; o <= hi[i]!; o += 0.5) vMax = Math.max(vMax, at(o));
    let best = 0, bh = Infinity; for (let o = lo[i]!; o <= hi[i]!; o += 0.5) { if (at(o) < vMax * 0.98) continue; const h = T.bank(s, o); if (h < bh) { bh = h; best = o; } }
    want[i] = best * bk.f; }
  // eased in and out along a long stretch (a driver climbs before the banking, not on it)
  const out = new Float32Array(n).fill(NaN), h = 60;   // stations (120 m) either side
  for (let i = 0; i < n; i++) { let a = 0, c = 0, any = false; for (let j = -h; j <= h; j += 2) { const w = want[(i + j + n) % n]!; if (Number.isNaN(w)) { c++; continue; } a += w; c++; any = true; } if (any) out[i] = a / c; }
  return out; }

/** the racing line for a car `halfWidth` m wide (half), keeping `margin` m from the edges; `mu` and `vTop` choose its
 *  height on a banking */
export function racingLine(T: Track, halfWidth: number, mu = 1, vTop = 80, margin = 0.6): RacingLine {
  const n = Math.floor(T.length / DS), W2 = T.spec.width / 2, lim = Math.max(0, W2 - halfWidth - margin);
  const lo = new Float32Array(n).fill(-lim), hi = new Float32Array(n).fill(lim), off = new Float32Array(n);
  const cx = new Float32Array(n), cy = new Float32Array(n), nx = new Float32Array(n), ny = new Float32Array(n);
  for (let i = 0; i < n; i++) { const p = T.at(i * DS); cx[i] = p.x; cy[i] = p.y; nx[i] = -Math.sin(p.h); ny[i] = Math.cos(p.h); }
  const bank = T.spec.banking.length ? bankHeights(T, n, mu, vTop, lo, hi) : null;
  if (bank) for (let i = 0; i < n; i++) { const b = bank[i]!; if (Number.isNaN(b)) continue; const f = T.bankAt(i * DS).f; if (f > 0.05) { lo[i] = Math.max(lo[i]!, b - 1.5); hi[i] = Math.min(hi[i]!, b + 1.5); off[i] = b; } }
  // relax: each station toward the point where the line's second difference (over stride m) is least
  const X = (i: number) => cx[i]! + nx[i]! * off[i]!, Y = (i: number) => cy[i]! + ny[i]! * off[i]!;
  for (const [m, iters] of [[24, 120], [12, 160], [6, 200], [3, 240], [1, 300]] as const) for (let it = 0; it < iters; it++) for (let i = 0; i < n; i++) {
    const a = (i - 2 * m + 2 * n) % n, b = (i - m + n) % n, c = (i + m) % n, d = (i + 2 * m) % n;
    const tx = (4 * (X(b) + X(c)) - X(a) - X(d)) / 6, ty = (4 * (Y(b) + Y(c)) - Y(a) - Y(d)) / 6;
    const o = off[i]! + ((tx - X(i)) * nx[i]! + (ty - Y(i)) * ny[i]!) * 0.9; off[i] = Math.max(lo[i]!, Math.min(hi[i]!, o)); }
  const L: RacingLine = { n, ds: DS, off, x: new Float32Array(n), y: new Float32Array(n), k: new Float32Array(n), seg: new Float32Array(n), tilt: new Float32Array(n), kv: new Float32Array(n), lo, hi, cx, cy, nx, ny };
  shape(T, L); return L; }

/** the line's points, curvature, segment lengths, tilt and crests from its offsets (over stations i0..i1, wrapping; all by default) */
export function shape(T: Track, L: RacingLine, i0 = 0, i1 = L.n - 1): void {
  const { n, off, x, y, k, seg, tilt, kv, cx, cy, nx, ny } = L, banked = T.spec.banking.length > 0, w = (i: number) => ((i % n) + n) % n;
  for (let q = i0 - 4; q <= i1 + 4; q++) { const i = w(q); x[i] = cx[i]! + nx[i]! * off[i]!; y[i] = cy[i]! + ny[i]! * off[i]!; }
  const raw = (i: number) => { const a = w(i - 2), c = w(i + 2); return curv3(x[a]!, y[a]!, x[i]!, y[i]!, x[c]!, y[c]!); };
  for (let q = i0 - 1; q <= i1 + 1; q++) { const i = w(q), j = w(i + 1); seg[i] = Math.hypot(x[j]! - x[i]!, y[j]! - y[i]!);
    k[i] = (raw(w(i - 1)) + 2 * raw(i) + raw(w(i + 1))) / 4;   // a little smoothing (the stations' rounding)
    const s = i * L.ds, side = k[i]! >= 0 ? 1 : -1, e = 6;
    if (banked) { tilt[i] = Math.atan(-side * T.slope(s, off[i]!).across); let v = 0; for (const o of [off[i]! - 2, off[i]!, off[i]! + 2]) { const hz = (z: number) => T.bank(z, o); v = Math.min(v, (hz(s + e) - 2 * hz(s) + hz(s - e)) / (e * e)); } kv[i] = v; } } }

/** the line's offset at track distance s (interpolated, wraps) */
export function lineOff(L: RacingLine, s: number): number { const n = L.n, t = (((s / L.ds) % n) + n) % n, i = Math.floor(t), f = t - i; return L.off[i]! * (1 - f) + L.off[(i + 1) % n]! * f; }
/** a station's value at track distance s (interpolated, wraps) */
export function lineAt(L: RacingLine, a: Float32Array, s: number): number { const n = L.n, t = (((s / L.ds) % n) + n) % n, i = Math.floor(t), f = t - i; return a[i]! * (1 - f) + a[(i + 1) % n]! * f; }
