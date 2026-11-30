// The race's cards (docs/systems/142 item 4, ui/racecards.ts) and the screen-edge speed lines (item 3, ui/speedlines.ts).
import { describe, it, expect } from 'vitest';
import { raceCards, cardStart, lightsOn, type CardRace, type Card } from '../ui/racecards';
import { speedLines } from '../ui/speedlines';

describe('the race cards', () => {
  const run = (frames: CardRace[]) => { const s = cardStart(), out: Card[] = []; for (const f of frames) out.push(...raceCards(s, f)); return out; };
  const at = (o: Partial<CardRace>): CardRace => ({ wait: -1, pos: 2, lap: 1, laps: 3, finished: false, ...o });
  it('lights the five red lights one a second, then GO once', () => {
    expect([5.5, 5.01, 4.9, 4, 3.5, 2.5, 1.5, 0.5, 0.01].map(lightsOn)).toEqual([0, 0, 1, 2, 2, 3, 4, 5, 5]); expect(lightsOn(0)).toBe(0); expect(lightsOn(-2)).toBe(0);
    const frames: CardRace[] = []; for (let w = 5.2; w > -1; w -= 0.05) frames.push(at({ wait: w, lap: 0 }));
    const c = run(frames); expect(c.filter(k => k.kind === 'light').map(k => (k as { n: number }).n)).toEqual([1, 2, 3, 4, 5]); expect(c.filter(k => k.kind === 'go')).toHaveLength(1);
    expect(c.findIndex(k => k.kind === 'go')).toBe(c.length - 1);
  });
  it('shows a place won or lost after the start, not the grid\'s order', () => {
    const c = run([at({ wait: 1, pos: 3 }), at({ wait: 0, pos: 3 }), at({ pos: 3 }), at({ pos: 2 }), at({ pos: 2 }), at({ pos: 3 })]);
    const d = c.filter(k => k.kind !== 'light'); expect(d.map(k => k.kind)).toEqual(['go', 'up', 'down']); expect(d[1]).toEqual({ kind: 'up', pos: 2 }); expect(d[2]).toEqual({ kind: 'down', pos: 3 });
  });
  it('says FINAL LAP once at the last lap\'s start, never in a one-lap race; the finish once, with the place', () => {
    const c = run([at({ wait: 0 }), at({ lap: 2 }), at({ lap: 3 }), at({ lap: 3 }), at({ lap: 4, pos: 1, finished: true }), at({ lap: 4, pos: 2, finished: true })]);
    expect(c.filter(k => k.kind === 'final')).toHaveLength(1); expect(c.filter(k => k.kind === 'finish')).toEqual([{ kind: 'finish', pos: 1 }]); expect(c.some(k => k.kind === 'down')).toBe(false);
    expect(run([at({ wait: 0, laps: 1 }), at({ laps: 1, lap: 1 })]).some(k => k.kind === 'final')).toBe(false);
  });
});

describe('the speed lines', () => {
  it('none under 140 km/h or with the setting off; more and stronger with the speed', () => {
    expect(speedLines(130, 844, 390, 422, 175, 1)).toEqual([]); expect(speedLines(250, 844, 390, 422, 175, 1, 0)).toEqual([]);
    const a = speedLines(170, 844, 390, 422, 175, 1), b = speedLines(240, 844, 390, 422, 175, 1); expect(a.length).toBeGreaterThan(0); expect(b.length).toBeGreaterThan(a.length); expect(b.length).toBeLessThanOrEqual(40);
    const mean = (l: typeof a) => l.reduce((s, q) => s + q.a, 0) / l.length; expect(mean(b)).toBeGreaterThan(mean(a));
  });
  it('keeps the middle 60 % clear and runs out to the picture\'s edge', () => {
    const W = 844, H = 390, cx = W / 2, cy = H * 0.45; for (const l of speedLines(230, W, H, cx, cy, 2.37)) {
      expect(((l.x0 - cx) / (W / 2)) ** 2 + ((l.y0 - cy) / (H / 2)) ** 2).toBeGreaterThanOrEqual(0.36 - 1e-6);
      expect(l.x1 <= 0 || l.x1 >= W || l.y1 <= 0 || l.y1 >= H).toBe(true); }
  });
});
