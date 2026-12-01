// The grip's cues (docs/systems/131 item 3): what a tyre's sound and a gamepad's rumble say, read against that tyre's
// own peak (race/vehicle.ts tyrePeak), so the scrub and the squeal come at the same point of the curve on every car:
// the scrub rising from 0.6 of the peak's slip to the peak, the squeal from the peak to 1.6 times it. The front and the
// rear sound apart (ui/sound.ts: a lower, duller scrub for the front pushing wide, a higher squeal for the rear).
import { tyrePeak, type Vehicle } from '../race/vehicle';
import type { Skid } from './sound';

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
/** wheel i's combined slip against its tyre's peak (1 at the peak) */
export function slipOfPeak(c: Vehicle, i: number): number { const t = c.tyre, P = tyrePeak(t); return Math.hypot(Math.tan(c.slipA[i]!) / t.peakAngle, c.slipX[i]! / t.peakSlip) / P.sg; }
/** a wheel off the track's edge on something hard (a kerb, a painted line): it still squeals (ui/sound.ts chops it on the kerb) */
const hard = (c: Vehicle, i: number) => { const k = (c.offSurf[i] as { kind?: string } | null)?.kind; return k === 'kerb' || k === 'paint'; };
/** wheel i's cue: the squeal (0..1, as the marks), the scrub under it, how it slips, its load against a quarter of the car */
export function gripCue(c: Vehicle, i: number): Skid { if (c.airborne[i] || (c.onGrass[i] && !hard(c, i))) return { amount: 0, kind: 'side', load: 0, front: i < 2 };
  const g = slipOfPeak(c, i), sx = c.slipX[i]!, a = clamp01((g - 1) / 0.6);
  return { amount: a, scrub: clamp01((g - 0.6) / 0.4) * (1 - a), kind: sx < -0.3 ? 'lock' : sx > 0.3 ? 'spin' : 'side', load: Math.min(1.5, c.load[i]! / (c.spec.mass * 9.81 / 4)), front: i < 2 }; }

/** what the rumble reads each frame */
export interface RumbleIn { cues: Skid[]; /** each wheel on a kerb */ kerb: boolean[]; speed: number; abs: boolean; /** seconds, for the pulses */ t: number }
/** a gamepad's two motors (0..1): the light (high-frequency) one for the scrub and a front squeal, the heavy one for a
 *  lock-up (or the ABS's pulse), the kerb's drumming, a wheel spinning; pure */
export function rumbleOf(o: RumbleIn): { strong: number; weak: number } {
  const front = Math.max(o.cues[0]?.scrub ?? 0, o.cues[1]?.scrub ?? 0), frontSq = Math.max(o.cues[0]?.amount ?? 0, o.cues[1]?.amount ?? 0);
  let weak = 0.18 * front + 0.3 * frontSq, strong = 0;
  for (const k of o.cues) { if (k.kind === 'lock') strong = Math.max(strong, 0.55 * k.amount); if (k.kind === 'spin') strong = Math.max(strong, 0.35 * k.amount); }
  if (o.abs && o.speed > 2) strong = Math.max(strong, Math.sin(o.t * 2 * Math.PI * 12) > 0 ? 0.5 : 0.1);   // the pump's pulse
  if (o.kerb.some(Boolean) && o.speed > 3) { const beat = Math.sin(o.t * 2 * Math.PI * o.speed / 1.0) > 0 ? 1 : 0.3; strong = Math.max(strong, 0.4 * beat * Math.min(1, o.speed / 20)); weak = Math.max(weak, 0.2); }
  return { strong: clamp01(strong), weak: clamp01(weak) }; }

interface Actuator { playEffect?(kind: string, p: { duration: number; strongMagnitude: number; weakMagnitude: number; startDelay?: number }): Promise<unknown>; reset?(): Promise<unknown> }
/** the rumble on a pad (the Gamepad API's vibrationActuator, where the browser has one): a short effect renewed while
 *  something is felt, stopped when nothing is */
export class Rumble { on = true; private lastT = -1; private still = true;
  feel(pad: Gamepad | null | undefined, m: { strong: number; weak: number }, now: number): void {
    const act = (pad as unknown as { vibrationActuator?: Actuator } | null | undefined)?.vibrationActuator; if (!act?.playEffect) return;
    const quiet = !this.on || (m.strong < 0.02 && m.weak < 0.02);
    if (quiet) { if (!this.still) { this.still = true; void act.reset?.()?.catch(() => {}); } return; }
    if (now - this.lastT < 0.05) return; this.lastT = now; this.still = false;
    void act.playEffect('dual-rumble', { duration: 90, strongMagnitude: m.strong, weakMagnitude: m.weak })?.catch(() => {}); }
}
