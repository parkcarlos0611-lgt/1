// The N33's panels for the surface rules of docs/systems/108 (render/car/p959/check.ts measures them): patches of its
// (fourth) shell's main grid, its cells two by two (render/car/n33/v4.ts), bounded by its creases, seams and arches' rows. As for the 959, the cells where one panel turns into
// another (the bonnet's brow behind its leading edge, which dips over the grille; its lift into the screen's foot; the quarter
// glass's point; the arches' rows) are in no panel.
import type { Panel } from '../p959/check';

export const N33_PANELS: Panel[] = [
  { name: 'bonnet middle', rows: [1, 6], cols: [0, 1] },
  { name: 'roof', rows: [10, 14], cols: [0, 2] },
  { name: 'door', rows: [7, 13], cols: [7, 8] },
  { name: 'boot deck', rows: [19, 21], cols: [0, 2], along: 1, why: 'the deck leaves the back window\'s foot' },
];
