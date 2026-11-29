import { it } from 'vitest';
import { kremlin } from '../ui/shell/viewercars';
import { designFigures } from '../race/design';
it('k', () => { try { designFigures(kremlin()); } catch (e) { console.log('ERR', e); } });
