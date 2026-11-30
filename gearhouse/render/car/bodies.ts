// The bodies built whole from a hand-made model instead of the car kit (docs/systems/109 S5): a design whose base is a
// model body (core/design.ts MODEL_BASES) takes its mesh, its suspension's wheels and its cabin from here, where a kit
// base's go through render/car/design.ts designKit and the kit's assembly. One entry a body; the 959 is the first
// (render/car/p959: its control cage, its parts on their sockets), and the cage-built cars after it (the 993 next)
// join with an entry of the same shape. What every entry gives:
//   mesh      the whole car for a design: the model's body with the design's swaps (Design['body']['model']) and paint,
//             the suspension drawn and rigged about the model's hubs (Mesh.susp: the renderer turns and steers the
//             wheels on it as on a kit car's), the powertrain in its bay, the interior from the cabin's anchors with its
//             needles rigged (Mesh.dials)
//   wheels    the wheels the suspension is built about (the physics' kinematic tables come from the same linkage:
//             render/car/designsusp.ts)
//   gauges    what the cabin's dials are drawn for (the red line, the top speed, the boost)
//   open      the parts lifted off for the builder's engine view
//   anchors   where the speed effects start: the wing's tips, the tail lamps (render/live/trails.ts; also on the mesh)
import { coupeBumperF } from './external';
import { FEATURES } from '../../ui/features';
import { freeParts } from '../../core/placed';
import { stockParts } from './attach/stock';
import type { Design, ModelBaseId } from '../../core/design';
import { MODEL_OWN, plateOk, isModelBase } from '../../core/design';
import { CAR_599, CAR_N33, CAR_KREMLIN } from '../../core/names';
import { Build, KINDS, type CarAnchors, type Mesh, type MeshLine, type V } from './mesh';
import { p959Mesh, plateText, DIM, STOCK_FRAME, frameOf, buildShell, shellSkin, sockets, type Frame, type PlateText } from './p959';
import type { Skin } from './skin';
import type { Mark } from './p959/sockets';
import { interiorOfKit } from '../../core/frames';
import { wheelDims } from './wheelsize';
import type { LogoSlot } from '../../core/logos';
import { autoHinges, panelExtras, type PanelFinish } from './panels';
import { cabinClosure, closureTrim, CLOSURE_SUFFIXES } from './closure';
import { s180Model, s180Skin, s180Marks, s180Hubs, buildS180Shell, frameOf as s180FrameOf, STOCK_FRAME as S180_STOCK, DIM as S180_DIM } from './s180';
import { S180_CABIN, kremlinCabin } from './s180/cabin';
import { n33Cabin } from './n33/cabin';
import { n33Model, n33Skin, n33Marks, n33Hubs, buildN33Shell, frameOf as n33FrameOf, STOCK_FRAME as N33_STOCK, DIM as N33_DIM } from './n33';
import { addSuspension, type SuspWheel } from './suspension';
import { suspFor } from './suspension/setup';
import { addPowertrain, fromDesign, type Detail } from './powertrain';
import type { Site } from './powertrain/layout';
import type { StyleOpt } from './powertrain/style';
import { interiorMesh, INTERIORS, TRIMS, P959_CABIN, P959_GAUGES, type CabinAnchors, type GaugeCar, type InteriorOptions } from './interior';

export interface BodyMeshOpts { /** the powertrain's and the suspension's detail (2 the builder's, 1 the drive's) */ detail?: Detail; /** the look the machinery is drawn in (default: the setting's) */ style?: StyleOpt;
  /** the car's top speed (km/h) for the speedometer's scale (default: the real car's) */ topKmh?: number; /** leave the machinery out (a picture of the body alone) */ bare?: boolean }
export interface ModelBody { name: string; length: number; cabin: CabinAnchors; /** where the speed effects start (wing tips, tail lamps) */ anchors?: CarAnchors; mesh(d: Design, o?: BodyMeshOpts): Mesh; wheels(d: Design): { f: SuspWheel; r: SuspWheel }; gauges(d: Design, topKmh?: number): GaugeCar; open: readonly string[];
  /** where the logo slots are on this body as the design stretches it (docs/systems/127 §7, core/logos.ts): the nose's, the tail's, each wheel's centre, the steering wheel's */ logos?(d: Design): LogoSlot[] }

/** meshes laid into one: each one's parts renumbered after the ones before, its picture coordinates and needles' bones
 *  kept (zero where a mesh has none), its lines joined; the first mesh's rigs and creases stay */
export function joinMeshes(length: number, ...ms: Mesh[]): Mesh {
  const n = ms.reduce((s, m) => s + m.n, 0), names: string[] = [], pos = new Float32Array(n * 9), col = new Uint8Array(n * 3), gloss = new Float32Array(n), part = new Int16Array(n), kind = new Uint8Array(n), tex = new Uint8Array(n);
  const anyUv = ms.some(m => m.uv && m.uv.length === m.n * 9), uv = anyUv ? new Float32Array(n * 9) : undefined, shade = ms.some(m => m.shade?.length === m.n * 9) ? new Float32Array(n * 9) : undefined, anyDial = ms.some(m => m.dial), dial = anyDial ? new Uint8Array(n) : undefined;
  const skinUV = ms.some(m => m.skinUV?.length === m.n * 6) ? new Float32Array(n * 6).fill(NaN) : undefined, skin = ms.find(m => m.skin)?.skin;   /* a part made elsewhere: its picture's coordinates and the picture (docs/systems/132 §3) */
  const lines: MeshLine[] = [], partLines: MeshLine[] = [], creases: NonNullable<Mesh['creases']> = []; let t0 = 0;
  for (const m of ms) { const off = names.length; pos.set(m.pos, t0 * 9); col.set(m.col, t0 * 3); gloss.set(m.gloss, t0); kind.set(m.kind, t0); tex.set(m.tex, t0);
    for (let t = 0; t < m.n; t++) part[t0 + t] = m.part[t]! + off;
    names.push(...(m.names ?? Array.from({ length: Math.max(...m.part) + 1 }, () => '')));
    if (uv && m.uv && m.uv.length === m.n * 9) uv.set(m.uv, t0 * 9); if (shade && m.shade?.length === m.n * 9) shade.set(m.shade, t0 * 9); if (dial && m.dial) dial.set(m.dial, t0); if (skinUV && m.skinUV?.length === m.n * 6) skinUV.set(m.skinUV, t0 * 6);
    lines.push(...(m.lines ?? [])); partLines.push(...(m.partLines ?? [])); creases.push(...(m.creases ?? [])); t0 += m.n; }
  const first = ms[0]!;
  return { n, pos, col, gloss, part, kind, tex, length, names, decals: ms.flatMap(m => m.decals ?? []), ...(lines.length ? { lines } : {}), ...(partLines.length ? { partLines } : {}), ...(creases.length ? { creases } : {}),
    ...(uv ? { uv } : {}), ...(shade ? { shade } : {}), ...(skinUV ? { skinUV } : {}), ...(skin ? { skin } : {}), ...(dial ? { dial } : {}), ...(first.susp ? { susp: first.susp } : {}), ...(ms.find(m => m.dials) ? { dials: ms.find(m => m.dials)!.dials } : {}) }; }

/** the interior a design asks for: its set (docs/systems/115 §4-3: the stock cabin or the drift one, buckets and a cage)
 *  in its trim; an older design's from its kit (stripped: the drift set; as built: stock in black; luxurious: in tan) */
const cabinFor = (d: Design): InteriorOptions => { const p = d.interior ?? interiorOfKit(d.kit.interior); return { ...INTERIORS[p.set], trim: p.trim }; };
/** a plate's text from the design (a text the plate cannot draw: one made from the design's id) */
function plateOf(d: Design): PlateText { const t = d.body.model?.plate; if (plateOk(t)) { try { return plateText(t); } catch { /* not drawable: below */ } }
  let h = 7; for (const c of d.id) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; return plateText(h); }

// ---- the 959 ----
/** its wheels as the suspension takes them: the hubs' stations and tracks (p959/sockets.ts), the design's tyre widths
 *  (the drawn wheel is the model's own, its middle kept), the wheel's closed back as the kit's wheels have it */
function p959Wheels(d: Design, f: Frame = frameFor(d)): { f: SuspWheel; r: SuspWheel } { const [wf, wr] = d.kit.tyres, a = wheelDims({ tyreR: DIM.tyreR, rimR: 222, width: 235, rim: 17 }, wf, d.kit.rim), b = wheelDims({ tyreR: DIM.tyreR - 2, rimR: 222, width: 255, rim: 17 }, wr, d.kit.rim);
  return { f: { x: f.axleF, y: f.trackF / 2, r: a.tyreR, w: wf, rim: a.rimR, back: 0.6 * wf / 2 }, r: { x: f.axleR, y: f.trackR / 2, r: b.tyreR, w: wr, rim: b.rimR, back: 0.6 * wr / 2 } }; }
/** the frame a design's body is stretched by (docs/systems/115 §4-4) */
function frameFor(d: Design): Frame { const f = d.body.frame; return f && Object.values(f.dims).some(v => v) ? frameOf(f.dims) : STOCK_FRAME; }
/** the 959's powertrain site: the flat six hung behind the rear axle with its gearbox ahead, the two exhaust tips, the
 *  cabin's floor and tunnel (the same place as the style page's, render/car/styleparts.ts) */
const siteOf = (f: Frame): Site => { const z = (v: number) => f.at([0, 0, v])[2], tip = f.at([4258, 335, 256]);
  return { length: f.length, foot: 150 + f.ride, wheels: { f: { x: f.axleF, y: f.trackF / 2, r: DIM.tyreR, w: 235, z: DIM.hubZ }, r: { x: f.axleR, y: f.trackR / 2, r: DIM.tyreR - 2, w: 255, z: DIM.hubZ - 2 } },
    engine: { at: [f.axleR + 112, 0, z(440)], dir: '+x' }, tips: { x: tip[0], z: tip[2], y: [-tip[1], tip[1]], r: 40 }, cabin: { floor: z(170), x: [f.x(1350), f.x(P959_CABIN.rearX)], tunnel: [f.x(1350), 110, z(330)] } }; };
/** the 959's speed-effect anchors (render/live/trails.ts): the wing blade's outer trailing corners (its top, where the
 *  air leaves it) and the tail-lamp bar's outer halves, a little behind their faces; left (+y) first */
const anchorsOf = (f: Frame): CarAnchors => ({ tips: [f.at([4215, 760, 885]), f.at([4215, -760, 885])], lamps: [f.at([4262, 560, 623]), f.at([4262, -560, 623])] });
const P959_ANCHORS = anchorsOf(STOCK_FRAME);
/** the cabin's anchors carried by the frame: every place and height as the surface is, the half widths by the width's scale */
export function cabinOf(f: Frame, A: CabinAnchors = P959_CABIN): CabinAnchors { const z = (v: number) => f.at([0, 0, v])[2], y = (v: number) => v * f.kY;
  return { ...A, floorZ: z(A.floorZ), dashX: f.x(A.dashX), dashTopZ: z(A.dashTopZ), screenFoot: [f.x(A.screenFoot[0]), z(A.screenFoot[1])], screenTop: [f.x(A.screenTop[0]), z(A.screenTop[1])], screenHalf: [y(A.screenHalf[0]), y(A.screenHalf[1])],
    wheel: f.at(A.wheel), hip: f.at(A.hip), half: y(A.half), doorX: [f.x(A.doorX[0]), f.x(A.doorX[1])], sillZ: z(A.sillZ), beltZ: z(A.beltZ), tunnelZ: z(A.tunnelZ), rearX: f.x(A.rearX), shelfZ: z(A.shelfZ), roofZ: z(A.roofZ), roofHalf: y(A.roofHalf),
    ...(A.cowl ? { cowl: A.cowl.map(([w, x]) => [y(w), f.x(x)] as [number, number]) } : {}), ...(A.rear ? { rear: { seatX: [f.x(A.rear.seatX[0]), f.x(A.rear.seatX[1])] as [number, number], backTop: [f.x(A.rear.backTop[0]), z(A.rear.backTop[1])] as [number, number], shelf: [f.x(A.rear.shelf[0]), z(A.rear.shelf[1]), y(A.rear.shelf[2])] as [number, number, number] } } : {}),
    ...(A.doorIn ? { doorIn: A.doorIn.map(([h, w]) => [z(h), y(w)] as [number, number]) } : {}), ...(A.wellX !== undefined ? { wellX: f.x(A.wellX) } : {}), ...(A.rearHalf !== undefined ? { rearHalf: y(A.rearHalf) } : {}),
    ...(A.tunnelAt ? { tunnelAt: A.tunnelAt.map(([x, b, t, h]) => [f.x(x), y(b), y(t), z(h)] as [number, number, number, number]) } : {}) }; }
const P959: ModelBody = { name: CAR_599, length: DIM.length, cabin: P959_CABIN, anchors: P959_ANCHORS, wheels: p959Wheels, open: ['engineGrille', 'engineLid', 'rearWindow'],
  logos: d => { const f = frameFor(d); return logoSlotsOf({ front: [f.at([215, 0, 588]), [-0.4, 0, 0.92], 70, 70], rear: [f.at([4258, 0, 622]), [1, 0, 0], 160, 60], hubs: sockets(f).hubs, cabin: f === STOCK_FRAME ? P959_CABIN : cabinOf(f) }); },
  gauges: (d, topKmh) => ({ ...P959_GAUGES, redline: d.engine.redline, topKmh: topKmh ?? P959_GAUGES.topKmh, ...(d.engine.turbo ? { boostBar: d.engine.boost } : { boostBar: undefined }) }),
  mesh(d, o = {}) { const m = { ...MODEL_OWN.p959, ...d.body.model }, det = o.detail ?? 2, f = frameFor(d), anchors = anchorsOf(f);
    const body = p959Mesh({ ...(f === STOCK_FRAME ? {} : { dims: f.dims }), ...(d.body.glass !== undefined ? { glass: d.body.glass } : {}), ...(m.details === false ? { details: false } : {}), ...(m.smalls === false ? { smalls: false } : {}), ...(m.openings === false ? { openings: false } : {}), paint: d.body.paint, bumperF: m.bumperF, bumperR: m.bumperR, lamp: m.lamp, wheel: m.wheel, plate: plateOf(d), plateF: FEATURES.plates && m.plateF !== false, plateR: FEATURES.plates && m.plateR !== false, ...(d.body.parts ? { placed: d.body.parts } : {}), brake: !!o.bare, tyres: d.kit.tyres, rim: d.kit.rim });
    // the paint's gloss as the design sets it (the model is made at 0.6)
    const P = KINDS.indexOf('paint'); for (let t = 0; t < body.n; t++) if (body.kind[t] === P) body.gloss[t] = d.body.gloss;
    if (o.bare) return body;
    // the suspension about the model's hubs, its rig on the body's mesh; the powertrain in the bay behind the cabin
    const b = new Build(), S = addSuspension(b, suspFor('p959', d.susp), p959Wheels(d, f), { detail: det, setup: d.susp, ...(o.style ? { style: o.style } : {}) });
    addPowertrain(b, fromDesign(d), siteOf(f), { detail: det, ...(o.style ? { style: o.style } : {}) });
    const A = f === STOCK_FRAME ? P959_CABIN : cabinOf(f), io = cabinFor(d), mach = b.mesh(f.length), cab = interiorMesh({ ...io, cabin: A, gauges: this.gauges(d, o.topKmh), length: f.length });
    const C = closure(body, A, TRIMS[io.trim as keyof typeof TRIMS].door, ['door', 'doorGlass', 'bonnet'], ['doorGlass'], cab);   // the cabin's inner trim (docs/systems/134)
    return withPanels({ ...joinMeshes(f.length, body, C.mesh, mach, cab), susp: S.rig, anchors }, { door: ['door', 'doorGlass'], bonnet: ['bonnet'], card: s => cardsOf(s), bay: { bonnet: 200 } }, C.finish); } };

// ---- the N33 (docs/systems/117 R1, R2): its lump "차체 B", its glass sets and its own interior sets (right-hand drive:
//      the stock one with four dials, the four-spoke wheel and the centre stack's three gauges; the tuned one with a dished
//      wheel, buckets and a boost pod on the A pillar); its parts (R3) are still to come. The straight six lengthwise
//      under the bonnet, its clutch end at the bulkhead; its own multilinks (R4)
/** the N33's interior set for a design (the frame's two sets: stock, and the tuned one in the drift set's place) in its trim */
export const n33CabinFor = (d: Design): InteriorOptions => { const p = d.interior ?? interiorOfKit(d.kit.interior); return { ...INTERIORS[p.set === 'drift' ? 'n33Sport' : 'n33Stock'], trim: p.trim, ...(p.set === 'drift' ? { bucketColour: TRIMS[p.trim].seat } : {}) }; };
/** its cabin: the screen's foot at x 1370, z 962, its top at 2060, 1320; the doors 1530..2855, their skin's inside about
 *  800 from the middle at the elbow; the sill's top inside at 400; the rear wells from x 3290; right-hand drive */
export const N33_CABIN: CabinAnchors = { side: -1, floorZ: 200, dashX: 1720, dashTopZ: 925, screenFoot: [1545, 948], screenTop: [2070, 1318], screenHalf: [612, 490], wheel: [1990, -372, 845], rake: 22,
  hip: [2410, -372, 505], recline: 23, half: 780, doorX: [1530, 2855], sillZ: 400, beltZ: 918, tunnelHalf: 110, tunnelZ: 340, rearX: 3330, shelfZ: 700, roofZ: 1310, roofHalf: 510,
  // the door skin's inside (the skin less 24 mm: 836 at the elbow, 812 at z 800, the belt's 732), the card's front edge nearly upright
  doorIn: [[400, 812], [560, 818], [700, 815], [800, 790], [860, 756], [918, 708]], doorLean: 50, wellX: 3300, rearHalf: 610,
  // the transmission tunnel (docs/systems/117 §26): tall and wide under the centre stack over the clutch's bell and the
  // transfer case beside the gearbox, narrowing ahead of the seats to the console's (the cabin file's tunnel, 112 wide, 500 high)
  tunnelAt: [[1680, 200, 150, 590], [1925, 200, 150, 560], [1975, 118, 104, 510], [2950, 112, 100, 500], [3330, 112, 100, 470]],
  // the screen's foot as the cowl bows (measured on the shell: 1425 on the centre line, 1575 at the glass's corner)
  cowl: [[0, 1428], [200, 1440], [300, 1456], [400, 1486], [500, 1538], [560, 1566], [612, 1590], [700, 1612]],
  // the 2+2's rear seats between the doors' rear edge and the rear wells, their backs' top under the rear screen, the shelf to the screen's foot
  rear: { seatX: [2900, 3290], backTop: [3445, 905], shelf: [4020, 992, 520] } };
const n33FrameFor = (d: Design) => { const f = d.body.frame; return f && f.id === 'B33' && Object.values(f.dims).some(v => v) ? n33FrameOf(f.dims) : N33_STOCK; };
function n33Wheels(d: Design, f = n33FrameFor(d)): { f: SuspWheel; r: SuspWheel } { const [wf, wr] = d.kit.tyres, st = { tyreR: N33_DIM.tyreR, rimR: N33_DIM.rimR, width: 245, rim: 17 as const }, a = wheelDims(st, wf, d.kit.rim), b = wheelDims(st, wr, d.kit.rim);
  return { f: { x: f.axleF, y: f.trackF / 2, r: a.tyreR, w: wf, rim: a.rimR, back: 0.6 * wf / 2 }, r: { x: f.axleR, y: f.trackR / 2, r: b.tyreR, w: wr, rim: b.rimR, back: 0.6 * wr / 2 } }; }
const n33Site = (f: Frame): Site => { const z = (v: number) => f.at([0, 0, v])[2], tip = f.at([4560, 430, 300]);
  return { length: f.length, foot: 150 + f.ride, wheels: { f: { x: f.axleF, y: f.trackF / 2, r: N33_DIM.tyreR, w: 245, z: N33_DIM.hubZ }, r: { x: f.axleR, y: f.trackR / 2, r: N33_DIM.tyreR, w: 245, z: N33_DIM.hubZ } },
    engine: { at: [f.x(1640), 0, z(470)], dir: '-x' }, tips: { x: tip[0], z: tip[2], y: [tip[1] - 35, tip[1] + 35], r: 38 }, cabin: { floor: z(200), x: [f.x(1700), f.x(3290)], tunnel: [f.x(1700), 110, z(340)] } }; };
const n33Anchors = (f: Frame): CarAnchors => ({ tips: [f.at([4445, 640, 958]), f.at([4445, -640, 958])], lamps: [f.at([4535, 512, 815]), f.at([4535, -512, 815])] });
const N33: ModelBody = { name: CAR_N33, length: N33_DIM.length, cabin: N33_CABIN, anchors: n33Anchors(N33_STOCK), wheels: n33Wheels, open: ['bonnet'],
  logos: d => { const f = n33FrameFor(d); return logoSlotsOf({ front: [f.at([138, 0, 640]), [-1, 0, 0], 90, 50], rear: [f.at([4557, 0, 810]), [0.944, 0, 0.33], 110, 50], hubs: n33Hubs(f, d.kit.tyres), cabin: f === N33_STOCK ? N33_CABIN : cabinOf(f, N33_CABIN) }); },
  gauges: (d, topKmh) => ({ ...P959_GAUGES, set: 'coupe', redline: d.engine.redline, topKmh: topKmh ?? 260, odoKm: 3300, tripKm: 33.3, ...(d.engine.turbo ? { boostBar: d.engine.boost } : { boostBar: undefined }) }),
  mesh(d, o = {}) { const m = { ...MODEL_OWN.bnr33, ...d.body.model }, det = o.detail ?? 2, f = n33FrameFor(d);
    // the stock car's own parts (docs/systems/117 R3): the lump's stock set at its places on this frame, beside whatever plates the design placed
    const placed = m.stock && !freeParts(d.body.parts).length ? [...(d.body.parts ?? []), ...stockParts('bnr33', modelSkin({ ...d, body: { ...d.body, parts: undefined } })!.skin, f === N33_STOCK ? undefined : f.dims)] : d.body.parts;
    const body = n33Model({ ...(f === N33_STOCK ? {} : { dims: f.dims }), glass: d.body.glass === undefined ? 'stock' : d.body.glass, paint: d.body.paint, wheel: m.wheel, brake: !!o.bare, tyres: d.kit.tyres, rim: d.kit.rim,
      plate: plateOf(d), plateF: FEATURES.plates && d.body.model?.plateF !== false, plateR: FEATURES.plates && d.body.model?.plateR !== false, ...(placed ? { placed } : {}), ...(m.stock ? { stock: ['all'] as const } : {}) }).mesh;   // a plate is on unless the design took it off (the builder's way; the lump's own swaps take both off); none while the plates' switch is off (ui/features.ts)
    const P = KINDS.indexOf('paint'); for (let t = 0; t < body.n; t++) if (body.kind[t] === P) body.gloss[t] = d.body.gloss;
    if (o.bare) return body;
    const b = new Build(), S = addSuspension(b, suspFor('bnr33', d.susp), n33Wheels(d, f), { detail: det, setup: d.susp, ...(o.style ? { style: o.style } : {}) });
    addPowertrain(b, fromDesign(d), n33Site(f), { detail: det, ...(o.style ? { style: o.style } : {}) });
    // its interior made in Blender (docs/systems/119 section 15: render/car/n33/cabin.ts), the race model's and the close-up one's
    const cabOf = (lod: 'close' | 'race') => n33Cabin({ ...n33CabinFor(d), cabin: f === N33_STOCK ? N33_CABIN : cabinOf(f, N33_CABIN), gauges: this.gauges(d, o.topKmh), length: f.length, lod, ...(f === N33_STOCK ? {} : { at: (p: V) => f.at(p) }) });
    const mach = b.mesh(f.length), raceCab = cabOf('race'), C = closure(body, f === N33_STOCK ? N33_CABIN : cabinOf(f, N33_CABIN), TRIMS[n33CabinFor(d).trim as keyof typeof TRIMS].door, ['door', 'doorGlass', 'bonnet', 'bootLid'], ['doorGlass'], raceCab);   // the cabin's inner trim (docs/systems/134)
    const whole = (bd: Mesh, cab: Mesh) => withPanels({ ...joinMeshes(f.length, bd, C.mesh, mach, cab), susp: S.rig, anchors: n33Anchors(f) }, { door: ['door', 'doorGlass'], bonnet: ['bonnet'], boot: ['bootLid'], card: s => cardsOf(s) }, C.finish);
    const race = whole(body, raceCab), ext = f === N33_STOCK ? coupeBumperF(body) : null; return { ...race, close: whole(ext ?? body, cabOf('close')) }; } };   // behind a flag: the close-up model with the bumper made in Blender (docs/systems/132 §3)   // its own hinges once its shape agent exports them (Mesh.hinges)

// ---- the large saloon (docs/systems/119 K1): the body alone so far. Its cabin's places are a first reading of the
//      shell [~] for the logo slots and the figures; its interior sets (K2), its suspension's hard points and its
//      powertrain's site (K4) are still to come, so its mesh is the body, its inner panels, its trim's parts and wheels
export { S180_CABIN };
const s180FrameFor = (d: Design) => { const f = d.body.frame; return f && f.id === 'C180' && Object.values(f.dims).some(v => v) ? s180FrameOf(f.dims) : S180_STOCK; };
function s180Wheels(d: Design, f = s180FrameFor(d)): { f: SuspWheel; r: SuspWheel } { const [wf, wr] = d.kit.tyres, st = { tyreR: S180_DIM.tyreR, rimR: S180_DIM.rimR, width: 215, rim: 17 as const }, a = wheelDims(st, wf, d.kit.rim), b = wheelDims(st, wr, d.kit.rim);
  return { f: { x: f.axleF, y: f.trackF / 2, r: a.tyreR, w: wf, rim: a.rimR, back: 0.6 * wf / 2 }, r: { x: f.axleR, y: f.trackR / 2, r: b.tyreR, w: wr, rim: b.rimR, back: 0.6 * wr / 2 } }; }
const s180Anchors = (f: Frame): CarAnchors => ({ tips: [f.at([4700, 700, 1050]), f.at([4700, -700, 1050])], lamps: [f.at([4770, 560, 810]), f.at([4770, -560, 810])] });
const S180: ModelBody = { name: CAR_KREMLIN, length: S180_DIM.length, cabin: S180_CABIN, anchors: s180Anchors(S180_STOCK), wheels: s180Wheels, open: ['bonnet'],
  logos: d => { const f = s180FrameFor(d); return logoSlotsOf({ front: [f.at([100, 0, 700]), [-0.95, 0, 0.3], 70, 80], rear: [f.at([4760, 0, 985]), [1, 0, 0], 110, 60], hubs: s180Hubs(f, d.kit.tyres), cabin: f === S180_STOCK ? S180_CABIN : cabinOf(f, S180_CABIN) }); },
  gauges: (d, topKmh) => ({ set: 'saloon', redline: d.engine.redline, topKmh: topKmh ?? 180, odoKm: 1800, tripKm: 18, glow: '#f2f5ff' }),
  mesh(d, o = {}) { const m = { ...MODEL_OWN.s180, ...d.body.model }, f = s180FrameFor(d);
    const body = s180Model({ ...(f === S180_STOCK ? {} : { dims: f.dims }), glass: d.body.glass === undefined ? 'stock' : d.body.glass, paint: d.body.paint, trim: m.trim ?? null, tyres: d.kit.tyres, interior: !o.bare, ...(m.noBumperF ? { bumperF: false } : {}), ...(m.noBumperR ? { bumperR: false } : {}) }).mesh;
    const P = KINDS.indexOf('paint'); for (let t = 0; t < body.n; t++) if (body.kind[t] === P) body.gloss[t] = d.body.gloss;
    if (o.bare) return body;
    // its own interior (docs/systems/119 K2: render/car/s180/cabin.ts) in the cabin, in the trim's finish and the design's leather
    const cabOf = (lod: 'close' | 'race') => kremlinCabin({ cabin: f === S180_STOCK ? S180_CABIN : cabinOf(f, S180_CABIN), trim: m.trim === 'olympic' ? 'olympic' : 'tsar', colour: d.interior?.trim ?? 'black', gauges: this.gauges(d, o.topKmh), length: f.length, lod, ...(f === S180_STOCK ? {} : { at: (p: V) => f.at(p) }) });   // black leather unless the design names another
    const raceCab = cabOf('race'), H = body.hinges ?? [], C = closure(body, f === S180_STOCK ? S180_CABIN : cabinOf(f, S180_CABIN), TRIMS[(d.interior?.trim ?? 'black') as keyof typeof TRIMS].door, H.flatMap(h => h.parts), H.filter(h => h.kind === 'door').flatMap(h => h.parts.filter(p => /glass/i.test(p))), raceCab);   // the cabin's inner trim (docs/systems/134)
    const whole = (cab: Mesh) => withPanels({ ...joinMeshes(f.length, body, C.mesh, cab), ...(body.hinges ? { hinges: body.hinges } : {}), anchors: s180Anchors(f) }, undefined, C.finish);
    return { ...whole(raceCab), close: whole(cabOf('close')) }; } };   // the race model, the close-up one riding on it (docs/systems/132 §3)

// ---- the logo slots (docs/systems/127 §7) ----
/** a body's logo slots from its places: the nose's and the tail's emblems (middle, facing, size), the wheels' outer faces (a
 *  centre cap 62 mm across), the steering wheel's boss (60 mm, facing the driver up the column's rake) */
function logoSlotsOf(o: { front: [V, V, number, number]; rear: [V, V, number, number]; hubs: readonly { o: V; front: boolean }[]; cabin: CabinAnchors }): LogoSlot[] {
  const r = o.cabin.rake * Math.PI / 180, out: LogoSlot[] = [{ id: 'front', at: o.front[0], n: o.front[1], w: o.front[2], h: o.front[3] }, { id: 'rear', at: o.rear[0], n: o.rear[1], w: o.rear[2], h: o.rear[3] }];
  for (const h of o.hubs) out.push({ id: 'wheel', at: h.o, n: [0, h.o[1] > 0 ? 1 : -1, 0], w: 62, h: 62, wheel: (h.front ? 0 : 2) + (h.o[1] > 0 ? 0 : 1) });
  out.push({ id: 'steering', at: o.cabin.wheel, n: [Math.cos(r), 0, Math.sin(r)], w: 60, h: 60 }); return out; }

// ---- the opening panels (docs/systems/127 §6) ----
/** the interior's door card parts on a side (render/car/interior/parts.ts doorCards): they swing with the door */
const cardsOf = (s: 1 | -1) => { const n = s > 0 ? 'doorCardL' : 'doorCardR'; return [n, `${n}Roll`, `${n}Armrest`, `${n}Pocket`, `${n}Pull`, `${n}Insert`]; };
/** a body shell's closure for the cabin (docs/systems/134, render/car/closure.ts): its inner trim, to join after it, in the
 *  interior's trim colour; the opening panels' own parts left to their finish (render/car/panels.ts). The door's inside
 *  in the same trim */
function closure(body: Mesh, A: CabinAnchors, door: string, panels: readonly string[], doorGlass: readonly string[], cab?: Mesh): { mesh: Mesh; finish: PanelFinish } {
  return { mesh: cabinClosure(body, A, closureTrim(door), { skip: panels, doorGlass, ...(cab ? { occluder: cab } : {}) }).mesh, finish: { inner: { door: shade(door, 0.8) } } }; }
const shade = (hex: string, k: number) => { const v = parseInt(hex.slice(1), 16); return '#' + [(v >> 16) & 255, (v >> 8) & 255, v & 255].map(x => Math.round(x * k).toString(16).padStart(2, '0')).join(''); };
/** a whole car's mesh with its opening panels: the model's own hinges (Mesh.hinges, from its shape agent) or those its
 *  named panels imply, finished (shut faces, inner skins, brackets: render/car/panels.ts); a car without either stays as it is */
export function withPanels(M: Mesh, auto?: Parameters<typeof autoHinges>[1], finish?: PanelFinish): Mesh { const H0 = M.hinges?.length ? M.hinges : auto ? autoHinges(M, auto) : [];
  if (!H0.length) return M;
  // each panel takes the cabin closure's parts made for its own (its lining, its glass's seal and sill cap: docs/systems/134)
  const have = new Set(M.names ?? []), H = H0.map(h => ({ ...h, parts: [...h.parts, ...h.parts.flatMap(p => CLOSURE_SUFFIXES.map(x => p + x)).filter(n => have.has(n) && !h.parts.includes(n))] }));
  const { extra, hinges } = panelExtras(M, H, finish);
  return { ...joinMeshes(M.length, M, extra), ...(M.susp ? { susp: M.susp } : {}), ...(M.anchors ? { anchors: M.anchors } : {}), hinges }; }

/** a design's logo slots on its body (none for a body that does not say: a kit body) */
export const logoSlots = (d: Design): LogoSlot[] => isModelBase(d.body.base) ? MODEL_BODIES[d.body.base].logos?.(d) ?? [] : [];

/** the model-built bodies, by their base's id */
export const MODEL_BODIES: Record<ModelBaseId, ModelBody> = { p959: P959, bnr33: N33, s180: S180 };

/** the frame a model body's design is stretched by (its axles' places for the placed parts' figures, race/partsfig.ts) */
export const modelFrame = (d: Design): Frame | null => d.body.base === 'bnr33' ? n33FrameFor(d) : d.body.base === 's180' ? s180FrameFor(d) : d.body.base === 'p959' ? frameFor(d) : null;
/** a model body's skin as the design builds it (render/car/skin.ts: the builder's picking and the placed parts' rules,
 *  docs/systems/115 §5-2), and its stock plates' marks; the last few kept (a build is about a tenth of a second) */
const SKINS = new Map<string, { skin: Skin; marks: Mark[] }>();
export function modelSkin(d: Design): { skin: Skin; marks: Mark[] } | null {
  if (d.body.base === 's180') { const f = s180FrameFor(d), key = JSON.stringify(['s180', f.dims, d.body.glass ?? 'u']); let s = SKINS.get(key);
    if (!s) { s = { skin: s180Skin(buildS180Shell({ ...(f === S180_STOCK ? {} : { dims: f.dims }), glass: d.body.glass === undefined ? 'stock' : d.body.glass })), marks: s180Marks(f) }; if (SKINS.size > 4) SKINS.clear(); SKINS.set(key, s); } return s; }
  if (d.body.base === 'bnr33') { const f = n33FrameFor(d), key = JSON.stringify(['n33', f.dims, d.body.glass ?? 'u']); let s = SKINS.get(key);
    if (!s) { s = { skin: n33Skin(buildN33Shell({ ...(f === N33_STOCK ? {} : { dims: f.dims }), glass: d.body.glass === undefined ? 'stock' : d.body.glass })), marks: n33Marks(f) }; if (SKINS.size > 4) SKINS.clear(); SKINS.set(key, s); } return s; }
  if (d.body.base !== 'p959') return null;
  const m = { ...MODEL_OWN.p959, ...d.body.model }, f = frameFor(d), key = JSON.stringify([f.dims, d.body.glass ?? 'u', m.details, m.openings, m.bumperF, m.bumperR, m.lamp]); let s = SKINS.get(key);
  if (!s) { const S = buildShell({ ...(f === STOCK_FRAME ? {} : { dims: f.dims }), ...(d.body.glass !== undefined ? { glass: d.body.glass } : {}), ...(m.details === false ? { details: false } : {}), ...(m.openings === false ? { openings: false } : {}), bumperF: m.bumperF, bumperR: m.bumperR, lamps: m.lamp !== 'none' });
    s = { skin: shellSkin(S), marks: sockets(f).marks.filter(k => /^plate/.test(k.name)) }; if (SKINS.size > 4) SKINS.clear(); SKINS.set(key, s); }
  return s; }

/** a model body's cabin anchors as the design's frame stretches them (none for a kit body): where its interior and trim
 *  sit, for the cabin's closure and the cockpit's leak check (docs/systems/134) */
export function modelCabin(d: Design): CabinAnchors | null {
  if (d.body.base === 'p959') { const f = frameFor(d); return f === STOCK_FRAME ? P959_CABIN : cabinOf(f); }
  if (d.body.base === 'bnr33') { const f = n33FrameFor(d); return f === N33_STOCK ? N33_CABIN : cabinOf(f, N33_CABIN); }
  if (d.body.base === 's180') { const f = s180FrameFor(d); return f === S180_STOCK ? S180_CABIN : cabinOf(f, S180_CABIN); }
  return null; }
