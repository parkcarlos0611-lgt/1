// The race AI's racecraft (docs/systems/133 step 4): what a driver does about the other cars, set as two wishes the
// driver model (race/ai/pilot.ts) follows through its normal controls: an offset off its racing line (devWant, moved
// toward at 2.5 m/s across) and a speed cap. It looks at the cars around it in the track's own terms (distance along,
// offset across):
// - a car ahead on its line that it is catching: it pulls out to pass, a car's width plus a gap to one side, the
//   inside of the next bend when there is room there (the place to pass is the braking zone), else the side with
//   more room; if neither has room it follows at a gap that shrinks with its aggression;
// - off its line it is slower through a bend (the tighter inside line): its speed is capped by the profile scaled for
//   the offset line's curvature, and the braking for it;
// - a car alongside: it keeps a car's width and a gap from it, whichever side, and if the road is too narrow for that
//   the one a little behind lifts;
// - a car behind that is catching it near a braking zone: it may cover the inside (by its defence; one move, made on
//   the straight, not when the other is already alongside);
// - a car about to lap it (a blue flag): it moves to the other side and lets it by;
// - contact: never steers into a car's width; closing on a car it cannot pass, it brakes to its speed.
import type { Track } from '../track';
import { lineAt } from './line';
import type { Pilot } from './pilot';

/** another car as the racecraft sees it */
export interface Other { s: number; off: number; v: number; hl: number; /** its half width across the track (its body turned to the track counts) */ hw: number; /** distance run in the race (laps × length + s) */ dist: number }
const GAP = 1.0;   // m between two cars side by side

/** the track's next bend within `ahead` m (its side: +1 left, −1 right, 0 none) and how far to it */
function nextBend(T: Track, P: Pilot, s: number, ahead: number): { side: number; d: number } {
  const L = P.L!; for (let d = 0; d <= ahead; d += 6) { const k = lineAt(L, L.k, s + d); if (Math.abs(k) > 1 / 300) return { side: Math.sign(k), d }; } return { side: 0, d: Infinity }; }

/** sets P.devWant and P.cap for this step from the field around `me` */
export function racecraft(T: Track, P: Pilot, me: Other, others: Other[], braking = 7): void {
  if (!P.L || !P.P) return; const L = P.L, Sk = P.skill, W2 = T.spec.width / 2, s = me.s, v = me.v;
  const lo = -W2 + me.hw + 0.3, hi = W2 - me.hw - 0.3, line = (q: number) => lineAt(L, L.off, q), here = line(s);
  let want: number | null = null, cap = Infinity, minOff = lo, maxOff = hi, side = false;
  const bend = nextBend(T, P, s, 260);
  for (const o of others) { const ds = T.gap(s, o.s), need = me.hw + o.hw + GAP, alongside = Math.abs(ds) < me.hl + o.hl + 1;
    if (alongside) {   // a car's width and a gap from it, whichever side it is on: held as a lane, not the line
      if (o.off >= me.off) maxOff = Math.min(maxOff, o.off - need); else minOff = Math.max(minOff, o.off + need);
      side = true; if (ds > 0 && Math.abs(o.off - me.off) < need + 0.3) cap = Math.min(cap, o.v - 1.5);   // squeezed and a little behind: it lifts and tucks in behind
      continue; }
    if (ds > 0 && ds < Math.max(30, (v - o.v) * 3 + 20)) {   // ahead
      const myAt = line(o.s) + P.dev, inWay = Math.abs(o.off - myAt) < need, closing = v - o.v;
      if (!inWay) continue;
      // the places beside it, kept clear of every car near it ahead (two side by side ahead are passed as one)
      const near = others.filter(x => { const dx = T.gap(s, x.s); return dx > 0 && Math.abs(T.gap(o.s, x.s)) < o.hl + x.hl + 8; });
      const clear = (t: number) => t >= lo && t <= hi && near.every(x => Math.abs(t - x.off) >= me.hw + x.hw + GAP - 1e-6);
      const go = closing > 1.5 * (1 - Sk.aggression) || ds < 12;
      let tgt: number | null = null; if (go) { const spots = near.flatMap(x => [x.off + (me.hw + x.hw + GAP), x.off - (me.hw + x.hw + GAP)]).filter(clear);
        // the inside of the next bend first (the braking zone is where to pass), else the nearest to where it is now
        const score = (t: number) => Math.abs(t - me.off) - (bend.side && Math.sign(t - o.off) === bend.side ? 3 : 0);
        for (const t of spots) if (tgt === null || score(t) < score(tgt)) tgt = t; }
      if (tgt !== null) { if (want === null || Math.abs(tgt - here) < Math.abs(want - here)) want = tgt; }
      else { const safe = 5 + v * (0.35 - 0.2 * Sk.aggression); cap = Math.min(cap, Math.max(o.v - 3, o.v + (ds - safe) * 0.8)); }   // follow
      continue; }
    if (ds < 0 && ds > -60) {   // behind
      const lapping = o.dist > me.dist + T.length * 0.5;
      if (lapping && o.v > v - 2) { const away = o.off >= me.off ? -1 : 1; want = Math.max(lo, Math.min(hi, o.off + away * (need + 0.5))); continue; }   // blue flag: aside, the other side
      if (o.v > v + 1 && ds > -40 && bend.d < 200 && Math.abs(lineAt(L, L.k, s)) < 1 / 400 && P.defending !== bend.side && P.rnd() < Sk.defence * 0.02) P.defending = bend.side;   // a move to cover the inside, once
    } }
  // covering the inside until the bend comes; then back to the line
  if (P.defending && want === null) { if (bend.d > 25 && bend.side === P.defending) want = bend.side > 0 ? Math.min(hi, Math.max(here, hi - 1)) : Math.max(lo, Math.min(here, lo + 1)); else P.defending = 0; }
  let target = want ?? here; target = Math.max(minOff, Math.min(maxOff, target)); if (minOff > maxOff) target = (minOff + maxOff) / 2;
  if (side) { P.laneWant = target; P.devWant = 0; } else { P.laneWant = null; P.devWant = target - here; }
  // off the line through a bend: the offset line's curvature k/(1 − k Δ) asks for less speed on the inside
  if (Math.abs(P.dev) > 0.5 || Math.abs(P.devWant) > 0.5) { const D = Math.abs(P.dev) > Math.abs(P.devWant) ? P.dev : P.devWant;
    for (let d = 0; d <= Math.min(200, v * v / (2 * braking) + 30); d += 8) { const k = lineAt(L, L.k, s + d), f = 1 - k * D; if (f >= 1) continue;
      const vb = lineAt(L, P.P.v, s + d) * Math.sqrt(Math.max(0.3, f)); cap = Math.min(cap, Math.sqrt(vb * vb + 2 * braking * d)); } }
  P.cap = cap; }
