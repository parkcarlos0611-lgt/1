// The drive's state as plain fields (docs/systems/145 U4): the old drawer's form gone, its controls' values kept with
// their defaults, set as a person would (told only on a change), read back; a select's options added as the drive does.
import { describe, it, expect } from 'vitest';
import { DriveFields, DRIVE_FIELDS, DRIVE_TABS } from '../ui/drivefields';

describe('the drive fields', () => {
  it('hold every old control with its default, each on a tab', () => {
    const F = new DriveFields(), tabs = new Set(DRIVE_TABS.map(t => t[0]));
    for (const id of ['auto', 'tcs', 'damper', 'opp', 'lineup', 'laps', 'skill', 'look', 'hudSize', 'hudAlpha', 'race', 'practice']) expect(F.has(id)).toBe(true);
    for (const s of DRIVE_FIELDS) expect(tabs.has(s.tab)).toBe(true);
    expect(F.read('auto')).toBe(true); expect(F.read('damper')).toBe('sport'); expect(F.read('laps')).toBe('2'); expect(F.read('hudAlpha')).toBe('0.55'); expect(new Set(DRIVE_FIELDS.map(s => s.id)).size).toBe(DRIVE_FIELDS.length); });
  it('are set as a person would: the listeners told once a change, with the field as the target', () => {
    const F = new DriveFields(), seen: string[] = [];
    F.get('damper')!.addEventListener('change', e => seen.push(`d:${e.target.value}`)); F.get('tcs')!.addEventListener('change', e => seen.push(`t:${e.target.checked}`));
    F.get('vol')!.addEventListener('input', e => seen.push(`v:${e.target.value}`));
    F.set('damper', 'comfort'); F.set('damper', 'comfort'); F.set('tcs', false); F.set('tcs', false); F.set('vol', 0.3);
    expect(seen).toEqual(['d:comfort', 't:false', 'v:0.3']); expect(F.read('tcs')).toBe(false);
    F.get('look')!.disabled = true; F.set('look', 'toon'); expect(F.read('look')).toBe('pbr'); });
  it('a select takes options added and put first; a value set by the code tells no listener', () => {
    const F = new DriveFields(), lu = F.get('lineup')!; let told = 0; lu.addEventListener('change', () => told++);
    lu.add({ value: 'pkg', text: '꾸러미 차' }); expect(lu.options.at(-1)?.value).toBe('pkg'); lu.value = 'pkg'; expect(told).toBe(0); expect(F.read('lineup')).toBe('pkg');
    const car = F.get('car')!; car.add({ value: 'a', text: 'A' }); car.prepend({ value: 'b', text: 'B' }); expect(car.options.map(o => o.value)).toEqual(['b', 'a']);
    car.append({ value: 'c', text: 'C' }); expect(car.options.map(o => o.value)).toEqual(['b', 'a', 'c']); });   // the drive's car list appends its groups (the standalone page fell over here)
});
