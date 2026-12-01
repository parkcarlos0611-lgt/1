import { describe, it, expect } from 'vitest';
import { roadMix, squealVoice, type Skid } from '../ui/sound';
describe('the road under the car, for its sound (docs/systems/128)', () => {
  it('each surface as loud as its wheels share and the speed; nothing standing still', () => {
    const c = roadMix(['concrete', 'concrete', 'concrete', 'concrete'], 40); expect(c.concrete).toBeCloseTo(1); expect(c.gravel + c.grass + c.kerb).toBe(0);
    expect(roadMix(['concrete', 'concrete', 'concrete', 'concrete'], 20).concrete).toBeLessThan(c.concrete);
    expect(roadMix(['gravel', 'gravel', 'grass', 'grass'], 0).gravel).toBe(0);
    const m = roadMix(['concrete', 'gravel', 'concrete', 'gravel'], 30); expect(m.gravel).toBeCloseTo(0.5); expect(m.concrete).toBeGreaterThan(0); });
  it('the kerbs by side: the left wheels on it rumble the left', () => {
    const m = roadMix(['kerb', 'asphalt', 'kerb', 'asphalt'], 20); expect(m.kerbL).toBeCloseTo(1); expect(m.kerbR).toBe(0); expect(m.asphalt).toBeGreaterThan(0); });
});
describe('the tyre squeal (docs/systems/154 §4)', () => {
  const sk = (amount: number, kind: Skid['kind'] = 'side', front = false, scrub = 0): Skid => ({ amount, kind, load: 1, front, scrub });
  it('comes in softly, louder and higher with the slip; none on gravel, grass or in the air, little at a crawl', () => {
    const a = squealVoice(sk(0.2), 'asphalt', 25, 0), b = squealVoice(sk(0.8), 'asphalt', 25, 0);
    expect(a.tone).toBeLessThan(b.tone * 0.25); expect(b.f).toBeGreaterThan(a.f); expect(a.attack).toBeGreaterThan(b.attack);
    for (const s of ['gravel', 'grass', 'air'] as const) { const v = squealVoice(sk(1), s, 25, 0); expect(v.tone).toBe(0); expect(v.scrub).toBe(0); }
    expect(squealVoice(sk(1), 'asphalt', 1, 0).tone).toBe(0); });
  it('a held drift is lower, rougher and smokier than a fresh slide; a lock is sharp, high and falls with the speed', () => {
    const fresh = squealVoice(sk(0.8), 'asphalt', 18, 0), drift = squealVoice(sk(0.8), 'asphalt', 18, 2);
    expect(drift.f).toBeLessThan(fresh.f * 0.85); expect(drift.rough).toBeGreaterThan(fresh.rough); expect(drift.scrub).toBeGreaterThan(fresh.scrub); expect(drift.release).toBeGreaterThan(fresh.release);
    const lk = squealVoice(sk(0.9, 'lock', true), 'asphalt', 28, 0), slow = squealVoice(sk(0.9, 'lock', true), 'asphalt', 8, 0);
    expect(lk.attack).toBeLessThan(0.02); expect(lk.rough).toBeLessThan(fresh.rough); expect(lk.f).toBeGreaterThan(slow.f + 300);
    expect(squealVoice(sk(0.8, 'side', true), 'asphalt', 18, 2).f).toBeLessThan(fresh.f); });   // a front pushing: lower, no drift
  it('a kerb chops it quieter and rougher; the out object is reused', () => {
    const o = squealVoice(sk(0.6), 'asphalt', 20, 0), road = { ...o }, k = squealVoice(sk(0.6), 'kerb', 20, 0, o);
    expect(k).toBe(o); expect(k.tone).toBeLessThan(road.tone); expect(k.rough).toBeGreaterThan(road.rough); });
});
