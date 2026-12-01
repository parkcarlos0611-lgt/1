// The race's cards on the picture (docs/systems/142 item 4): the start lights (five red lights, one a second, then GO),
// a place won or lost (▲ / ▼), the last lap, the finish (the chequered flag and the place, big). Pure: the race's state
// each frame in, the cards that come up this frame out; the drive shows them (ui/drive.ts) and sounds them (ui/sound.ts).

/** the race as the cards see it: the seconds until my start (≤ 0: started), my place, the lap I am on (the line crossings,
 *  race/race.ts Entrant.lapAt.length), the race's laps, whether I am through the finish */
export interface CardRace { wait: number; pos: number; lap: number; laps: number; finished: boolean }
export type Card = { kind: 'light'; n: number } | { kind: 'go' } | { kind: 'up' | 'down'; pos: number } | { kind: 'final' } | { kind: 'finish'; pos: number };
/** what the cards remember between frames */
export interface CardState { lights: number; go: boolean; pos: number; final: boolean; finished: boolean }
export const cardStart = (): CardState => ({ lights: 0, go: false, pos: 0, final: false, finished: false });
/** how many of the five lights are on this many seconds before the start (one each second from five out, none at the go) */
export const lightsOn = (wait: number): number => wait > 5 || !(wait > 0) ? 0 : Math.max(1, Math.min(5, 6 - Math.ceil(wait)));
/** this frame's cards; changes s */
export function raceCards(s: CardState, r: CardRace): Card[] { const out: Card[] = [];
  const n = lightsOn(r.wait); if (n > s.lights) { for (let k = s.lights + 1; k <= n; k++) out.push({ kind: 'light', n: k }); } s.lights = n;
  if (!(r.wait > 0) && !s.go) { s.go = true; out.push({ kind: 'go' }); s.pos = r.pos; }
  if (r.finished && !s.finished) { s.finished = true; s.pos = r.pos; out.push({ kind: 'finish', pos: r.pos }); return out; }
  if (s.go && !s.finished) {
    if (r.pos !== s.pos && s.pos > 0 && r.pos > 0) out.push({ kind: r.pos < s.pos ? 'up' : 'down', pos: r.pos }); s.pos = r.pos;
    if (!s.final && r.laps > 1 && r.lap >= r.laps) { s.final = true; out.push({ kind: 'final' }); } }
  return out; }
/** how long a card stays (s) */
export const CARD_TIME: Record<Card['kind'], number> = { light: 1.2, go: 1.0, up: 0.9, down: 0.9, final: 2.2, finish: 2.4 };
