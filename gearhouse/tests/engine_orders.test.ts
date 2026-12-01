// The engine's note as orders (docs/systems/154): the firing order leads, the load brings up the orders above it, a
// throttle a cylinder keeps more top than turbos; and the music's settings.
import { describe, it, expect } from 'vitest';
import { designVoice, voiceOrders } from '../ui/sound';
import { asSettings, DEFAULTS } from '../ui/shell/settings';
const six = (o: { turbo?: number; intake?: string } = {}) => voiceOrders(designVoice({ layout: 'I6' as never, turbo: (o.turbo ?? 0) as never, intake: (o.intake ?? 'single') as never, redline: 7500 }));
const sum = (a: Float32Array, from: number, to: number) => { let s = 0; for (let h = from; h < to; h++) s += a[h]!; return s; };
describe('engine orders', () => {
  it('a straight six: the 3rd order (harmonic 6 of the cycle) leads, the half orders and the crank rumble are there but low', () => {
    const o = six(); expect(o.firing).toBe(6);
    for (const a of [o.light, o.load]) { const top = Math.max(...a); expect(a[6]).toBe(top); }
    expect(o.light[3]!).toBeGreaterThan(0.02); expect(o.light[3]!).toBeLessThan(0.4); expect(o.light[1]!).toBeGreaterThan(0); expect(o.light[9]!).toBeLessThan(0.3); });
  it('under load the orders above the firing order come up; light, the firing harmonics fall fast', () => {
    const o = six(); expect(sum(o.load, 7, 48)).toBeGreaterThan(2 * sum(o.light, 7, 48)); expect(o.light[12]!).toBeLessThan(0.4); expect(o.load[12]!).toBeGreaterThan(o.light[12]!); });
  it('a throttle a cylinder keeps more of the top under load than twin turbos', () => {
    expect(sum(six({ intake: 'itb' }).load, 13, 64)).toBeGreaterThan(sum(six({ turbo: 2 }).load, 13, 64)); });
  it('a cross-plane V8 has stronger orders between its firing order than a straight six', () => {
    const v8 = voiceOrders(designVoice({ layout: 'V8' as never, turbo: 0, intake: 'single' as never, redline: 7000 }));
    expect(v8.firing).toBe(8); expect(v8.light[4]!).toBeGreaterThan(six().light[3]!); });
});
describe('music settings', () => {
  it('on at half level by default, kept within 0..1, read back from an old save without them', () => {
    expect(DEFAULTS.sound.music).toBe(true); expect(DEFAULTS.sound.musicVolume).toBe(0.5);
    expect(asSettings({ sound: { music: false, musicVolume: 4 } }).sound).toMatchObject({ music: false, musicVolume: 1 });
    expect(asSettings({ sound: { volume: 0.3 } }).sound).toMatchObject({ music: true, musicVolume: 0.5, volume: 0.3 }); });
});
