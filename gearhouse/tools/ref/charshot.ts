// The protagonist in the live renderer beside the user's picture (docs/systems/149 §8-4 S2): one contact sheet.
// Row 1: the picture's figure (cut from docs/reference/protagonist/user_style_ref.png), then our close model in the
// relaxed stand from the front, three-quarter, side and back; row 2: the picture's heads beside ours (front, smile,
// three-quarter); row 3: our head from the side, angry and surprised, the A pose, the world model; row 4: the world
// model beside a car under the track's sun. Built and shot by tools/ref/charshot.mjs; window.__char.done when drawn.
import { LiveRenderer, type LiveCar } from '../../render/live/renderer';
import { studioFloor } from '../../render/live/studio';
import { makeAtlas } from '../../render/live/style';
import { skinReady } from '../../render/live/gpu';
import { STYLE_CARS } from '../../render/car/stylecars';
import { charMesh, figureMesh, type CharPkg, type CharBody } from '../../render/char/charpkg';
import type { PkgGeom } from '../../render/car/pkg';
import pkgJson from '../../render/char/protag/head/char.json';
import wEyes from '../../render/char/protag/head/world_face_eyes.json';
import wMouth from '../../render/char/protag/head/world_face_mouth.json';
import wHair from '../../render/char/protag/head/world_hair.json';
import cEyes from '../../render/char/protag/head/close_face_eyes.json';
import cMouth from '../../render/char/protag/head/close_face_mouth.json';
import cHair from '../../render/char/protag/head/close_hair.json';
import bodyJson from '../../render/char/protag/body/char.json';
import bwShirt from '../../render/char/protag/body/world_shirt.json';
import bwArms from '../../render/char/protag/body/world_arms.json';
import bwJeans from '../../render/char/protag/body/world_jeans.json';
import bwSeams from '../../render/char/protag/body/world_seams.json';
import bwShoes from '../../render/char/protag/body/world_shoes.json';
import bwSoles from '../../render/char/protag/body/world_soles.json';
import bcShirt from '../../render/char/protag/body/close_shirt.json';
import bcArms from '../../render/char/protag/body/close_arms.json';
import bcJeans from '../../render/char/protag/body/close_jeans.json';
import bcSeams from '../../render/char/protag/body/close_seams.json';
import bcShoes from '../../render/char/protag/body/close_shoes.json';
import bcSoles from '../../render/char/protag/body/close_soles.json';
import bcLaces from '../../render/char/protag/body/close_laces.json';
import facePng from '../../render/char/protag/head/face.png';
import refPng from '../../docs/reference/protagonist/user_style_ref.png';

const head = pkgJson as unknown as CharPkg & { budget: Record<string, number> }, body = bodyJson as unknown as CharBody & { budget: Record<string, number> };
const hFiles: Record<string, PkgGeom> = { 'world_face_eyes.json': wEyes, 'world_face_mouth.json': wMouth, 'world_hair.json': wHair, 'close_face_eyes.json': cEyes, 'close_face_mouth.json': cMouth, 'close_hair.json': cHair };
const bFiles = { 'world_shirt.json': bwShirt, 'world_arms.json': bwArms, 'world_jeans.json': bwJeans, 'world_seams.json': bwSeams, 'world_shoes.json': bwShoes, 'world_soles.json': bwSoles,
  'close_shirt.json': bcShirt, 'close_arms.json': bcArms, 'close_jeans.json': bcJeans, 'close_seams.json': bcSeams, 'close_shoes.json': bcShoes, 'close_soles.json': bcSoles, 'close_laces.json': bcLaces } as unknown as Record<string, PkgGeom>;
const W = 1000, TW = 200, TB = 440, TH = 200, HB = 400, LAB = 22, H = LAB + TB + 2 * (LAB + TH) + LAB + HB;
const gl = document.getElementById('gl') as HTMLCanvasElement, sheet = document.getElementById('sheet') as HTMLCanvasElement;
sheet.width = W; sheet.height = H; const ctx = sheet.getContext('2d')!; ctx.fillStyle = '#d9d6d0'; ctx.fillRect(0, 0, W, H);
const Y1 = LAB, Y2 = Y1 + TB + LAB, Y3 = Y2 + TH + LAB, Y4 = Y3 + TH + LAB;

let L: LiveRenderer; try { L = new LiveRenderer(gl); } catch (e) { (globalThis as Record<string, unknown>).__char = { error: String(e) }; throw e; }
L.setGround(studioFloor()); L.setTrack(1, 30, 12, 0); L.setAtlas(makeAtlas(1024));
const fig = (pose: string, close: boolean, expr = 'neutral') => figureMesh(body, bFiles, head, hFiles, { pose, close, expr, texture: facePng });
const gStand = L.car(fig('stand', true)), gA = L.car(fig('apose', true)), gWorld = L.car(fig('stand', false));
const EX = ['neutral', 'smile', 'angry', 'surprised'], heads = EX.map(e => L.car(charMesh(head, hFiles, { expr: e, close: true, texture: facePng })));
const car = STYLE_CARS[0]!.mesh(), gc = L.car(car);
const ANG = -0.9, fx = Math.cos(ANG), fy = Math.sin(ANG), rx = Math.sin(ANG), ry = -Math.cos(ANG);
const dir = (x: number, y: number, z: number): [number, number, number] => { const l = Math.hypot(x, y, z); return [x / l, y / l, z / l]; };
/** the portrait light (the picture's): from in front, the viewer's left and above */
const KEY = dir(-fx * 0.75 - rx * 0.6, -fy * 0.75 - ry * 0.6, 0.75);
/** the track's sun for the car panel */
const SUN = (() => { const az = 70 * Math.PI / 180, el = 40 * Math.PI / 180; return [Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)] as [number, number, number]; })();
const at = (g: LiveCar['g'], x: number, y: number, z: number, yaw: number): LiveCar => ({ g, x, y, z, yaw, roll: 0, pitch: 0, steerL: 0, steerR: 0, spin: 0, player: false });
const opts = (sun: [number, number, number]) => ({ look: 4, closeUp: true, glass: 0.8, rays: false, bloomK: 0, dof: 0, art: false, outW: 1, outK: 1, sun, style: { shade: 'band' as const, inner: 'tone' as const, outline: true, lines: true, post: true, atlas: true, dpr: 1 } });
/** one thing in a tile, turned `turn` from facing the eye; zc the height (m) at the tile's middle, mm a pixel */
function tile(g: LiveCar['g'], turn: number, x: number, y: number, w: number, h: number, zc: number, mm: number, z0 = 0) { gl.width = w; gl.height = h;
  L.render({ x: 0, y: 0, z: zc, ang: ANG, pitch: 3, mm, W: w, H: h, cy: 0.5 }, [at(g, 0, 0, z0, ANG + Math.PI + turn)], [], [], opts(KEY)); ctx.drawImage(gl, x, y); }
const headTile = (g: LiveCar['g'], turn: number, col: number, y: number) => tile(g, turn, col * TW, y, TW, TH, 1.185, 1.85, 1.0);
const bodyTile = (g: LiveCar['g'], turn: number, col: number, mm = 4.1) => tile(g, turn, col * TW, Y1, TW, TB, 0.875, mm);
function refs() { const img = new Image(); return new Promise<void>(res => { img.onload = () => {
  // the picture's figure (its T pose, 510 px tall) in the first tile; its heads (160 px squares) beside ours
  ctx.drawImage(img, 300, 0, 220, 530, 9, Y1 + 2, 182, 438);
  ctx.drawImage(img, 139 - 80, 549, 160, 160, 0, Y2, TW, TH); ctx.drawImage(img, 317 - 80, 549, 160, 160, 2 * TW, Y2, TW, TH); res(); }; img.src = refPng; }); }
function panelCar() { gl.width = W; gl.height = HB;
  const dist = 7.4, cp = Math.cos(12 * Math.PI / 180), sp = Math.sin(12 * Math.PI / 180), tz = 0.75, eye: [number, number, number] = [-Math.cos(ANG) * cp * dist, -Math.sin(ANG) * cp * dist, tz + sp * dist];
  const yaw = 160 * Math.PI / 180, hx = -Math.cos(ANG) * 0.6 + Math.sin(ANG) * 2.0, hy = -Math.sin(ANG) * 0.6 - Math.cos(ANG) * 2.0, face = ANG + Math.PI - 0.5;
  L.render({ x: 0, y: 0, z: tz, ang: ANG, pitch: 12, mm: 6, W, H: HB, cy: 0.55, eye, fov: 28, near: 0.2 }, [at(gc, 0, 0, -0.015, yaw), at(gWorld, hx, hy, 0, face)], [], [], opts(SUN)); ctx.drawImage(gl, 0, Y4); }
function label() { ctx.font = '600 14px "Noto Sans KR", sans-serif'; ctx.fillStyle = '#222';
  const row = (y: number, s: string) => ctx.fillText(s, 10, y - 6);
  row(Y1, '사용자 그림 | 게임 렌더러 근접 모델(편히 선 자세): 정면 · 3/4 · 옆 · 뒤 — 몸 ' + body.budget.close + ' + 머리 ' + head.budget.close + ' 삼각형');
  row(Y2, '사용자 그림 무표정 | 우리 정면 | 사용자 그림 웃음 | 우리 웃음 | 우리 3/4 (앞-왼쪽 빛)');
  row(Y3, '우리 옆 · 화남 · 놀람 | A 자세 | 월드 모델 (몸 ' + body.budget.world + ' + 머리 ' + head.budget.world + ')');
  row(Y4, '월드 모델, 차와 같은 해'); }
let tries = 0; const go = async () => { if (![gStand, gA, gWorld, ...heads].every(g => g.skinTex?.ready) && tries++ < 100) { setTimeout(go, 100); return; }
  await refs();
  bodyTile(gStand, 0, 1); bodyTile(gStand, -0.8, 2); bodyTile(gStand, -Math.PI / 2, 3); bodyTile(gStand, Math.PI, 4);
  headTile(heads[0]!, 0, 1, Y2); headTile(heads[1]!, 0, 3, Y2); headTile(heads[0]!, -0.8, 4, Y2);
  headTile(heads[0]!, -Math.PI / 2, 0, Y3); headTile(heads[2]!, 0, 1, Y3); headTile(heads[3]!, 0, 2, Y3);
  tile(gA, 0, 3 * TW, Y3, TW, TH, 0.875, 9.0); tile(gWorld, -0.6, 4 * TW, Y3, TW, TH, 0.875, 9.0);
  panelCar(); label(); (globalThis as Record<string, unknown>).__char = { done: true }; };
skinReady.fn = () => {}; setTimeout(go, 50);
