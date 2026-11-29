// The cars the drift-game style is checked on (docs/systems/109, step S1): the style check page (ui/stylecheck.ts)
// shows them one at a time on the turntable. A car is one line here; the 959 (render/car/p959) joins when it is built:
//   { id: 'p959', name: '1987 Porsche 959', mesh: () => p959Mesh() },
import type { Mesh } from './mesh';
import { nsxKitMesh } from './mesh_nsx_kit';
import { mesh as f355KitMesh } from './mesh_f355_kit';
import { mesh as eb110KitMesh } from './mesh_eb110_kit';
import { interiorMesh, INTERIORS } from './interior';
import { p959Mesh } from './p959';
import { designMesh } from './design';
import { DESIGN_P959, DESIGN_S180, normalise } from '../../core/design';
import { MODEL_BODIES } from './bodies';
import type { GaugeCar } from './interior/gauges';
import { stockN33 } from '../../core/bodies';
import { s180Mesh } from './s180';

export interface StyleCar { id: string; name: string; mesh: () => Mesh; /** whose dials the interior's sheet is drawn for (none: the first car's) */ gauges?: GaugeCar; /** not a whole car (an interior on its own): it has no body panels to find lines on */ part?: boolean }
export const STYLE_CARS: StyleCar[] = [
  { id: 'p959', name: '1987 Porsche 959', mesh: () => p959Mesh() },
  // the lump with its stock set's surface parts but no head lamps (docs/systems/127 §1: the empty socket shades as the pod)
  { id: 'p959nolamp', name: '599 덩어리: 헤드램프 뗌', mesh: () => p959Mesh({ bumperF: 'std', bumperR: 'std', lamp: 'none', smalls: false, openings: false, glass: 'stock' }) },
  // the game's 959 (S5): its design's car, with the suspension rigged at the hubs, the powertrain and the cabin (render/car/bodies.ts)
  { id: 'p959game', name: '959: 게임의 차 (서스펜션·엔진·실내)', mesh: () => designMesh(DESIGN_P959, 0, 0, 0, 1) },
  // the game's 959 (S5): its design's car, with the suspension rigged at the hubs, the powertrain and the cabin (render/car/bodies.ts)
  { id: 'p959game', name: '959: 게임의 차 (서스펜션·엔진·실내)', mesh: () => designMesh(DESIGN_P959, 0, 0, 0, 1) },
  // the game's N33 (docs/systems/117): its stock design's car with the right-hand-drive cabin
  { id: 'n33game', name: 'N33: 게임의 차 (실내)', gauges: MODEL_BODIES.bnr33.gauges(normalise(stockN33())), mesh: () => designMesh(normalise(stockN33()), 0, 0, 0, 1) },
  // the large saloon's two trims as the body builds them (docs/systems/119 K1c: the lamps' close pictures in the game's own renderer)
  { id: 'kremlinOlympic', name: '크렘린: 올림픽 (차체와 순정 부품)', mesh: () => s180Mesh({ glass: 'stock', trim: 'olympic', paint: '#b9bdc3' }) },
  { id: 'kremlinTsar', name: '크렘린: 차르 (차체와 순정 부품)', mesh: () => s180Mesh({ glass: 'stock', trim: 'tsar', paint: '#e9e6dc' }) },
  { id: 'kremlinGameTsar', name: '크렘린: 차르, 게임의 차 (실내)', gauges: MODEL_BODIES.s180.gauges(DESIGN_S180), mesh: () => MODEL_BODIES.s180.mesh({ ...DESIGN_S180, body: { ...DESIGN_S180.body, paint: '#e9e6dc', model: { ...DESIGN_S180.body.model!, trim: 'tsar' } } }) },
  { id: 'kremlinGameOlympic', name: '크렘린: 올림픽, 게임의 차 (실내)', gauges: MODEL_BODIES.s180.gauges(DESIGN_S180), mesh: () => MODEL_BODIES.s180.mesh({ ...DESIGN_S180, body: { ...DESIGN_S180.body, paint: '#b9bdc3', model: { ...DESIGN_S180.body.model!, trim: 'olympic' } } }) },
  { id: 'nsx', name: '1990 Honda NSX (키트)', mesh: () => nsxKitMesh() },
  { id: 'f355', name: '1994 Ferrari F355 (키트)', mesh: () => f355KitMesh() },
  { id: 'eb110', name: '1991 Bugatti EB110 (키트)', mesh: () => eb110KitMesh() },
  // the interior on its own (docs/systems/109 section 4), in the 959's cabin: as built in three trims, stripped for drifting, and each behind a plain shell's windscreen
  { id: 'interior', name: '실내: 순정 (검정)', part: true, mesh: () => interiorMesh(INTERIORS.stock) },
  { id: 'interiorBrown', name: '실내: 순정 (갈색)', part: true, mesh: () => interiorMesh({ ...INTERIORS.stock, trim: 'brown' }) },
  { id: 'interiorTan', name: '실내: 순정 (황갈색)', part: true, mesh: () => interiorMesh({ ...INTERIORS.stock, trim: 'tan' }) },
  { id: 'interiorDrift', name: '실내: 드리프트 (버킷, 케이지)', part: true, mesh: () => interiorMesh(INTERIORS.drift) },
  { id: 'interiorOpen', name: '실내: 순정 (갈색), 운전석 문 열림', part: true, mesh: () => interiorMesh({ ...INTERIORS.stock, trim: 'brown', doors: 'R' }) },
  { id: 'interiorDriftOpen', name: '실내: 드리프트, 운전석 문 열림', part: true, mesh: () => interiorMesh({ ...INTERIORS.drift, doors: 'R' }) },
  { id: 'interiorBare', name: '실내: 순정 (갈색), 운전자·문 없음', part: true, mesh: () => interiorMesh({ ...INTERIORS.stock, trim: 'brown', doors: 'none', driver: false }) },
  { id: 'interiorDriftBare', name: '실내: 드리프트, 운전자·문 없음', part: true, mesh: () => interiorMesh({ ...INTERIORS.drift, doors: 'none', driver: false }) },
  { id: 'interiorShell', name: '실내: 순정, 유리 너머', part: true, mesh: () => interiorMesh({ ...INTERIORS.stock, trim: 'brown', preview: '#d8d6cf' }) },
  { id: 'interiorDriftShell', name: '실내: 드리프트, 유리 너머', part: true, mesh: () => interiorMesh({ ...INTERIORS.drift, preview: '#2f6fb5' }) },
];
