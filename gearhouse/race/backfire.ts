// The exhaust's backfire (docs/systems/128): when the flames and the pops come, worked out from the engine's state each
// frame (pure; the page draws the flames at the tips and plays the pops). Only a running engine fires: off, cranking or
// stalled, nothing. The real triggers only:
//   - lift-off at high revs: the throttle snapped shut from well open above about two thirds of the red line, a pop at
//     once, then a short crackle on the overrun (unburnt fuel lighting in the hot pipe) while the throttle stays shut
//     and the revs stay up;
//   - the upshift's cut: a gear up taken with the throttle open and the revs up (the ignition cut for the change);
//   - anti-lag: the game's turbos have none, so it is left out.
// Opening the throttle never fires (it makes the rich smoke at low revs, a different thing the page handles).
export interface BackfireIn { running: boolean; rpm: number; redline: number; throttle: number; gear: number; dt: number }
export interface BackfireState { thr: number; gear: number; /** the overrun's crackle window left, s */ crackle: number }
export const backfireState = (): BackfireState => ({ thr: 0, gear: 1, crackle: 0 });
/** how strong a pop this frame (0 none, else 0.3..1); the state stepped */
export function backfire(s: BackfireState, u: BackfireIn, rnd: () => number = Math.random): number {
  const r = u.redline > 0 ? u.rpm / u.redline : 0, wasThr = s.thr, wasGear = s.gear; s.thr = u.throttle; s.gear = u.gear;
  if (!u.running) { s.crackle = 0; return 0; }
  let pop = 0;
  if (u.gear > wasGear && wasGear >= 1 && wasThr > 0.6 && r > 0.55) pop = 0.8 + 0.2 * r;                   // the upshift's cut
  if (wasThr > 0.6 && u.throttle < 0.15 && r > 0.65) { pop = Math.max(pop, 1); s.crackle = 0.9; }        // the lift-off
  else if (s.crackle > 0) { s.crackle -= u.dt;
    if (u.throttle > 0.2 || r < 0.45) s.crackle = 0;
    else if (rnd() < 7 * u.dt) pop = Math.max(pop, 0.3 + 0.4 * rnd()); }                                // the overrun's crackle, about seven a second
  return pop; }
