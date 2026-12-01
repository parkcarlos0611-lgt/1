// The garage's paint (user request 2026-12-01): a row of period colours under the garage's spray tile; a tap recolours
// the car's body paint (the package's 'paint' material only: the AE86's black lower body, the trim and the lamps keep
// theirs). Kept per car (its design id) in the save under one key, so it goes with the save file and the reset; the
// garage, the showcase, the test track and the race all take the car's design through withPaint. Pure of the page.
import type { Design } from '../../core/design';
import type { KeyStore } from './settings';

export const PAINT_KEY = 'gearhouse.paint.v1';
/** the colours offered (a 1980s-90s showroom's: solid and metallic), each with its name for the long press */
export const PAINTS: readonly [string, string][] = [
  ['#f2f1ea', '흰색'], ['#b9bdc3', '은색'], ['#5b6166', '건메탈'], ['#1c1d20', '검정'], ['#c8202a', '빨강'],
  ['#2c4f9a', '파랑'], ['#1f2a44', '남색'], ['#e8b923', '노랑'], ['#2f6b46', '초록'], ['#d9622b', '주황'] ];
const HEX = /^#[0-9a-f]{6}$/i;

function readAll(st: KeyStore | null): Record<string, string> { try { const o = JSON.parse(st?.getItem(PAINT_KEY) ?? '{}') as unknown;
  if (!o || typeof o !== 'object' || Array.isArray(o)) return {}; return Object.fromEntries(Object.entries(o as Record<string, unknown>).filter((e): e is [string, string] => typeof e[1] === 'string' && HEX.test(e[1]))); } catch { return {}; } }
/** the colour chosen for a car (its design id), or null for its factory paint */
export const paintOf = (st: KeyStore | null, id: string): string | null => readAll(st)[id] ?? null;
/** a colour chosen for a car; null goes back to its factory paint (a value not a colour changes nothing) */
export function setPaint(st: KeyStore | null, id: string, hex: string | null): void { if (hex !== null && !HEX.test(hex)) return; const all = readAll(st); if (hex) all[id] = hex.toLowerCase(); else delete all[id];
  try { if (Object.keys(all).length) st?.setItem(PAINT_KEY, JSON.stringify(all)); else st?.removeItem(PAINT_KEY); } catch { /* not kept */ } }
/** the design in its chosen colour (the same design when none is chosen) */
export function withPaint<D extends Design | null | undefined>(st: KeyStore | null, d: D): D { if (!d) return d; const p = paintOf(st, d.id); return p && p !== d.body.paint ? { ...d, body: { ...d.body, paint: p } } : d; }
/** the swatches for a car: its factory colour first (marked), then the palette without a repeat of it */
export function swatches(factory: string): { hex: string; name: string; factory: boolean }[] { const f = factory.toLowerCase();
  const own = PAINTS.find(([h]) => h === f); return [{ hex: f, name: own ? `${own[1]} (순정)` : '순정', factory: true }, ...PAINTS.filter(([h]) => h !== f).map(([hex, name]) => ({ hex, name, factory: false }))]; }
