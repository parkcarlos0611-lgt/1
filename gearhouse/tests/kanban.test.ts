// The kanban design language (docs/systems/145 U0-U2): the silhouette icons, the kanji the fonts are cut to, the
// settings' bundles and cells, the developers' switch, the garage room's size, its tiles and its paint.
import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { SIL, SIL_NAMES, sil } from '../ui/kit/sil';
import { KANJI, KANBAN_CSS, KB, FONT_SHEETS, cellsLit } from '../ui/kit/kanban';
import { DEFAULTS, QUALITY, ASSIST, qualityStep, assistStep, setQuality, setAssist, toCells, fromCells } from '../ui/shell/settings';
import { isDev, setDev, tapCounter, DEV_KEY, workshopOn, garageTools } from '../ui/shell/dev';
import { FEATURES } from '../ui/features';
import { PAINTS, PAINT_KEY, paintOf, setPaint, swatches, withPaint } from '../ui/shell/paint';
import { stockAE86, stockE46 } from '../core/bodies';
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

describe('the garage without the old making tools (ui/features.ts workshop)', () => {
  it('shows the paint and the showcase; the engine workshop and the builder only with the switch or the developers\' mode', () => {
    expect(FEATURES.workshop).toBe(false); const st = new Mem(); expect(workshopOn(st, '')).toBe(false); expect(workshopOn(st, '?dev=1')).toBe(true);
    expect(garageTools(false, true)).toEqual(['paint', 'showcase']); expect(garageTools(true, false)).toEqual(['paint', 'engine', 'showcase']); expect(garageTools(true, true)).toEqual(['paint', 'engine', 'builder', 'showcase']); });
});

describe('the garage\'s paint (ui/shell/paint.ts)', () => {
  it('keeps a colour per car, puts it on the design, and goes back to the factory paint', () => {
    const st = new Mem(), d = stockAE86(); expect(withPaint(st, d)).toBe(d); setPaint(st, d.id, '#2C4F9A'); expect(paintOf(st, d.id)).toBe('#2c4f9a');
    const p = withPaint(st, d); expect(p.body.paint).toBe('#2c4f9a'); expect(p.id).toBe(d.id); expect(d.body.paint).toBe('#c8202a'); expect(withPaint(st, stockE46()).body.paint).toBe(stockE46().body.paint);
    setPaint(st, d.id, 'red'); expect(paintOf(st, d.id)).toBe('#2c4f9a'); setPaint(st, d.id, null); expect(paintOf(st, d.id)).toBeNull(); expect(st.getItem(PAINT_KEY)).toBeNull();
    st.setItem(PAINT_KEY, '{"x":5,"y":"#123456"}'); expect(paintOf(st, 'x')).toBeNull(); expect(paintOf(st, 'y')).toBe('#123456'); st.setItem(PAINT_KEY, 'junk'); expect(paintOf(st, 'y')).toBeNull(); });
  it('offers the factory colour first, once, then the period palette', () => {
    const a = swatches('#c8202a'); expect(a[0]).toEqual({ hex: '#c8202a', name: '빨강 (순정)', factory: true }); expect(a).toHaveLength(PAINTS.length); expect(new Set(a.map(w => w.hex)).size).toBe(a.length);
    const b = swatches('#3B5F9A'); expect(b[0]!.hex).toBe('#3b5f9a'); expect(b[0]!.name).toBe('순정'); expect(b).toHaveLength(PAINTS.length + 1);
    expect(PAINT_KEY.startsWith('gearhouse.')).toBe(true); });
});
