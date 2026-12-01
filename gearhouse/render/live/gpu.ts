// The live renderer's GPU side (review 99, brief 72 steps 1-3): WebGL2 programs, a mesh's buffers, matrices.
// Meshes keep the car files' axes (x back from the nose, y to the car's right, z up, mm); a model matrix puts them in
// the world (x east, y north, z up, metres).
import { brakeMarks } from './brakeglow';
import { TURN_NAME, isAmber } from '../car/lamps';
import { hingeRig, panelBones, type HingeRig } from '../car/hinge';
import { KINDS, SKIN_CUT, wheelsOf, type Mesh, type CabPaint, type Decal, type V, type SkinTex, decalPicture } from '../car/mesh';
import { surfaceNormals, hullNormals, hardEdgeLines, seamLines } from '../car/edges';
import { outlineShare, autoAtlasUV, CHAR_KINDS } from './style';
import { lineFrames } from './grooves';
import { skinPicture, skinHeld } from './skinpics';
import { boneAt, type SuspRig } from '../car/suspension';
import type { EngineRig } from '../car/powertrain/internals';
import type { DialRig } from '../car/interior/gauges';

export type M4 = Float32Array;
export const m4 = (): M4 => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; };
/** a times b (column-major, as GL reads them) */
export function mul(a: M4, b: M4): M4 { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r]! * b[c * 4 + k]!; o[c * 4 + r] = s; } return o; }
export function translate(x: number, y: number, z: number): M4 { const m = m4(); m[12] = x; m[13] = y; m[14] = z; return m; }
export function scale(s: number): M4 { const m = m4(); m[0] = m[5] = m[10] = s; return m; }
/** turns about an axis through the origin: 'x', 'y' or 'z', by a (rad), the usual right-handed way */
export function rot(axis: 'x' | 'y' | 'z', a: number): M4 { const m = m4(), c = Math.cos(a), s = Math.sin(a);
  if (axis === 'z') { m[0] = c; m[1] = s; m[4] = -s; m[5] = c; } else if (axis === 'x') { m[5] = c; m[6] = s; m[9] = -s; m[10] = c; } else { m[0] = c; m[2] = -s; m[8] = s; m[10] = c; } return m; }
/** a mesh's own axes to the world: its middle (half its length along x) on the ground point (x, y, z) facing heading h
 *  (the nose, -x, toward h), mm to metres. The files' +y goes to the left of the heading: the baked renderer draws the
 *  files so (its mirror, asDrawn), and the cars, the stands and the sheets were all checked against those pictures */
export function placeMesh(len: number, x: number, y: number, z: number, h: number): M4 { const c = Math.cos(h), s = Math.sin(h), m = new Float32Array(16);
  m[0] = -c / 1000; m[1] = -s / 1000; m[4] = -s / 1000; m[5] = c / 1000; m[10] = 1 / 1000; m[15] = 1;
  m[12] = x + c * len / 2000; m[13] = y + s * len / 2000; m[14] = z; return m; }

export function program(gl: WebGL2RenderingContext, vs: string, fs: string): WebGLProgram { const p = gl.createProgram()!;
  for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]] as const) { const s = gl.createShader(t)!; gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(s) + '\n' + src.split('\n').map((l, i) => `${i + 1} ${l}`).join('\n')); gl.attachShader(p, s); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(p)); return p; }

/** one drawable piece: a vertex array (position, face normal, colour, gloss, kind, part) and its count */
export interface Part { vao: WebGLVertexArrayObject; n: number; lamps?: LampAt[]; /** its buffers, to free them */ bufs?: WebGLBuffer[]; /** what it was made from, for the drift-game style's layers added when first drawn so (styleUp) */ src?: { M: Mesh; tris: number[] }; styled?: boolean }
export const ATTR = { pos: 0, nor: 1, col: 2, gloss: 3, kind: 4, part: 5, smooth: 6, lamp: 7, lampAx: 8, lampRt: 9, /** the suspension's parts only: the bone each corner hangs on */ bone: 10,
  /** the drift-game style's layers (docs/systems/109 §5, styleUp): the inverted hull's normal and the part's share of the outline (-1: a raised seam strip, hidden while the drawn lines are on); the normal smoothed per surface; the atlas's coordinates */ hull: 11, surf: 12, atl: 13, /** a part made elsewhere: its corners on the car's own picture (u, v, 1; docs/systems/132 §3) */ skin: 14 } as const;
/** a lamp's face found in a mesh (review 117): its middle and the way it looks (mm, the file's axes), its radius; 1 a head lamp, 2 a tail lamp, 3 a turn signal */
export interface LampAt { c: [number, number, number]; ax: [number, number, number]; R: number; flag: number }
/** triangles of a mesh (by index) into a vertex array; `glass`: only the glass and shine, else everything but them */
function upload(gl: WebGL2RenderingContext, M: Mesh, tris: number[], about?: [number, number, number], bone?: number[]): Part {
  const n = tris.length * 3, P = new Float32Array(n * 3), N = new Float32Array(n * 3), C = new Uint8Array(n * 3), G = new Float32Array(n), K = new Float32Array(n), Q = new Float32Array(n);
  tris.forEach((t, j) => { const q = t * 9, p = M.pos, ax = p[q + 3]! - p[q]!, ay = p[q + 4]! - p[q + 1]!, az = p[q + 5]! - p[q + 2]!, bx = p[q + 6]! - p[q]!, by = p[q + 7]! - p[q + 1]!, bz = p[q + 8]! - p[q + 2]!;
    let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx; const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
    for (let k = 0; k < 3; k++) { const v = j * 3 + k; P[v * 3] = p[q + k * 3]! - (about?.[0] ?? 0); P[v * 3 + 1] = p[q + k * 3 + 1]! - (about?.[1] ?? 0); P[v * 3 + 2] = p[q + k * 3 + 2]! - (about?.[2] ?? 0);
      N[v * 3] = nx; N[v * 3 + 1] = ny; N[v * 3 + 2] = nz; C[v * 3] = M.col[t * 3]!; C[v * 3 + 1] = M.col[t * 3 + 1]!; C[v * 3 + 2] = M.col[t * 3 + 2]!; G[v] = M.gloss[t]!; K[v] = M.kind[t]!; Q[v] = M.part[t]!; } });
  const SK = skinCorners(M, tris), S = shadeOver(smoothNormals(P, N, K, Q), M, tris), LP = lampFaces(P, N, K, Q, C, M.names, SK);
  const vao = gl.createVertexArray()!; gl.bindVertexArray(vao); const bufs: WebGLBuffer[] = [];
  const buf = (loc: number, data: ArrayBufferView, size: number, type: number, normalized = false) => { const b = gl.createBuffer()!; bufs.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, type, normalized, 0, 0); };
  buf(ATTR.pos, P, 3, gl.FLOAT); buf(ATTR.nor, N, 3, gl.FLOAT); buf(ATTR.col, C, 3, gl.UNSIGNED_BYTE, true); buf(ATTR.gloss, G, 1, gl.FLOAT); buf(ATTR.kind, K, 1, gl.FLOAT); buf(ATTR.part, Q, 1, gl.FLOAT); buf(ATTR.smooth, S, 3, gl.FLOAT); buf(ATTR.lamp, LP.uv, 4, gl.FLOAT); buf(ATTR.lampAx, LP.ax, 3, gl.FLOAT); buf(ATTR.lampRt, LP.rt, 3, gl.FLOAT);
  if (bone) { const B = new Float32Array(n); bone.forEach((b, j) => { B[j * 3] = B[j * 3 + 1] = B[j * 3 + 2] = b; }); buf(ATTR.bone, B, 1, gl.FLOAT); }
  if (SK) buf(ATTR.skin, SK, 3, gl.FLOAT);
  gl.bindVertexArray(null); return { vao, n, lamps: LP.lamps, bufs, src: { M, tris } }; }
/** the corners' coordinates on the car's own picture (u, v flipped to the picture's rows from the top, 1; 2 on a cutout
 *  triangle, its u back to 0..1: docs/systems/139 §2-2a), zero where a triangle has none; null when none has */
export function skinCorners(M: Mesh, tris: readonly number[]): Float32Array | null { const U = M.skinUV; if (!U || U.length !== M.n * 6 || !tris.some(t => U[t * 6] === U[t * 6])) return null;
  const out = new Float32Array(tris.length * 9); tris.forEach((t, j) => { if (U[t * 6] !== U[t * 6]) return; const cut = U[t * 6]! >= SKIN_CUT - 1;
    for (let k = 0; k < 3; k++) out.set([U[t * 6 + k * 2]! - (cut ? SKIN_CUT : 0), 1 - U[t * 6 + k * 2 + 1]!, cut ? 2 : 1], (j * 3 + k) * 3); }); return out; }
/** the car's own picture on the GPU: at once from pixels, or when its file has loaded (until then the part's own colour alone) */
type SkinGpu = { tex: WebGLTexture; ready: boolean; /** a picture from a file: its address, and how many meshes hold it */ url?: string; n?: number; /** freed before its file came */ gone?: boolean };
/** the pictures that came from files, one texture an address (a cabin's picture serves the race model, the close-up one and every car of the model) */
const SKIN_URLS = new WeakMap<WebGL2RenderingContext, Map<string, SkinGpu>>();
function skinTexture(gl: WebGL2RenderingContext, S: SkinTex): SkinGpu { let M = SKIN_URLS.get(gl); if (!M) SKIN_URLS.set(gl, M = new Map());
  if ('url' in S) { const had = M.get(S.url); if (had) { had.n = (had.n ?? 1) + 1; return had; } }
  const tex = gl.createTexture()!, o: SkinGpu = { tex, ready: false };
  const params = () => { gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.generateMipmap(gl.TEXTURE_2D); };
  if ('rgba' in S) { gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, S.w, S.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, S.rgba); params(); o.ready = true; return o; }
  o.url = S.url; o.n = 1; M.set(S.url, o);
  // a picture decoded beforehand (render/live/skinpics.ts, the loading cover) goes up now: the car's first frame has it
  const up = (img: HTMLImageElement) => { if (o.gone) return; gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img); params(); o.ready = true; };
  const now = skinHeld(S.url); if (now) { up(now); return o; }
  void skinPicture(S.url).then(img => { if (img) { up(img); if (o.ready) skinReady.fn?.(); } }); return o; }
/** a mesh lets its picture go: a file's picture is freed with its last holder */
function freeSkin(gl: WebGL2RenderingContext, o: SkinGpu): void { if (o.url !== undefined) { o.n = (o.n ?? 1) - 1; if (o.n > 0) return; SKIN_URLS.get(gl)?.delete(o.url); } o.gone = true; gl.deleteTexture(o.tex); }
/** told when a car's picture has loaded (a page that draws only on demand redraws then; the game draws every frame) */
export const skinReady: { fn?: () => void } = {};
/** the faces of the lamps (review 117): the glass over a head lamp (glass in a part called a lens or lamp) or a lamp's
 *  lens; each lamp found as such faces that touch; for each corner the lamp's own flat coordinates (u, v across its face,
 *  -1..1 to its rim), which lamp (1 head, 2 tail: a red lens or a part called tail), its axis and its 'right', so the
 *  shader draws the lamp's insides (bowl, bulb, fluted glass) at their depth whatever the mesh holds behind the glass */
function lampFaces(P: Float32Array, N: Float32Array, K: Float32Array, Q: Float32Array, C: Uint8Array, names?: string[], SK?: Float32Array | null): { uv: Float32Array; ax: Float32Array; rt: Float32Array; lamps: LampAt[] } {
  const n = P.length / 3, uv = new Float32Array(n * 4), ax = new Float32Array(n * 3), rt = new Float32Array(n * 3), lamps: LampAt[] = [];
  /* a part on the car's own picture (a Blender package's lamp: docs/systems/141): its painted lens is never drawn over by rule;
     its painted faces (the white 'painted' material, not its clear cover or its housing) only marked -1 head, -2 tail, so the shader lights them in their picture's colour */
  const painted = (v: number) => !!SK && SK[v * 3 + 2]! > 0.5;
  for (let v = 0; v < n; v++) if (painted(v) && K[v] === PLAIN && C[v * 3]! > 250 && C[v * 3 + 1]! > 250 && C[v * 3 + 2]! > 250) { const nm = names?.[Q[v]!] ?? ''; uv[v * 4 + 2] = /tail/i.test(nm) ? -2 : /head/i.test(nm) ? -1 : 0; }
  const flagOf = (v: number) => { if (painted(v)) return 0; const nm = names?.[Q[v]!] ?? '', k = K[v]!, red = C[v * 3]! > 140 && C[v * 3 + 1]! < 110;
    if (k === GLASS) return /tail/i.test(nm) ? 2 : /^(lens|lamps?|lampCover|headlamps?|headLamp)$/i.test(nm) ? 1 : 0;
    if (k === LENS) return TURN_NAME.test(nm) || isAmber(C[v * 3]!, C[v * 3 + 1]!, C[v * 3 + 2]!) ? 3 : red || /tail|stop/i.test(nm) ? 2 : 1; return 0; };   /* 3: a turn signal (render/car/lamps.ts), blinking on its own */
  const fl = new Uint8Array(n / 3); for (let t = 0; t < n / 3; t++) fl[t] = flagOf(t * 3);
  const up = Array.from({ length: n / 3 }, (_, i) => i), root = (i: number): number => { while (up[i] !== i) i = up[i] = up[up[i]!]!; return i; }, seen = new Map<string, number>();
  for (let v = 0; v < n; v++) { const t = Math.floor(v / 3); if (!fl[t]) continue; const k = `${Math.round(P[v * 3]! * 2)},${Math.round(P[v * 3 + 1]! * 2)},${Math.round(P[v * 3 + 2]! * 2)},${K[v]},${Q[v]}`, o = seen.get(k); if (o === undefined) seen.set(k, t); else up[root(t)] = root(o); }
  const grp = new Map<number, number[]>(); for (let t = 0; t < n / 3; t++) if (fl[t]) { const r = root(t), g = grp.get(r); if (g) g.push(t); else grp.set(r, [t]); }
  for (const ts of grp.values()) { let cx = 0, cy = 0, cz = 0, ax0 = 0, ay0 = 0, az0 = 0; for (const t of ts) for (let k = 0; k < 3; k++) { const v = t * 3 + k; cx += P[v * 3]!; cy += P[v * 3 + 1]!; cz += P[v * 3 + 2]!; ax0 += N[v * 3]!; ay0 += N[v * 3 + 1]!; az0 += N[v * 3 + 2]!; }
    const m = ts.length * 3; cx /= m; cy /= m; cz /= m; const al = Math.hypot(ax0, ay0, az0) || 1, a: [number, number, number] = [ax0 / al, ay0 / al, az0 / al];
    let u: [number, number, number] = Math.abs(a[2]) > 0.9 ? [0, 1, 0] : [0, 0, 1]; { const d = u[0] * a[0] + u[1] * a[1] + u[2] * a[2]; u = [u[0] - a[0] * d, u[1] - a[1] * d, u[2] - a[2] * d]; const l = Math.hypot(...u) || 1; u = [u[0] / l, u[1] / l, u[2] / l]; }
    const r: [number, number, number] = [u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0]];
    let R = 1; for (const t of ts) for (let k = 0; k < 3; k++) { const v = t * 3 + k, dx = P[v * 3]! - cx, dy = P[v * 3 + 1]! - cy, dz = P[v * 3 + 2]! - cz; R = Math.max(R, Math.hypot(dx * r[0] + dy * r[1] + dz * r[2], dx * u[0] + dy * u[1] + dz * u[2])); }
    const f = fl[ts[0]!]!; for (const t of ts) for (let k = 0; k < 3; k++) { const v = t * 3 + k, dx = P[v * 3]! - cx, dy = P[v * 3 + 1]! - cy, dz = P[v * 3 + 2]! - cz;
      uv.set([(dx * r[0] + dy * r[1] + dz * r[2]) / R, (dx * u[0] + dy * u[1] + dz * u[2]) / R, f, R], v * 4); ax.set(a, v * 3); rt.set(r, v * 3); }
    if (R > 35 && !lamps.some(l => Math.hypot(l.c[0] - cx, l.c[1] - cy, l.c[2] - cz) < Math.max(l.R, R))) lamps.push({ c: [cx, cy, cz], ax: a, R, flag: f }); }
  return { uv, ax, rt, lamps }; }
/** the model's own shading normals (Mesh.shade) over the found ones, where it brings them (not zero) */
function shadeOver(S: Float32Array, M: Mesh, tris: number[]): Float32Array { const A = M.shade; if (!A || A.length !== M.n * 9) return S;
  tris.forEach((t, j) => { for (let k = 0; k < 3; k++) { const q = t * 9 + k * 3; if (A[q] || A[q + 1] || A[q + 2]) S.set(A.subarray(q, q + 3), (j * 3 + k) * 3); } }); return S; }
/** each corner's normal averaged over the faces that meet there, of the same part and kind, bent less than 40 degrees
 *  from its own face (review 116): a rounded wing or windscreen shades and mirrors smoothly, a crease stays sharp. Chrome
 *  (docs/systems/127 §2) rounds every corner up to a right angle and past it: a box bar's faces bend into each other, so
 *  across a thin bar the mirrored world runs sky, glare, black, ground as on a round one */
function smoothNormals(P: Float32Array, N: Float32Array, K: Float32Array, Q: Float32Array): Float32Array {
  const n = P.length / 3, S = new Float32Array(n * 3), at = new Map<string, number[]>(), key = (v: number) => `${Math.round(P[v * 3]! * 2)},${Math.round(P[v * 3 + 1]! * 2)},${Math.round(P[v * 3 + 2]! * 2)},${K[v]},${Q[v]}`;
  for (let v = 0; v < n; v++) { const k = key(v); const l = at.get(k); if (l) l.push(v); else at.set(k, [v]); }
  for (const l of at.values()) for (const v of l) { let x = 0, y = 0, z = 0; for (const u of l) { const d = N[v * 3]! * N[u * 3]! + N[v * 3 + 1]! * N[u * 3 + 1]! + N[v * 3 + 2]! * N[u * 3 + 2]!; if (d > (K[v] === CHROME_K ? -0.3 : 0.766)) { x += N[u * 3]!; y += N[u * 3 + 1]!; z += N[u * 3 + 2]!; } }
    const h = Math.hypot(x, y, z); if (!(h > 1e-6)) { S[v * 3 + 2] = 1; continue; } S[v * 3] = x / h; S[v * 3 + 1] = y / h; S[v * 3 + 2] = z / h; }   /* never a zero normal (review 146) */
  // a lamp's lens (often a flat disc in the mesh) domed: each lens, found as the lens faces that touch, its normal leaning
  // out from its middle, so the glass and the bowl behind it shade from centre to rim
  const lens = (v: number) => K[v] === LENS, up = Array.from({ length: n / 3 }, (_, i) => i), root = (i: number): number => { while (up[i] !== i) i = up[i] = up[up[i]!]!; return i; };
  for (const l of at.values()) if (lens(l[0]!)) for (const v of l) up[root(Math.floor(v / 3))] = root(Math.floor(l[0]! / 3));
  const grp = new Map<number, number[]>(); for (let t = 0; t < n / 3; t++) if (lens(t * 3)) { const r = root(t), g = grp.get(r); if (g) g.push(t); else grp.set(r, [t]); }
  for (const ts of grp.values()) { let cx = 0, cy = 0, cz = 0; for (const t of ts) for (let k = 0; k < 3; k++) { cx += P[(t * 3 + k) * 3]!; cy += P[(t * 3 + k) * 3 + 1]!; cz += P[(t * 3 + k) * 3 + 2]!; } const m = ts.length * 3; cx /= m; cy /= m; cz /= m;
    let R = 1; for (const t of ts) for (let k = 0; k < 3; k++) { const v = t * 3 + k; R = Math.max(R, Math.hypot(P[v * 3]! - cx, P[v * 3 + 1]! - cy, P[v * 3 + 2]! - cz)); }
    for (const t of ts) for (let k = 0; k < 3; k++) { const v = t * 3 + k, nx = N[v * 3]!, ny = N[v * 3 + 1]!, nz = N[v * 3 + 2]!; let dx = (P[v * 3]! - cx) / R, dy = (P[v * 3 + 1]! - cy) / R, dz = (P[v * 3 + 2]! - cz) / R; const d = dx * nx + dy * ny + dz * nz; dx -= d * nx; dy -= d * ny; dz -= d * nz;
      const x = nx + dx * 0.6, y = ny + dy * 0.6, z = nz + dz * 0.6, h = Math.hypot(x, y, z) || 1; S[v * 3] = x / h; S[v * 3 + 1] = y / h; S[v * 3 + 2] = z / h; } }
  return S; }

/** a wheel's triangles about its hub, the tyre's cut finer (each into 16, the new corners on the arcs round the axle,
 *  not on the chords), so the ring's give bends the tread smoothly (review 101) */
function splitTyres(M: Mesh, tris: number[], hub: [number, number, number]): Mesh {
  const P: number[] = [], C: number[] = [], G: number[] = [], T: number[] = [], K: number[] = [], X: number[] = [];
  const polar = (v: number[]) => ({ r: Math.hypot(v[0]!, v[2]!), a: Math.atan2(v[2]!, v[0]!), y: v[1]! });
  const mid = (a: number[], b: number[]) => { const A = polar(a), B = polar(b); let d = B.a - A.a; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; const r = (A.r + B.r) / 2, an = A.a + d / 2; return [Math.cos(an) * r, (A.y + B.y) / 2, Math.sin(an) * r]; };
  const emit = (t: number, a: number[], b: number[], c: number[], depth: number): void => { if (depth === 0) { P.push(...a, ...b, ...c); C.push(M.col[t * 3]!, M.col[t * 3 + 1]!, M.col[t * 3 + 2]!); G.push(M.gloss[t]!); T.push(M.part[t]!); K.push(M.kind[t]!); X.push(M.tex[t]!); return; }
    const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a); emit(t, a, ab, ca, depth - 1); emit(t, ab, b, bc, depth - 1); emit(t, ca, bc, c, depth - 1); emit(t, ab, bc, ca, depth - 1); };
  for (const t of tris) { const v = [0, 1, 2].map(k => [M.pos[t * 9 + k * 3]! - hub[0], M.pos[t * 9 + k * 3 + 1]! - hub[1], M.pos[t * 9 + k * 3 + 2]! - hub[2]]); emit(t, v[0]!, v[1]!, v[2]!, M.kind[t] === TYRE ? 2 : 0); }
  return { n: G.length, pos: new Float32Array(P), col: new Uint8Array(C), gloss: new Float32Array(G), part: new Int16Array(T), kind: new Uint8Array(K), tex: new Uint8Array(X), length: M.length };
}
/** a mesh on the GPU: the body, each road wheel apart (to steer and turn it about its hub), the glass apart (drawn last),
 *  and its decals as pictures */
export interface GpuMesh { /** the cabin painted on the shell's inner side (Mesh.cabPaint) */ cabPaint?: CabPaint; /** a car the look trial is made for (Mesh.trial) */ trial?: boolean; /** the hull set back from the eye (Mesh.flushHull) */ flushHull?: boolean; /** the car's own picture (Mesh.skin) and the close-up model (Mesh.close), docs/systems/132 §3 */ skinTex?: { tex: WebGLTexture; ready: boolean }; close?: GpuMesh; len: number; body: Part; glass: Part; /** the opening panels (docs/systems/127 §6): their triangles on their hinges' bones, the glass apart, and the rig */ panels?: { part: Part; glass: Part | null; rig: HingeRig }; wheels: { part: Part; glass: Part | null; hub: [number, number, number]; front: boolean; /** the tyre's outer and inner radius (mm) */ R: number; rim: number }[]; decals: Decal[]; decalTex: WebGLTexture | null; /** the suspension's moving parts apart, each corner with its bone, and the rig that poses them (render/car/suspension) */ susp?: { part: Part; rig: SuspRig }; /** an engine's moving insides (the workshop's cutaway), each part on its bone */ inner?: { part: Part; rig: EngineRig }; /** a cabin's needles and steering wheel (render/car/interior), each on its bone, and the rig that poses them from the drive's state */ dials?: { part: Part; rig: DialRig }; radius: number; height: number; width: number; /** its lamps (review 117) */ lamps: LampAt[]; /** the drift-game style's drawn lines, made when first drawn (styleLines) */ lines?: { body: LinePart | null; susp: LinePart | null; cabin?: LinePart | null; panel?: LinePart | null } }
const CHROME_K = KINDS.indexOf('chrome'), GLASS = KINDS.indexOf('glass'), SHINE = KINDS.indexOf('shine'), TYRE = KINDS.indexOf('tyre'), LENS = KINDS.indexOf('lens'), PLAIN = KINDS.indexOf('plain');
export function gpuMesh(gl: WebGL2RenderingContext, M: Mesh, wheels = true): GpuMesh {
  const W = wheels ? wheelsOf(M) : [], inWheel = new Int32Array(M.n).fill(-1); W.forEach((w, k) => { for (const t of w.tris) inWheel[t] = k; });
  const isGlass = (t: number) => M.kind[t] === GLASS || M.kind[t] === SHINE, body: number[] = [], glass: number[] = [];
  // a triangle with no area has no normal: on some GPUs (phones) normalising it gives NaN, drawn as white specks that the
  // bloom spreads (review 146). Such slivers (the centres of turned parts, caps, lens fans) are dropped here for every car.
  const P0 = M.pos, flat = (t: number) => { const i = t * 9, ux = P0[i + 3]! - P0[i]!, uy = P0[i + 4]! - P0[i + 1]!, uz = P0[i + 5]! - P0[i + 2]!, vx = P0[i + 6]! - P0[i]!, vy = P0[i + 7]! - P0[i + 1]!, vz = P0[i + 8]! - P0[i + 2]!;
    return Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) < 0.5; };
  const PB = M.hinges?.length ? panelBones(M, M.hinges) : undefined, pan: number[] = [], panB: number[] = [], panG: number[] = [], panGB: number[] = [];
  const rig = wheels ? M.susp : undefined, susp: number[] = [], bone: number[] = [], EB = M.inner ? M.bone : undefined, inner: number[] = [], innerB: number[] = [], DB = M.dials ? M.dial : undefined, dial: number[] = [], dialB: number[] = [];
  const BM = rig ? brakeMarks(M, W.map(w => [w.hx, w.hy, w.hz] as [number, number, number])) : null;   /* the brakes' glow marks, in the bone's fraction (render/live/brakeglow.ts) */
  for (let t = 0; t < M.n; t++) if (inWheel[t]! < 0 && !flat(t)) { if (EB && EB[t]! > 0) { inner.push(t); innerB.push(EB[t]!); continue; } if (DB && DB[t]! > 0) { dial.push(t); dialB.push(DB[t]!); continue; } if (PB && PB[t]! > 0) { if (isGlass(t)) { panG.push(t); panGB.push(PB[t]!); } else { pan.push(t); panB.push(PB[t]!); } continue; } const i = t * 9, b = rig ? boneAt(rig, M.names?.[M.part[t]!] ?? '', (P0[i]! + P0[i + 3]! + P0[i + 6]!) / 3, (P0[i + 1]! + P0[i + 4]! + P0[i + 7]!) / 3) : -1;
    if (b > 0) { susp.push(t); bone.push(b + (BM?.get(t) ?? 0)); } else (isGlass(t) ? glass : body).push(t); }
  let R = 0, Z = 0, Y = 0; for (let i = 0; i < M.pos.length; i += 3) { R = Math.max(R, Math.hypot(M.pos[i]! - M.length / 2, M.pos[i + 1]!)); Z = Math.max(Z, M.pos[i + 2]!); Y = Math.max(Y, Math.abs(M.pos[i + 1]!)); }
  const decals = (M.decals ?? []).slice(0, 4); let decalTex: WebGLTexture | null = null;
  if (decals.length) { const S = 128; decalTex = gl.createTexture()!; gl.bindTexture(gl.TEXTURE_2D, decalTex); const all = new Uint8Array(S * 4 * S * 4);
    decals.forEach((d, k) => { const pic = decalPicture(d, S); for (let j = 0; j < S; j++) all.set(pic.subarray(j * S * 4, (j + 1) * S * 4), (j * S * 4 + k * S) * 4); });
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, S * 4, S, 0, gl.RGBA, gl.UNSIGNED_BYTE, all); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  const bodyP = upload(gl, M, body), glassP = upload(gl, M, glass), lamps = [...(glassP.lamps ?? [])]; for (const l of bodyP.lamps ?? []) if (!lamps.some(k => Math.hypot(k.c[0] - l.c[0], k.c[1] - l.c[1], k.c[2] - l.c[2]) < Math.max(k.R, l.R))) lamps.push(l);
  return { ...(M.cabPaint ? { cabPaint: M.cabPaint } : {}), ...(M.flushHull ? { flushHull: true } : {}), ...(M.trial ? { trial: true } : {}), len: M.length, body: bodyP, glass: glassP, lamps, ...(rig && susp.length ? { susp: { part: upload(gl, M, susp, undefined, bone), rig } } : {}), ...(M.inner && inner.length ? { inner: { part: upload(gl, M, inner, undefined, innerB), rig: M.inner } } : {}), ...(M.dials && dial.length ? { dials: { part: upload(gl, M, dial, undefined, dialB), rig: M.dials } } : {}), ...(PB && pan.length + panG.length ? { panels: { part: upload(gl, M, pan, undefined, panB), glass: panG.length ? upload(gl, M, panG, undefined, panGB) : null, rig: hingeRig(M.hinges!) } } : {}), ...(M.skin ? { skinTex: skinTexture(gl, M.skin) } : {}), ...(M.close ? { close: gpuMesh(gl, M.close, wheels) } : {}), decals, decalTex, radius: R / 1000, height: Z / 1000, width: 2 * Y / 1000,
    wheels: W.map(w => { const hub: [number, number, number] = [w.hx, w.hy, w.hz], ts = w.tris.filter(t => !isGlass(t) && !flat(t)), gs = w.tris.filter(t => isGlass(t) && !flat(t));
      let R = 0, rim = Infinity; for (const t of w.tris) { if (M.kind[t] !== TYRE) continue; for (let k = 0; k < 3; k++) { const q = t * 9 + k * 3, r = Math.hypot(M.pos[q]! - w.hx, M.pos[q + 2]! - w.hz); R = Math.max(R, r); rim = Math.min(rim, r); } }
      const S = ts.some(t => M.kind[t] === TYRE) ? splitTyres(M, ts, hub) : null; return { part: S ? upload(gl, S, Array.from({ length: S.n }, (_, k) => k)) : upload(gl, M, ts, hub),   /* a wheel with no tyre-kind faces (a Blender package's: its own normals and picture) goes up as it is */ glass: gs.length ? upload(gl, M, gs, hub) : null, hub, front: w.front, R: R || w.r, rim: Number.isFinite(rim) ? rim : w.r * 0.7 }; }) }; }

/** a mesh's GPU side freed (review 121: a car's deformed mesh replaces the last) */
export function freeGpu(gl: WebGL2RenderingContext, g: GpuMesh): void { const parts: Part[] = [g.body, g.glass, ...(g.panels ? [g.panels.part, ...(g.panels.glass ? [g.panels.glass] : [])] : []), ...(g.susp ? [g.susp.part] : []), ...(g.inner ? [g.inner.part] : []), ...(g.dials ? [g.dials.part] : []), ...g.wheels.flatMap(w => w.glass ? [w.part, w.glass] : [w.part])];
  for (const p of parts) { gl.deleteVertexArray(p.vao); for (const b of p.bufs ?? []) gl.deleteBuffer(b); } if (g.decalTex) gl.deleteTexture(g.decalTex); if (g.skinTex) freeSkin(gl, g.skinTex); if (g.close) freeGpu(gl, g.close);
  for (const l of [g.lines?.body, g.lines?.susp, g.lines?.cabin, g.lines?.panel]) if (l) { gl.deleteVertexArray(l.vao); for (const b of l.bufs) gl.deleteBuffer(b); } }

// ---- the drift-game style's layers (docs/systems/109 §5), made the first time a piece is drawn in that look, so the
//      other looks cost nothing: the hull's normals and widths, the surface's normals, the atlas's coordinates ----
const PAINT_K = KINDS.indexOf('paint'), PLAIN_K = KINDS.indexOf('plain');
/** the cabin's share of the outline (style.ts outlineShare's insides): the look trial's cabin parts take it by their package flag */
const CABIN_SHARE = 0.5;
/** a piece's style layers added to its vertex array (once) */
export function styleUp(gl: WebGL2RenderingContext, p: Part): void { if (p.styled || !p.src) return; p.styled = true; const { M, tris } = p.src, nt = tris.length; if (!nt) return;
  const P = new Float32Array(nt * 9), K = new Uint8Array(nt), grp = new Int32Array(nt); tris.forEach((t, j) => { P.set(M.pos.subarray(t * 9, t * 9 + 9), j * 9); K[j] = M.kind[t]!; grp[j] = K[j] === PLAIN_K ? PAINT_K : K[j]!; });   /* paint and the plain trim beside it shade as one surface where they meet flush; any fold still splits them */
  const S = shadeOver(surfaceNormals(P, nt, grp, { creases: M.creases }), M, tris), Hn = hullNormals(P, nt), H = new Float32Array(nt * 12);
  tris.forEach((t, j) => { const nm = M.names?.[M.part[t]!] ?? '', w = nm === 'seam' ? -1 : M.trial && M.cabinNames?.includes(nm) ? CABIN_SHARE : outlineShare(nm, M.kind[t]!); for (let k = 0; k < 3; k++) H.set([Hn[j * 9 + k * 3]!, Hn[j * 9 + k * 3 + 1]!, Hn[j * 9 + k * 3 + 2]!, w], (j * 3 + k) * 4); });
  const auto = autoAtlasUV(P, K, nt); let A: Float32Array | null = auto;   /* a mesh's own coordinates where it has them (a cell given), the grilles' found ones elsewhere */
  if (M.uv && M.uv.length === M.n * 9) { A = new Float32Array(nt * 9); tris.forEach((t, j) => A!.set(M.uv![t * 9 + 2]! > 0 || !auto ? M.uv!.subarray(t * 9, t * 9 + 9) : auto.subarray(j * 9, j * 9 + 9), j * 9)); }
  gl.bindVertexArray(p.vao); const bufs = p.bufs ?? (p.bufs = []);
  const buf = (loc: number, data: Float32Array, size: number) => { const b = gl.createBuffer()!; bufs.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); };
  buf(ATTR.hull, H, 4); buf(ATTR.surf, S, 3); if (A) buf(ATTR.atl, A, 3); gl.bindVertexArray(null); }
/** the drawn lines on the GPU: each segment a quad of six corners (its end, the other end, the side, the width's share, the bone) */
export interface LinePart { vao: WebGLVertexArrayObject; n: number; bufs: WebGLBuffer[] }
/** the ribbons' corners for polylines (mm, the mesh's axes): each segment two triangles, each corner its own end, the
 *  segment's other end and which side of the line it stands (the shader turns that into pixels on the screen) */
export type LineIn = { pts: V[]; closed?: boolean; w?: number; bone?: number; /** the surface's normal at each point and whether the line is a groove (docs/systems/132 §2) */ nrm?: V[]; groove?: boolean };
export function lineQuads(lines: LineIn[]): { P: Float32Array; Q: Float32Array; S: Float32Array; B: Float32Array; N: Float32Array; n: number } {
  const P: number[] = [], Q: number[] = [], S: number[] = [], B: number[] = [], N: number[] = [];
  for (const l of lines) { const shut = l.closed && l.pts.length > 2 && Math.hypot(l.pts[0]![0] - l.pts[l.pts.length - 1]![0], l.pts[0]![1] - l.pts[l.pts.length - 1]![1], l.pts[0]![2] - l.pts[l.pts.length - 1]![2]) > 0.5, pts = shut ? [...l.pts, l.pts[0]!] : l.pts, nr = l.nrm ? (shut ? [...l.nrm, l.nrm[0]!] : l.nrm) : null, g = l.groove ? 1 : 0;
    for (let i = 0; i + 1 < pts.length; i++) { const a = pts[i]!, b = pts[i + 1]!, na = nr?.[i] ?? [0, 0, 1], nb = nr?.[i + 1] ?? [0, 0, 1]; if (Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) < 0.01) continue;
      for (const [p, q, s, nn] of [[a, b, 1, na], [a, b, -1, na], [b, a, 1, nb], [a, b, 1, na], [b, a, 1, nb], [b, a, -1, nb]] as [V, V, number, V][]) { P.push(...p); Q.push(...q); S.push(s, l.w ?? 1); B.push(l.bone ?? 0); N.push(nn[0], nn[1], nn[2], g); } } }
  return { P: new Float32Array(P), Q: new Float32Array(Q), S: new Float32Array(S), B: new Float32Array(B), N: new Float32Array(N), n: S.length / 2 }; }
function linePart(gl: WebGL2RenderingContext, lines: LineIn[]): LinePart | null { const L = lineQuads(lines); if (!L.n) return null;
  const vao = gl.createVertexArray()!, bufs: WebGLBuffer[] = []; gl.bindVertexArray(vao);
  ([[0, L.P, 3], [1, L.Q, 3], [2, L.S, 2], [3, L.B, 1], [4, L.N, 4]] as const).forEach(([loc, d, size]) => { const b = gl.createBuffer()!; bufs.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); });
  gl.bindVertexArray(null); return { vao, n: L.n, bufs }; }
/** the lines found at a mesh's hard edges (a mesh with none of its own: a Blender package, a kit car): only the clear
 *  folds (60 degrees, 12 cm at least) and the edges where paint meets trim, glass or a lamp; the folds drawn thinner,
 *  so a package's every hard edge does not become a thick ink line (the silhouette is the hull's) */
function foundLines(M: Parameters<typeof hardEdgeLines>[0], tris?: number[]): ReturnType<typeof hardEdgeLines> {
  /* a character's facets are not lines (docs/systems/149 §4-3): its triangles are left out */
  const own = (tris ?? Array.from({ length: M.n }, (_, t) => t)).filter(t => !CHAR_KINDS.has(M.kind[t]!));
  return hardEdgeLines(M, { tris: own, crease: 60, minLen: 60 }).map(l => l.kind === 'crease' ? { ...l, w: (l.w ?? 1) * 0.7 } : l); }
/* the look trial (docs/systems/147 선 규칙): of the lines found at hard edges only those between two named panels; a fold
   or a paint-to-trim edge found on faceted geometry wobbled and doubled the hull's ink and the dark trim's own edge. The
   seams of the lids, doors and bumpers one drawn line each round the panel's skin (a constant pixel; the trial's
   picture carries no seam lines, so a boundary is never drawn twice) */
const TRIAL_SEAMS = ['bonnet', 'boot', 'door_L', 'door_R', 'bumperF', 'bumperR'] as const;
/* the lids whose edge runs up to a screen's frame band: no seam drawn along the band (the bonnet's rear edge on the cowl) */
const TRIAL_AT_FRAME = ['bonnet'] as const;
/** the triangles lines are found on: on the look trial's car none of the cabin's (seen through the glass, the dash's and
 *  trim's panel edges drew stray lines across the windscreen; docs/systems/147 선 규칙) */
function trialTris(M: Parameters<typeof hardEdgeLines>[0], tris?: number[]): number[] | undefined {
  if (!M.trial || !M.cabinNames?.length) return tris; const cab = new Set(M.cabinNames);
  return (tris ?? Array.from({ length: M.n }, (_, t) => t)).filter(t => !cab.has(M.names?.[M.part[t]!] ?? '')); }
/** a mesh's drawn lines on the GPU (made once): its own (Mesh.lines) or, without them, those found at its body's hard
 *  edges; a line on a suspension part on that part's bone (the wheels carry none) */
export function styleLines(gl: WebGL2RenderingContext, g: GpuMesh): { body: LinePart | null; susp: LinePart | null; cabin?: LinePart | null; panel?: LinePart | null } {
  if (g.lines) return g.lines; const M = g.body.src?.M; if (!M) return g.lines = { body: null, susp: null };
  const own = [...(M.lines?.length ? M.lines : foundLines(M, trialTris(M, g.body.src!.tris)).filter(l => !M.trial || l.kind === 'panel')), ...(M.trial ? seamLines(M, TRIAL_SEAMS, 60, { atFrame: TRIAL_AT_FRAME }) : []), ...(M.partLines ?? [])], rig = g.susp?.rig, body: LineIn[] = [], susp: LineIn[] = [], cabin: LineIn[] = [], panel: LineIn[] = [];
  /* each line's surface normal (for the groove's sides) and the opening panel it rides (docs/systems/132 §2) */
  const PB = g.panels && M.hinges?.length ? panelBones(M, M.hinges) : undefined, F = lineFrames(M, own, PB ? { panelBone: PB } : {});
  own.forEach((l, k) => { const f = F[k]!, L: LineIn = { ...l, nrm: f.nrm, groove: f.groove && !M.trial };   /* the trial's seams one plain 1 px line, no groove shading */
    if (l.bone && g.dials) { cabin.push({ ...L, bone: l.bone }); return; }   /* a line on a cabin's bone (the driver's helmet: docs/systems/118) */
    if (f.bone > 0) { panel.push({ ...L, bone: f.bone }); return; }   /* a door's, bonnet's or boot's outline turns with it */
    const m = l.pts[Math.floor(l.pts.length / 2)]!, b = rig && l.part ? boneAt(rig, l.part, m[0], m[1]) : -1; if (b > 0) susp.push({ ...L, bone: b }); else body.push(L); });
  return g.lines = { body: linePart(gl, body), susp: linePart(gl, susp), cabin: linePart(gl, cabin), panel: linePart(gl, panel) }; }
