// The lamps a car drives with (docs/systems/127 §4): the dipped and the high beam, the turn signals (front, rear and the
// side or mirror repeaters, blinking together, cancelled when the wheel comes back), the hazard lamps, and the slots
// that tie each role to the car's own lamp meshes. Pure: the drive steps it (ui/drive.ts), the renderer lights what it
// says (render/live/renderer.ts: the beams, the lenses), the HUD shows the tell-tales (ui/hud).
//
// A lamp slot (LampSlot) is how a car's lamp meshes plug in: a role, a side, and the mesh parts that are that lamp. A
// mesh may bring its own (Mesh.lampSlots); without them they are found by the parts' names and colours (lampSlotsOf):
// a lens part named for an indicator, a turn lamp, a side marker or a repeater, or an amber lens, is a turn signal;
// the renderer's own lamp finding (render/live/gpu.ts lampFaces) marks those lenses as turn lamps (flag 3) the same way.
import { KINDS, type Mesh, type V } from './mesh';

/** what a lamp does */
export type LampRole = 'low' | 'high' | 'tail' | 'brake' | 'reverse' | 'fog' | 'turnF' | 'turnR' | 'repeater';
/** one lamp of the car: its role, its side (1 left, -1 right, 0 the middle), the mesh parts that are it and, for a head
 *  lamp, where it shines from (mm, the mesh's axes) */
export interface LampSlot { role: LampRole; side: 1 | -1 | 0; parts: readonly string[]; at?: V }
/** the names that make a lens a turn signal, and an amber colour */
export const TURN_NAME = /indicator|turn|marker|repeater|blinker|winker/i;
export const isAmber = (r: number, g: number, b: number): boolean => r > 170 && g > 90 && g < 185 && b < 90 && r - g > 40;
/** a mesh's lamp slots: its own, or found from its lens parts (a part on both sides gives a slot a side) */
export function lampSlotsOf(M: Mesh): LampSlot[] { if (M.lampSlots) return M.lampSlots;
  const L = KINDS.indexOf('lens'), G = KINDS.indexOf('glass'), seen = new Map<string, LampSlot>();
  for (let t = 0; t < M.n; t++) { if (M.kind[t] !== L && M.kind[t] !== G) continue; const nm = M.names?.[M.part[t]!] ?? '', q = t * 9, x = (M.pos[q]! + M.pos[q + 3]! + M.pos[q + 6]!) / 3, y = (M.pos[q + 1]! + M.pos[q + 4]! + M.pos[q + 7]!) / 3;
    const amber = M.kind[t] === L && isAmber(M.col[t * 3]!, M.col[t * 3 + 1]!, M.col[t * 3 + 2]!), red = M.kind[t] === L && M.col[t * 3]! > 140 && M.col[t * 3 + 1]! < 110;
    const role: LampRole | null = /repeater/i.test(nm) ? 'repeater' : TURN_NAME.test(nm) || amber ? (/marker/i.test(nm) ? 'repeater' : x > M.length / 2 ? 'turnR' : 'turnF') : red || /tail|stop/i.test(nm) ? 'tail' : M.kind[t] === L || /^(lens|lamps?|headlamps?|headLamp)$/i.test(nm) ? (x < M.length / 2 ? 'low' : 'tail') : null;
    if (!role) continue; const side: 1 | -1 | 0 = Math.abs(y) < 60 ? 0 : y > 0 ? 1 : -1, key = `${role}|${side}|${nm}`; if (!seen.has(key)) seen.set(key, { role, side, parts: [nm] }); }
  return [...seen.values()]; }

/** the driver's lamp switches and the blinker's own state */
export interface LampState { /** the dipped beam (the lamps on) */ low: boolean; /** the high beam (on top of the dipped; a flash while held) */ high: boolean; flash: boolean;
  /** the turn signal: -1 right, 0 off, 1 left */ turn: -1 | 0 | 1; hazard: boolean;
  /** the flasher's clock (s) and the wheel's furthest turn into the signalled way since it was set (rad) */ t: number; peak: number }
export const lampState = (): LampState => ({ low: false, high: false, flash: false, turn: 0, hazard: false, t: 0, peak: 0 });
/** the flasher: 85 flashes a minute, lit for half of each (the period's thermal relay) */
export const BLINK_HZ = 85 / 60;
/** the self-cancel: the wheel turned at least this far into the signalled way (rad, the steering wheel's), then back within this of straight */
export const CANCEL = { turned: 1.2, back: 0.35 } as const;
/** the controls (ui/drive.ts; Q, E, Z and X are the gears): L the lamps, H the high beam, [ and ] the left and right signals, B the hazard */
export const LAMP_KEYS = { lamps: 'l', high: 'h', left: '[', right: ']', hazard: 'b' } as const;

/** a switch flicked: the lamps, the high beam (only with the lamps on; else a flash), a signal (again: off), the hazard */
export function lampSwitch(st: LampState, what: 'lamps' | 'high' | 'left' | 'right' | 'hazard'): LampState {
  if (what === 'lamps') { st.low = !st.low; if (!st.low) st.high = false; }
  else if (what === 'high') st.high = st.low ? !st.high : false;
  else if (what === 'hazard') { st.hazard = !st.hazard; st.t = 0; }
  else { const w = what === 'left' ? 1 : -1; st.turn = st.turn === w ? 0 : w; st.peak = 0; if (!st.hazard) st.t = 0; }
  return st; }
/** one step (dt s; `wheel` the steering wheel's angle, rad, left +): the flasher's clock, and the signal cancelled once the
 *  wheel has gone well into the turn and come back */
export function stepLamps(st: LampState, dt: number, wheel = 0): LampState {
  if (st.turn || st.hazard) st.t += Math.max(0, dt);
  if (st.turn) { const into = wheel * st.turn; st.peak = Math.max(st.peak, into); if (st.peak >= CANCEL.turned && into < CANCEL.back) { st.turn = 0; st.peak = 0; } }
  return st; }
/** the blinker's lamp lit now (the first half of each flash, from the moment it was set) */
export const blinkOn = (st: LampState): boolean => (st.t * BLINK_HZ) % 1 < 0.5;
/** what is alight now: the beams (0..1), the left and the right turn lamps, and the tell-tales */
export function lampsLit(st: LampState): { low: number; high: number; left: boolean; right: boolean } {
  const b = blinkOn(st); return { low: st.low ? 1 : 0, high: st.high || st.flash ? 1 : 0, left: b && (st.hazard || st.turn === 1), right: b && (st.hazard || st.turn === -1) }; }
