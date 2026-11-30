// The characters' shading branch (docs/systems/149 S0) and the protagonist's head package (S1).
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { KINDS } from '../render/car/mesh';
import { outlineShare, CHAR_OUTLINE } from '../render/live/style';
import { charMesh, cellOf, atlasUV, type CharPkg } from '../render/char/charpkg';
import type { PkgGeom } from '../render/car/pkg';

const dir = 'render/char/protag/head/', pkg = JSON.parse(readFileSync(dir + 'char.json', 'utf8')) as CharPkg & { budget: Record<string, number> };
const files: Record<string, PkgGeom> = {}; for (const p of [...pkg.parts, ...(pkg.close?.parts ?? [])]) files[p.file] = JSON.parse(readFileSync(dir + p.file, 'utf8')) as PkgGeom;

describe('character kinds', () => {
  it('are added after the cars\' kinds, which keep their numbers', () => { expect(KINDS.indexOf('glow')).toBe(21); expect(KINDS.indexOf('facet')).toBe(22); expect(KINDS.indexOf('skin')).toBe(23); expect(KINDS.indexOf('hair')).toBe(24); });
  it('take half the cars\' outline; the cars keep theirs', () => {
    expect(CHAR_OUTLINE).toBe(0.5); expect(outlineShare('hair', KINDS.indexOf('hair'))).toBe(0.5); expect(outlineShare('shirt', KINDS.indexOf('facet'))).toBe(0.5); expect(outlineShare('face_eyes', KINDS.indexOf('skin'))).toBe(0.5);
    expect(outlineShare('door', KINDS.indexOf('paint'))).toBe(1); expect(outlineShare('screenPane', KINDS.indexOf('glass'))).toBe(0.7); });
});

describe('the protagonist head package (S1b)', () => {
  it('builds both models within the budget: the skin smooth in two tones, the hair faceted', () => {
    const W = charMesh(pkg, files), C = charMesh(pkg, files, { close: true });
    expect(W.n).toBe(pkg.budget.world); expect(C.n).toBe(pkg.budget.close); expect(W.n).toBeLessThanOrEqual(700); expect(C.n).toBeLessThanOrEqual(2500);
    const kinds = new Set(Array.from(W.kind)); expect(kinds).toEqual(new Set([KINDS.indexOf('hair'), KINDS.indexOf('skin')]));
    expect(W.lines).toEqual([]); expect(W.skin).toEqual({ url: 'face.png' });
    // the picture's coordinates on every skin triangle (the face's cells; the ears and the neck on the cells' plain corners), none on the hair
    for (let t = 0; t < W.n; t++) expect(Number.isNaN(W.skinUV![t * 6]!)).toBe(W.kind[t] !== KINDS.indexOf('skin')); });
  it('stands on the cars\' axes: the face toward -x from 0, the neck\'s foot at z 0, about 6 heads of a 1.70 m body', () => {
    const M = charMesh(pkg, files); let x0 = Infinity, z0 = Infinity, z1 = -Infinity, ys = 0;
    for (let i = 0; i < M.pos.length; i += 3) { x0 = Math.min(x0, M.pos[i]!); z0 = Math.min(z0, M.pos[i + 2]!); z1 = Math.max(z1, M.pos[i + 2]!); ys += M.pos[i + 1]!; }
    expect(Math.abs(x0)).toBeLessThan(1); expect(Math.abs(z0)).toBeLessThan(1); expect(Math.abs(ys / (M.pos.length / 3))).toBeLessThan(15);
    const head = z1 - 55; expect(1700 / head).toBeGreaterThan(5.5); expect(1700 / head).toBeLessThan(6.5); });   /* chin at 45..55 mm over the neck's foot */
  it('picks the expression\'s cells: eyes and mouth apart, blink and talk over any expression', () => {
    expect(cellOf(pkg, 'eyes', { expr: 'smile' })).toBe(1); expect(cellOf(pkg, 'mouth', { expr: 'angry' })).toBe(2);
    expect(cellOf(pkg, 'eyes', { expr: 'angry', blink: true })).toBe(4); expect(cellOf(pkg, 'mouth', { expr: 'surprised', talk: true })).toBe(4);
    expect(atlasUV(pkg, 0, 0, 0)).toEqual([0, 1]); expect(atlasUV(pkg, 4, 1, 1)).toEqual([2 / 3, 0]);
    const a = charMesh(pkg, files, { expr: 'neutral' }), b = charMesh(pkg, files, { expr: 'surprised' }); const t = Array.from(a.kind).indexOf(KINDS.indexOf('skin'));
    expect(b.skinUV![t * 6]! - a.skinUV![t * 6]!).toBeCloseTo(0, 5); expect(a.skinUV![t * 6 + 1]! - b.skinUV![t * 6 + 1]!).toBeCloseTo(0.5, 5); });   /* cell 3: one row down */
});
