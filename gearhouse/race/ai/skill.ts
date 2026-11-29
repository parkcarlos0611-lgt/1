// The race AI's drivers (docs/systems/133 step 3): each opponent a skill of its own, drawn within the race's
// difficulty. pace: the share of the tyres' grip it plans with (the field's speed); consistency: how evenly it takes
// the same bend lap after lap (each lap every bend's grip varies by up to (1 − consistency) × 3 %); mistakes: the
// chance in a lap of one real error, a bend arrived at too fast (it plans that bend 8 % over its grip, so it runs
// wide, slides or has to catch it, by the same physics); aggression: how readily it goes for a gap and how close it
// follows (race/ai/craft.ts); defence: how readily it covers the inside. No rubber-banding: a driver's skill does not
// change with its place in the race (RUBBER_BAND is 0 and nothing reads another car's position to change its pace).
export interface AiSkill { pace: number; brake: number; consistency: number; mistakes: number; aggression: number; defence: number }
export type Difficulty = 'easy' | 'normal' | 'hard';
/** each difficulty's range for the drawn figures */
export const DIFFICULTY: Record<Difficulty, { consistency: [number, number]; mistakes: [number, number]; aggression: [number, number]; defence: [number, number] }> = {
  easy: { consistency: [0.55, 0.7], mistakes: [0.35, 0.6], aggression: [0.15, 0.4], defence: [0.1, 0.35] },
  normal: { consistency: [0.7, 0.85], mistakes: [0.15, 0.3], aggression: [0.35, 0.65], defence: [0.3, 0.6] },
  hard: { consistency: [0.85, 0.95], mistakes: [0.04, 0.12], aggression: [0.6, 0.9], defence: [0.55, 0.85] } };
/** rubber-banding: off (kept as a named 0 so a later option has one place to change, and a test to guard it) */
export const RUBBER_BAND = 0;
/** the grip an opponent plans with from the race's draws (race/race.ts SKILL: dare, the grip share the old driver used,
 *  0.56 - 0.75; pace, its throttle share, 0.8 - 1): about 0.78 for the easiest, 0.88 for the hardest. The physics'
 *  steady skid-pad limit is about 0.92 - 1.0 of the profile's point mass, so 0.88 is close to a real driver's edge. */
export const gripOf = (dare: number, pace: number) => 0.78 + Math.max(0, dare - 0.56) * 0.42 + Math.max(0, pace - 0.8) * 0.12;
/** a driver's skill from the race's draws and a seeded random within the difficulty */
export function skillOf(dare: number, pace: number, level: Difficulty, rnd: () => number): AiSkill {
  const D = DIFFICULTY[level], at = ([a, b]: [number, number]) => a + rnd() * (b - a);
  return { pace: gripOf(dare, pace), brake: 0.9, consistency: at(D.consistency), mistakes: at(D.mistakes), aggression: at(D.aggression), defence: at(D.defence) }; }

/** a lap's own variation of a driver (per station multipliers on the planned grip): smooth noise with a bend's length
 *  (about 120 m), up to (1 − consistency) × 3 %, and with the chance `mistakes` one bend overcooked by 8 % (its
 *  approach and entry, where the profile brakes); returns where the mistake is (station, −1 none) */
export function lapVariation(out: Float32Array, ax: Float32Array, S: AiSkill, rnd: () => number): number {
  const n = out.length, amp = (1 - S.consistency) * 0.03, knots = Math.max(4, Math.round(n / 60)), k = Array.from({ length: knots }, () => rnd() * 2 - 1);
  for (let i = 0; i < n; i++) { const t = i / n * knots, a = Math.floor(t) % knots, b = (a + 1) % knots, f = t - Math.floor(t), w = f * f * (3 - 2 * f); out[i] = 1 + amp * (k[a]! * (1 - w) + k[b]! * w); }
  if (rnd() >= S.mistakes) return -1;
  // the braking zones: where the plan starts to brake hard
  const zones: number[] = []; for (let i = 0; i < n; i++) if (ax[i]! < -3 && ax[(i - 1 + n) % n]! >= -3) zones.push(i);
  if (!zones.length) return -1; const z = zones[Math.floor(rnd() * zones.length)]!;
  for (let q = -10; q <= 60; q++) { const i = (z + q + n) % n; out[i] = out[i]! * (1 + 0.08 * Math.sin(Math.PI * (q + 10) / 70)); }
  return z; }
