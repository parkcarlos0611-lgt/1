// The kanban design language (docs/systems/145 U0-U2): the silhouette icons, the kanji the fonts are cut to, the
// settings' bundles and cells, the developers' switch, and the garage room's size.
import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { SIL, SIL_NAMES, sil } from '../ui/kit/sil';
import { KANJI, KANBAN_CSS, KB, FONT_SHEETS, cellsLit } from '../ui/kit/kanban';
import { DEFAULTS, QUALITY, ASSIST, qualityStep, assistStep, setQuality, setAssist, toCells, fromCells } from '../ui/shell/settings';
import { isDev, setDev, tapCounter, DEV_KEY } from '../ui/shell/dev';
import { garageRoom, garageFloor } from '../ui/shell/garageroom';

class Mem { m = new Map<string, string>(); getItem(k: string) { return this.m.get(k) ?? null; } setItem(k: string, v: string) { this.m.set(k, v); } removeItem(k: string) { this.m.delete(k); } }

describe('silhouette icons', () => {
  it('about forty, each one path on the 24 square in currentColor, even-odd, no outline', () => {
    expect(SIL_NAMES.length).toBeGreaterThanOrEqual(40);
    for (const n of SIL_NAMES) { const s = sil(n); expect(s).toMatch(/^<svg class="kb-ic" viewBox="0 0 24 24" fill="currentColor" fill-rule="evenodd"/); expect(s).not.toMatch(/stroke|NaN|undefined|#/); expect(SIL[n].length).toBeGreaterThan(10); }
    expect(sil('play', { label: '시작' })).toContain('aria-label="시작"'); expect(sil('play')).toContain('aria-hidden="true"'); });
});

describe('the language', () => {
  it('has the nine colours and no gradient, border or stripe in its CSS', () => {
    expect(Object.keys(KB)).toHaveLength(9); expect(KANBAN_CSS).not.toMatch(/gradient|repeating|border:[^;}]*solid (?!transparent)/); expect(KANBAN_CSS).toContain('prefers-reduced-motion'); });
  it('cuts the kanji fonts to every kanji the shell shows', () => {
    const src = readdirSync('ui/shell').filter(f => f.endsWith('.ts')).map(f => readFileSync(`ui/shell/${f}`, 'utf8')).join('') + readFileSync('ui/shell/game.page.html', 'utf8');
    const used = new Set(src.match(/[一-鿿]/g) ?? []); for (const k of used) expect(KANJI, k).toContain(k);
    expect(FONT_SHEETS[0]).toContain(encodeURIComponent(KANJI)); expect(new Set(KANJI).size).toBe(KANJI.length); });
  it('lights the cells for a share, at least one for anything above nothing', () => {
    expect(cellsLit(0)).toBe(0); expect(cellsLit(0.01)).toBe(1); expect(cellsLit(0.5)).toBe(5); expect(cellsLit(2)).toBe(10); expect(cellsLit(NaN)).toBe(0); });
});

describe('the settings bundles (docs/systems/145 §5)', () => {
  it('the defaults are the middle steps', () => { expect(qualityStep(DEFAULTS)).toBe(1); expect(assistStep(DEFAULTS)).toBe(1); });
  it('a step sets its fields; a field set by hand lights no step', () => {
    const s = structuredClone(DEFAULTS); setQuality(s, 0); expect(qualityStep(s)).toBe(0); expect(s.graphics.smoke).toBe('low'); expect(s.graphics.hdri).toBe(false);
    setQuality(s, 2); expect(qualityStep(s)).toBe(2); expect(s.graphics.smoke).toBe('normal');
    s.graphics.smoke = 'off'; setQuality(s, 1); expect(s.graphics.smoke).toBe('off');   // the smoke switched off stays off
    s.graphics.scenery = 'low'; expect(qualityStep(s)).toBeNull();
    setAssist(s, 2); expect(assistStep(s)).toBe(2); expect(s.controls.auto).toBe(false); setAssist(s, 0); expect(s.controls.ignition).toBe('auto'); s.controls.tcs = false; expect(assistStep(s)).toBeNull();
    expect(QUALITY).toHaveLength(3); expect(ASSIST).toHaveLength(3); });
  it('ten cells span a field\'s range both ways', () => {
    expect(toCells(0.7, 0.7, 1.4)).toBe(1); expect(toCells(1.4, 0.7, 1.4)).toBe(10); expect(fromCells(10, 0.35, 1)).toBeCloseTo(1); expect(fromCells(toCells(1, 0.7, 1.4), 0.7, 1.4)).toBeCloseTo(1, 1); });
});

describe('the developers\' mode', () => {
  it('comes on by the address or seven taps, kept in the storage', () => {
    const st = new Mem(); expect(isDev(st, '')).toBe(false); expect(isDev(st, '?dev=1')).toBe(true);
    const tap = tapCounter(7, 1500); let on = false; for (let i = 0; i < 7; i++) on = tap(i * 300); expect(on).toBe(true); expect(tap(10000)).toBe(false);
    setDev(st, true); expect(st.getItem(DEV_KEY)).toBe('1'); expect(isDev(st, '')).toBe(true); expect(isDev(st, '?dev=0')).toBe(false); setDev(st, false); expect(isDev(st, '')).toBe(false); });
});

describe('the garage room', () => {
  it('is light: one mesh of a few thousand triangles, a floor of a few hundred', () => {
    const M = garageRoom(); expect(M.n).toBeGreaterThan(500); expect(M.n).toBeLessThan(6000); const f = garageFloor(); expect(f.n % 3).toBe(0); expect(f.n / 3).toBeLessThan(200); });
});
