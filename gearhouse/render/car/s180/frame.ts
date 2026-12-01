// The large saloon's lump stretched by its frame's dimensions (docs/systems/115 §4-4, docs/systems/119 K1): the shared
// map (render/car/frame.ts) with a four-door saloon's own measurements and zones:
//   front overhang  over the nose ahead of the front arch (x 0 .. 420): the bumper, the lamps' band, the bonnet's front
//   wheelbase       over the rear door, between the B pillar and the rear arch (x 2560 .. 3250): the cabin is what
//                   grows, as on a long-wheelbase saloon; the bonnet, the screen and the front door are kept
//   rear overhang   over the boot behind the rear arch (x 4050 .. the tail): the deck, the tail panel and the bumper
//   roof            the cabin above the belt (z over 1000) raised, softly from the belt up, the roof (1470) the most
import { frameMaker, type Frame, type FrameDims } from '../frame';
export { NO_DIMS, stretchAt, type Frame, type FrameDims } from '../frame';

/** the car's own measurements (mm; data/cars/spec/s180.json): 215/55 R17 tyres (radius 334), the rim as it is seen
 *  (its flange, 228), the arches' lips at 358 round the hubs (the drawing's about 380: the style standard's gap,
 *  docs/systems/108 4.1) */
export const DIM = { length: 4840, width: 1780, height: 1470, wheelbase: 2850, axleF: 805, axleR: 3655, trackF: 1530, trackR: 1540, hubZ: 334, tyreR: 334, rimR: 228, archR: 358 } as const;
export const ZONES = { overhangF: { x: [0, 420], rise: 0.3, fall: 0.5 }, wheelbase: { x: [2560, 3250], rise: 0.35, fall: 0.35 }, overhangR: { x: [4050, DIM.length + 1], rise: 0.4, fall: 0.6 } } as const;
export const frameOf: (d?: Partial<FrameDims>) => Frame = frameMaker({ dim: DIM, archZ: [DIM.hubZ, DIM.hubZ], zones: ZONES, belt: 1000, top: 1470, knee: 0.15 });
export const STOCK_FRAME = frameOf();
