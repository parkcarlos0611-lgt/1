// The new-car builder held back by its switch (ui/features.ts) and the vehicle viewer's cars and data (docs/systems/138).
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { FEATURES, NEW_BUILDER_OFF } from '../ui/features';
import { viewerCars, carInfo, kremlin } from '../ui/shell/viewercars';
import { saveDesign } from '../core/designstore';
import { stockN33 } from '../core/bodies';
import { CAR_599, CAR_N33, CAR_KREMLIN, bannedIn } from '../core/names';

class Mem { m = new Map<string, string>(); get length() { return this.m.size; } key(i: number) { return [...this.m.keys()][i] ?? null; }
  getItem(k: string) { return this.m.get(k) ?? null; } setItem(k: string, v: string) { this.m.set(k, v); } removeItem(k: string) { this.m.delete(k); } }

describe('the new-car builder switch', () => {
  it('keeps the plates off, the builder\'s plate rows hidden with them', () => { expect(FEATURES.plates).toBe(false);
    expect(readFileSync('ui/builder3d.ts', 'utf8')).toMatch(/for \(const e of plateRows\) e\.hidden = !m \|\| !FEATURES\.plates;/); });
  it('is off, with a note in its place', () => { expect(FEATURES.newBuilder).toBe(false); expect(NEW_BUILDER_OFF).toContain('준비 중'); });
  it('guards every entry point that starts a new design', () => {
    const menus = readFileSync('ui/shell/menus.ts', 'utf8'), builder = readFileSync('ui/builder3d.ts', 'utf8');
    expect(menus).toMatch(/const fresh = \(\) => \{ if \(!FEATURES\.newBuilder\) return;/);
    expect(menus).toMatch(/FEATURES\.newBuilder \? button\('새 차 설계'/);
    expect(menus).toMatch(/sub: FEATURES\.newBuilder \? '차고: 설계 목록, 새 차 설계/);
    expect(builder).toMatch(/FEATURES\.newBuilder \? btn\('새 설계 \(차급부터\)'/);
    // the garage's open and the engine workshop stay
    expect(menus).toContain("button('열기', () => open(d)"); expect(menus).toContain("ctx.router.go('engine'");
  });
  it('the viewer is on the router and reachable from the title and the garage', () => {
    expect(readFileSync('ui/shell/main.ts', 'utf8')).toMatch(/viewer = viewerScreen\(ctx\)/);
    expect(readFileSync('ui/shell/menus.ts', 'utf8').match(/go\('viewer'\)/g)?.length).toBeGreaterThanOrEqual(2);
  });
});

describe('the viewer cars', () => {
  it('lists the stock models first, the Kremlin with its two trims', () => {
    const cs = viewerCars(null); expect(cs.map(c => c.name)).toEqual([CAR_599, CAR_N33, CAR_KREMLIN]); expect(cs.every(c => c.kind === 'stock')).toBe(true);
    expect(cs[2]!.trims?.map(t => t[0])).toEqual(['olympic', 'tsar']);
    expect(cs[2]!.design('tsar').body.model?.trim).toBe('tsar'); expect(kremlin('olympic').body.model?.trim).toBe('olympic');
  });
  it('adds the saved designs on enabled bodies, once each, and skips the old bodies', () => {
    const s = new Mem(), mine = { ...stockN33(), id: 'mine1', name: '내 차' }; saveDesign(s, mine);
    saveDesign(s, { ...stockN33(), id: 'old1', name: '옛 차', body: { ...stockN33().body, base: 'nsx' } });
    const cs = viewerCars(s); expect(cs.filter(c => c.kind === 'saved').map(c => c.id)).toEqual(['mine1']);
  });
  it('gives each car its data: class, engine, power, drive, gearbox, top speed, tyres', () => {
    for (const c of viewerCars(null)) { const rows = Object.fromEntries(carInfo(c.design(), { l: 4500, w: 1800, h: 1300 }));
      for (const k of ['등급', '형식', '크기 (길이×폭×높이)', '엔진', '출력', '토크', '레드라인', '구동', '변속기', '최고 속도 (계산)', '타이어']) expect(rows[k], `${c.name}: ${k}`).toBeTruthy();
      expect(rows['출력']).toMatch(/^\d+ hp @/); expect(bannedIn(Object.values(rows).join(' '))).toEqual([]); }
    expect(Object.fromEntries(carInfo(viewerCars(null)[1]!.design()))['구동']).toContain('AWD');
  });
});
