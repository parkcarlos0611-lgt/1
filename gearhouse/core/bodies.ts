// The bodies the game offers (docs/systems/113 V0): one list. The other bodies' code, data and tests stay; the game
// filters through this list (the builder's base choices, the garage's cards, the car picker, the race's field, the title
// car), as the settings' LOOKS_ON does for the looks. A body comes back (or a new one is added) by adding it here.
import type { BodyBase, Design } from './design';
import { fromPreset, newDesign, currentDesign, savedDesigns, type KeyStore } from './designstore';
import { CAR_599, CAR_N33, CAR_E46, CAR_AE86 } from './names';

/** the bodies switched on in the game, in the order offered (the first is a new design's; the race field stays the
 *  599's one-make, race/onemake.ts: the N33 is the player's to pick and drive, docs/systems/117 R4) */
export const ENABLED_BODIES: readonly BodyBase[] = ['p959', 'bnr33'];
/** the bodies a player's design may stand on beyond those (a frame's body picked in the builder's first step, offered
 *  nowhere else until it joins the list above); none now that the N33 has (R4) */
export const FRAME_ONLY_BODIES: readonly BodyBase[] = [];
/** a body on the lists (a design on any other is an old one: shown greyed, not driven, raced or opened) */
export const isEnabledBody = (b: unknown): b is BodyBase => (ENABLED_BODIES as readonly unknown[]).includes(b) || (FRAME_ONLY_BODIES as readonly unknown[]).includes(b);
/** a design whose body is on the list */
export const enabledDesign = (d: Design | null | undefined): boolean => !!d && isEnabledBody(d.body.base);
/** the body a new design starts on */
export const DEFAULT_BODY: BodyBase = ENABLED_BODIES[0]!;
/** a new design on the default body (a fresh id, a new plate; a model body as its lump: docs/systems/115 F1) */
export const starterDesign = (name?: string): Design => newDesign(DEFAULT_BODY, name);

/** the 959 as it left the works: its own design and one id (its runs are kept under it), its own plate and swaps */
let stock: Design | null = null;
export function stockP959(): Design { if (!stock) { const d = fromPreset('p959', CAR_599);
    stock = { ...d, id: 'p959stock', body: { ...d.body, model: { bumperF: 'std', bumperR: 'std', lamp: 'round', wheel: 'hollow5', plate: '08루 0599' } } }; }
  return structuredClone(stock); }

/** the N33 as it left the works (docs/systems/117 R4): its own design and one id, its lump with the stock glass and
 *  interior sets (B), its plates at their stock places (both on: the lump's are off), its stock paint */
let stockN: Design | null = null;
export function stockN33(): Design { if (!stockN) { const d = fromPreset('bnr33', CAR_N33);
    // its own parts (R3): the lump's stock set of free and hole parts put on at their places as the mesh is built
    // (`stock`: render/car/bodies.ts), its own 17 inch five-spoke wheel
    const { plateF: _f, plateR: _r, ...model } = d.body.model!; void _f; void _r;
    stockN = { ...d, id: 'n33stock', body: { ...d.body, glass: 'stock', model: { ...model, wheel: 'n5', stock: true, plate: '33너 3300' } }, interior: { set: 'stock', trim: 'black' } }; }
  return structuredClone(stockN!); }

/** the Blender package cars (docs/systems/139 §2-3e): driven as designs drawn from their packages (Design.pkg). The N33's
 *  is the stock N33's machinery on the package's wheels; the E46's machinery is its own stock spec (race/pkgcars.ts holds
 *  its published figures, which the drive takes over the design's estimate). Their ids keep their runs apart */
export const PKG_STOCK_IDS = ['n33pkg', 'e46stock', 'ae86stock'] as const;
export function stockN33Pkg(): Design { const d = stockN33(); return { ...d, id: 'n33pkg', name: CAR_N33, pkg: 'n33' }; }
/** the E46 M3 as it left the works: 3.2 L straight six (S54: 87 x 91 mm, individual throttles, 11.5:1, iron block), six-speed
 *  manual, rear drive with its variable limited-slip differential, ABS and stability control, hydraulic steering, 225/45 R18
 *  and 255/40 R18, MacPherson struts in front and a multilink rear; class S3 (343 PS). Its body is the package's; the
 *  design stands on the N33's base only for the physics' tables (race/pkgcars.ts replaces its geometry and figures) */
export function stockE46(): Design { const d = stockN33(), own = d.susp;
  return { ...d, id: 'e46stock', name: CAR_E46, tier: 'S3', pkg: 'e46',
    body: { ...d.body, paint: '#3b5f9a', model: { ...d.body.model!, plate: '46루 3246' } },
    engine: { ...d.engine, layout: 'I6', cc: 3246, valves: 4, redline: 8000, intake: 'itb', compression: 'high', sump: 'wet', block: 'iron', turbo: 0, boost: 0, intercooler: false, vtec: false, sequential: false, bs: 0.96 },
    drive: { gears: 6, gearbox: 'manual', final: 3.62, lsd: true, awd: false },
    kit: { ...d.kit, abs: true, tcs: true, steering: 'hydraulic', dampers: 'fixed', wing: false, diffuser: false, tyres: [225, 255], rim: 18 },
    susp: { front: { ...own.front, type: 'macpherson' }, rear: { ...own.rear, type: 'multilink' } } }; }

/** the AE86 (three-door hatchback GT-Apex, fixed lamps) as it left the works: 1.6 L twin-cam four (4A-GE: 81 x 77 mm, 16
 *  valves, a variable-length intake, 9.4:1, iron block), 130 PS gross at 6,600 rpm, red line 7,600, five-speed manual, rear
 *  drive on a live axle with a limited-slip differential, unassisted steering, 185/60 R14 (the design holds 16 inch rims: the
 *  physics takes the package's own 14 inch wheels); class N2. Its body and wheels are the package's, the design stands on the
 *  N33's base only for the physics' tables (race/pkgcars.ts replaces its geometry and figures) */
export function stockAE86(): Design { const d = stockN33(), own = d.susp;
  return { ...d, id: 'ae86stock', name: CAR_AE86, tier: 'N2', pkg: 'ae86',
    body: { ...d.body, paint: '#c8202a', model: { ...d.body.model!, plate: '86루 8686' } },
    engine: { ...d.engine, layout: 'I4', cc: 1587, valves: 4, redline: 7600, intake: 'variable', compression: 'mid', sump: 'wet', block: 'iron', turbo: 0, boost: 0, intercooler: false, vtec: false, sequential: false, bs: 1.05 },
    drive: { gears: 5, gearbox: 'manual', final: 4.3, lsd: true, awd: false },
    kit: { ...d.kit, abs: false, tcs: false, steering: 'manual', dampers: 'fixed', wing: false, diffuser: false, tyres: [185, 185], rim: 16 },
    susp: { front: { ...own.front, type: 'macpherson' }, rear: { ...own.rear, type: 'multilink' } } }; }

/** the package cars in the order the lists offer them (the first is the game's car where none is chosen) */
export const PKG_STOCK: readonly (() => Design)[] = [stockN33Pkg, stockE46, stockAE86];
/** the design to show and go on with, from the enabled ones: the one on the bench, else the last saved, else the stock 959.
 *  Without the old cars (`legacy` false, ui/features.ts legacyCars): the package car whose id is on the bench,
 *  else the first package car (a design read back from the store loses its package, so the stock one is made again) */
export function recentEnabled(s: KeyStore | null, legacy = true): Design { const cur = currentDesign(s);
  if (!legacy) { const cars = PKG_STOCK.map(f => f()); return cars.find(d => d.id === cur?.id) ?? cars[0]!; }
  if (cur && enabledDesign(cur)) return cur;
  return savedDesigns(s).find(enabledDesign) ?? stockP959(); }
