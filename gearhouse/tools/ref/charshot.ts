// The protagonist's head in the live renderer beside the user's picture (docs/systems/149 §8-2 S1b): one contact sheet.
// Row 1: the four expression heads cut from docs/reference/protagonist/user_style_ref.png; row 2: our close model in the
// same four expressions from the front, at the same framing; row 3: three-quarter, side, back three-quarter, and the
// world model (its own scale bar); row 4: the world model and the S0 box doll beside a car under the track's sun.
// Built and shot by tools/ref/charshot.mjs; window.__char.done when drawn.
import { LiveRenderer, type LiveCar } from '../../render/live/renderer';
import { studioFloor } from '../../render/live/studio';
import { makeAtlas } from '../../render/live/style';
import { skinReady } from '../../render/live/gpu';
import { STYLE_CARS } from '../../render/car/stylecars';
import { Build, type Mesh, type V } from '../../render/car/mesh';
import { charMesh, type CharPkg } from '../../render/char/charpkg';
import type { PkgGeom } from '../../render/car/pkg';
import pkgJson from '../../render/char/protag/head/char.json';
import wEyes from '../../render/char/protag/head/world_face_eyes.json';
import wMouth from '../../render/char/protag/head/world_face_mouth.json';
import wHair from '../../render/char/protag/head/world_hair.json';
import cEyes from '../../render/char/protag/head/close_face_eyes.json';
import cMouth from '../../render/char/protag/head/close_face_mouth.json';
import cHair from '../../render/char/protag/head/close_hair.json';
import facePng from '../../render/char/protag/head/face.png';
import refPng from '../../docs/reference/protagonist/user_style_ref.png';

const pkg = pkgJson as unknown as CharPkg & { budget: Record<string, number> }, files: Record<string, PkgGeom> = { 'world_face_eyes.json': wEyes, 'world_face_mouth.json': wMouth, 'world_hair.json': wHair,
  'close_face_eyes.json': cEyes, 'close_face_mouth.json': cMouth, 'close_hair.json': cHair };
const T = 250, W = T * 4, HB = 420, LAB = 22, H = 3 * (T + LAB) + HB + LAB, gl = document.getElementById('gl') as HTMLCanvasElement, sheet = document.getElementById('sheet') as HTMLCanvasElement;
sheet.width = W; sheet.height = H; const ctx = sheet.getContext('2d')!; ctx.fillStyle = '#d9d6d0'; ctx.fillRect(0, 0, W, H);

/** the S0 box doll: an octagon loft a limb, every part faceted (kind 'facet'); about 1.70 m with the head; the head's neck foot at z 1290 */
function doll(cx: number): Mesh { const b = new Build();
  const loft = (rings: [number, number, number, number, number][], n = 8) => { for (let i = 0; i + 1 < rings.length; i++) { const [z0, rx0, ry0, x0, y0] = rings[i]!, [z1, rx1, ry1, x1, y1] = rings[i + 1]!;
      for (let k = 0; k < n; k++) { const a = 2 * Math.PI * (k + 0.5) / n, c = 2 * Math.PI * (k + 1.5) / n, p = (z: number, rx: number, ry: number, x: number, y: number, t: number): V => [cx + x + rx * Math.cos(t), y + ry * Math.sin(t), z];
        b.quad(p(z0, rx0, ry0, x0, y0, a), p(z0, rx0, ry0, x0, y0, c), p(z1, rx1, ry1, x1, y1, c), p(z1, rx1, ry1, x1, y1, a)); } } };
  b.name('shirt').mat('#f3eee4', 0.1, 'facet'); loft([[930, 105, 175, 0, 0], [1100, 98, 165, 0, 0], [1290, 110, 195, 0, 0], [1395, 95, 205, 0, 0], [1420, 50, 120, 0, 0]]);
  for (const s of [1, -1]) loft([[1390, 55, 50, 0, s * 205], [1330, 60, 62, 0, s * 225], [1240, 52, 52, 0, s * 245]]);
  b.name('arm').mat('#f6b47a', 0.1, 'facet'); for (const s of [1, -1]) loft([[1250, 38, 38, 0, s * 245], [1020, 34, 34, 0, s * 262], [820, 30, 30, -10, s * 268], [760, 34, 30, -10, s * 270]], 6);
  b.name('jeans').mat('#3f5f9c', 0.1, 'facet'); loft([[950, 108, 178, 0, 0], [870, 110, 182, 0, 0]]); for (const s of [1, -1]) loft([[880, 82, 82, 0, s * 92], [520, 70, 72, 0, s * 98], [140, 70, 74, 0, s * 104], [90, 74, 78, 0, s * 104]]);
  b.name('shoe').mat('#f1f1ee', 0.1, 'facet'); for (const s of [1, -1]) loft([[110, 60, 50, -10, s * 104], [60, 75, 55, -45, s * 104], [0, 82, 58, -45, s * 104]], 6);
  const M = b.mesh(pkg.length); M.lines = []; return M; }

let L: LiveRenderer; try { L = new LiveRenderer(gl); } catch (e) { (globalThis as Record<string, unknown>).__char = { error: String(e) }; throw e; }
L.setGround(studioFloor()); L.setTrack(1, 30, 12, 0); L.setAtlas(makeAtlas(1024));
const EX = ['neutral', 'smile', 'angry', 'surprised'], heads = EX.map(e => charMesh(pkg, files, { expr: e, close: true, texture: facePng })), world = charMesh(pkg, files, { texture: facePng });
const gh = heads.map(M => L.car(M)), gw = L.car(world); let cx = 0, nx = 0; for (let i = 0; i < world.n * 9; i += 3) if (world.pos[i + 2]! < 40) { cx += world.pos[i]!; nx++; }
const gd = L.car(doll(cx / Math.max(1, nx))), car = STYLE_CARS[0]!.mesh(), gc = L.car(car);
const ANG = -0.9, fx = Math.cos(ANG), fy = Math.sin(ANG), rx = Math.sin(ANG), ry = -Math.cos(ANG);
const dir = (x: number, y: number, z: number): [number, number, number] => { const l = Math.hypot(x, y, z); return [x / l, y / l, z / l]; };
/** the portrait light (the picture's): from in front, the viewer's left and above */
const KEY = dir(-fx * 0.75 - rx * 0.6, -fy * 0.75 - ry * 0.6, 0.75);
/** the track's sun for the car panel */
const SUN = (() => { const az = 70 * Math.PI / 180, el = 40 * Math.PI / 180; return [Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)] as [number, number, number]; })();
const at = (g: LiveCar['g'], x: number, y: number, z: number, yaw: number): LiveCar => ({ g, x, y, z, yaw, roll: 0, pitch: 0, steerL: 0, steerR: 0, spin: 0, player: false });
const opts = (sun: [number, number, number]) => ({ look: 4, closeUp: true, glass: 0.8, rays: false, bloomK: 0, dof: 0, art: false, outW: 1, outK: 1, sun, style: { shade: 'band' as const, inner: 'tone' as const, outline: true, lines: true, post: true, atlas: true, dpr: 1 } });
/** one head in a tile: turned `turn` from facing the eye, the head's middle (about 0.16 m over the neck's foot) at the tile's middle */
function tile(g: LiveCar['g'], turn: number, col: number, row: number, mm = 1.3) { gl.width = T; gl.height = T;
  const face = ANG + Math.PI, zc = 1.0 + 0.17;
  L.render({ x: 0, y: 0, z: zc, ang: ANG, pitch: 3, mm, W: T, H: T, cy: 0.5 }, [at(g, 0, 0, 1.0, face + turn)], [], [], opts(KEY));
  ctx.drawImage(gl, col * T, LAB + row * (T + LAB)); }
function refRow() { const img = new Image(); return new Promise<void>(res => { img.onload = () => {
  // the picture's four heads: 160 px squares, the framing of our tiles (its chin to hair top, 140 px, taken as our 0.286 m)
  [139, 317, 495, 673].forEach((x, i) => ctx.drawImage(img, x - 80, 549, 160, 160, i * T, LAB, T, T)); res(); }; img.src = refPng; }); }
function panelCar() { gl.width = W; gl.height = HB;
  const dist = 7.4, cp = Math.cos(12 * Math.PI / 180), sp = Math.sin(12 * Math.PI / 180), tz = 0.75, eye: [number, number, number] = [-Math.cos(ANG) * cp * dist, -Math.sin(ANG) * cp * dist, tz + sp * dist];
  const yaw = 160 * Math.PI / 180, hx = -Math.cos(ANG) * 0.6 + Math.sin(ANG) * 2.0, hy = -Math.sin(ANG) * 0.6 - Math.cos(ANG) * 2.0, face = ANG + Math.PI - 0.5;
  L.render({ x: 0, y: 0, z: tz, ang: ANG, pitch: 12, mm: 6, W, H: HB, cy: 0.55, eye, fov: 28, near: 0.2 }, [at(gc, 0, 0, -0.015, yaw), at(gd, hx, hy, 0, face), at(gw, hx, hy, 1.335 - 0.045, face)], [], [], opts(SUN)); ctx.drawImage(gl, 0, 3 * (T + LAB) + LAB); }
function label() { ctx.font = '600 14px "Noto Sans KR", sans-serif'; ctx.fillStyle = '#222';
  const row = (y: number, s: string) => ctx.fillText(s, 10, y);
  row(16, '사용자 그림 (무표정 · 웃음 · 화남 · 놀람)'); row(T + LAB + 16, '게임 렌더러: 근접 모델 ' + pkg.budget.close + '삼각형, 같은 순서, 정면 (앞-왼쪽 빛)');
  row(2 * (T + LAB) + 16, '3/4 · 옆 · 뒤 3/4 · 월드 모델(' + pkg.budget.world + '삼각형)'); row(3 * (T + LAB) + 16, '월드 모델 + 상자 인형, 차와 같은 해'); }
let tries = 0; const go = async () => { if (!gh.every(g => g.skinTex?.ready) && tries++ < 100) { setTimeout(go, 100); return; }
  await refRow(); gh.forEach((g, i) => tile(g, 0, i, 1)); tile(gh[0]!, -0.8, 0, 2); tile(gh[0]!, -Math.PI / 2, 1, 2); tile(gh[0]!, -2.4, 2, 2); tile(gw, -0.5, 3, 2);
  panelCar(); label(); (globalThis as Record<string, unknown>).__char = { done: true }; };
skinReady.fn = () => {}; setTimeout(go, 50);
