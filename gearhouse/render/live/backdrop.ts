// The far backdrop for the live renderer (docs/systems/142 section 8; data: race/backdrop.ts): three flat painted
// layers round the track, as FR Legends rings its courses, so the horizon is never bare. Each is one triangle strip
// (a band of quads standing on the ground), one draw: the near tree line and the mid hills on rings round the track's
// hull (true distance, so they slide by with parallax), the far mountains on a circle round the eye (as far as the sky).
// The silhouette is painted in the fragment shader along the ring's length (seeded, wrapping at the ring's whole
// length, so no seam): treetops round or pointed in two rows, rolling hills with a forest fringe, faceted peaks. Flat
// tones in the drift look's manner (the sun's side lighter, a darker foot), no outline; the post pass hazes them by the
// strength written in the id layer's third channel (their own, gentler than the ground's), and the day dims them.
// A ring further than its cap from the eye is drawn pulled in along the eye's ray (the same picture, a nearer depth),
// inside the far plane. No texture, no shadow.
import { program } from './gpu';
import type { BackdropDef, Ring } from '../../race/backdrop';

const VS = `#version 300 es
layout(location=0) in vec4 aA; layout(location=1) in vec2 aT;
uniform mat4 uVP, uPrevVP; uniform vec3 uEyeP; uniform int uMode; uniform float uR, uCap;
out vec3 vW; out float vU, vDist; out vec2 vT; out vec4 vCur, vPrev;
void main() { vec3 p = uMode == 1 ? vec3(uEyeP.xy + aA.xy * uR, aA.w) : vec3(aA.xy, aA.w); vec3 d = p - uEyeP; float l = length(d);
  vW = p; vU = aA.z; vDist = length(d.xy); vT = aT;
  vec3 q = uEyeP + d * min(1., uCap / max(l, 1.));   /* pulled in along the eye's ray: the same place on the screen */
  gl_Position = uVP * vec4(q, 1.); vCur = gl_Position; vPrev = uPrevVP * vec4(q, 1.); }`;
const FS = `#version 300 es
precision highp float;
in vec3 vW; in float vU, vDist; in vec2 vT; in vec4 vCur, vPrev;
uniform int uKind, uHDRo, uLook; uniform float uPer, uSeed, uH, uDay; uniform vec3 uSun, uEyeP; uniform vec2 uSize, uHaze; uniform vec3 uC[4]; uniform int uSnow;
layout(location=0) out vec4 oCol; layout(location=1) out vec4 oId; layout(location=2) out vec4 oN; layout(location=3) out vec4 oV;
float h1(float i, float s) { return fract(sin(i * 127.1 + s * 311.7) * 43758.5453); }
/** a value along the ring in cells of about sp m, wrapping at the ring's length (smooth or straight between cells) */
float wnoise(float u, float sp, float s, bool smth) { float n = max(1., floor(uPer / sp + 0.5)), x = u / uPer * n, i = floor(x), f = fract(x);
  float a = h1(mod(i, n), s), b = h1(mod(i + 1., n), s); if (smth) f = f * f * (3. - 2. * f); return mix(a, b, f); }
/** a row of treetops: their tops' height at u (each crown round, or a pine's point), the crown's index, how far across it (-1..1) */
float crowns(float u, float sp, float H, float s, out float ci, out float cx) { float n = max(1., floor(uPer / sp + 0.5)), w = uPer / n, x = u / w, i0 = floor(x), top = -1e5; ci = 0.; cx = 0.;
  for (int k = -1; k <= 1; k++) { float i = mod(i0 + float(k), n), c = (i0 + float(k) + 0.25 + 0.5 * h1(i, s)) * w, r = w * (0.62 + 0.4 * h1(i, s + 1.)), d = u - c, hh = H * (0.6 + 0.4 * h1(i, s + 2.)), t;
    if (abs(d) > r) continue; if (h1(i, s + 3.) < 0.3) t = hh - abs(d) * 2.1; else t = hh - r * 0.6 + sqrt(r * r - d * d) * 0.6;
    if (t > top) { top = t; ci = i; cx = d / r; } }
  return top; }
/** the hills' line: swells of a few hundred metres with smaller ones on them */
float hill(float u) { return uH * (0.22 + 0.78 * (wnoise(u, 300., uSeed, true) * 0.62 + wnoise(u, 110., uSeed + 3., true) * 0.38)); }
void main() { float u = vU, z = vW.z, side = dot(normalize(uSun.xy + 1e-4), vT); vec3 col; float ci, cx;
  if (uKind == 0) {   /* the tree line: a front row on a gently rolling foot, a taller back row behind it, paler */
    float fc, fx, base = uH * 0.25 * wnoise(u, 90., uSeed, true), f = base + crowns(u, 9., uH, uSeed, fc, fx), b = base + uH * 0.35 + crowns(u + 4.5, 12., uH, uSeed + 7., ci, cx);
    if (z > f) { if (z > b) discard; col = uC[3]; }
    else { bool lit = fx * side < -0.15; col = z > f - uH * 0.3 ? (lit ? uC[0] : uC[1]) : uC[1] * mix(0.72, 1., smoothstep(0., uH * 0.6, z)); if (z < uH * 0.18) col = uC[2]; } }
  else if (uKind == 1) {   /* the hills: long smooth swells, a forest fringe on top, a paler ridge behind */
    float hl = hill(u), slope = (hill(u + 6.) - hill(u - 6.)) / 12.;
    float fr = crowns(u, 22., 12., uSeed + 5., ci, cx), top = hl + max(0., fr), back = uH * (0.45 + 0.4 * wnoise(u + 300., 380., uSeed + 9., true) + 0.35 * wnoise(u, 130., uSeed + 11., false)) * 1.15;   /* a straighter, peakier ridge behind */
    if (z > top) { if (z > back) discard; col = uC[3]; }
    else { bool lit = slope * side < 0.; col = lit ? uC[0] : uC[1]; if (z > hl - 2. && z <= top) col = lit ? mix(uC[0], uC[1], 0.5) : uC[2]; col *= mix(0.86, 1., smoothstep(0., uH * 0.5, z)); } }
  else {   /* the far range: faceted peaks (straight between cells), a lower range before it, snow on the highest */
    float pk = uH * (0.25 + 0.75 * wnoise(u, 420., uSeed, false)) * (0.45 + 0.55 * wnoise(u, 2600., uSeed + 2., true)), d1 = wnoise(u + 1., 420., uSeed, false) - wnoise(u - 1., 420., uSeed, false);
    float lo = uH * 0.12 + uH * 0.16 * wnoise(u, 180., uSeed + 4., false);
    if (z > max(pk, lo)) discard;
    if (z > lo) { bool lit = d1 * side < 0.; col = lit ? uC[0] : uC[1]; if (uSnow == 1 && z > uH * 0.62 && z > pk - uH * 0.12) col = lit ? uC[3] : mix(uC[3], uC[1], 0.45); }
    else col = uC[2]; }
  float k = 0.16 + 0.84 * uDay; col *= k * mix(vec3(0.72, 0.8, 1.), vec3(1.), uDay);   /* dusk and night: darker, bluer */
  oCol = vec4(uHDRo == 1 && uLook != 3 ? pow(col, vec3(2.2)) / 0.6 : col, 1.);
  float hz = uHaze.x + (uHaze.y - uHaze.x) * smoothstep(150., 3500., vDist);   /* the air between, gentler than the ground's (post pass) */
  oId = vec4(0., 0., max(1. / 255., hz), 0.); vec2 to = normalize(uEyeP.xy - vW.xy + 1e-4); oN = vec4(vec3(to, 0.) * 0.5 + 0.5, 0.);
  vec2 dv = (vCur.xy / vCur.w - vPrev.xy / vPrev.w) * 0.5 * uSize; oV = vec4(clamp(dv / 128. + 0.5, 0., 1.), 0., 1.); }`;

/** the far mountains' circle round the eye (m) and each layer's pull-in cap (m): inside the far plane (3000), beyond the woods' cards (2600) */
export const MOUNT_R = 2880, CAPS = [2650, 2760, 2900];
const PROGS = new WeakMap<WebGL2RenderingContext, WebGLProgram>();
interface Strip { vao: WebGLVertexArrayObject; bufs: WebGLBuffer[]; n: number; per: number }
export class Backdrop {
  private P: WebGLProgram; private strips: Strip[] = []; private u = new Map<string, WebGLUniformLocation | null>();
  /** triangles and draws per frame */
  readonly stats: { tris: number; draws: number };
  constructor(private gl: WebGL2RenderingContext, private def: BackdropDef) {
    let P = PROGS.get(gl); if (!P) { P = program(gl, VS, FS); PROGS.set(gl, P); } this.P = P;
    const L = def.look, circ: Ring = { pts: [], u: [], per: 2 * Math.PI * MOUNT_R }; for (let i = 0; i < 256; i++) { const a = i / 256 * Math.PI * 2; circ.pts.push([Math.cos(a), Math.sin(a)]); circ.u.push(a * MOUNT_R); }
    this.strips = [this.strip(def.ring[0], L.treeH * 1.6, false), this.strip(def.ring[1], L.hillH * 1.3, false), this.strip(circ, L.mountH, true)];
    this.stats = { tris: this.strips.reduce((a, s) => a + s.n - 2, 0), draws: 3 }; }
  /** a ring as a strip of quads from under the ground to `top` m, closed (the first column again at the ring's whole length) */
  private strip(R: Ring, top: number, unit: boolean): Strip { const gl = this.gl, n = R.pts.length, A = new Float32Array((n + 1) * 2 * 4), T = new Float32Array((n + 1) * 2 * 2);
    for (let i = 0; i <= n; i++) { const p = R.pts[i % n]!, q = R.pts[(i + 1) % n]!, o = R.pts[(i + n - 1) % n]!, tx = q[0] - o[0], ty = q[1] - o[1], tl = Math.hypot(tx, ty) || 1, u = i === n ? R.per : R.u[i]!;
      for (let k = 0; k < 2; k++) { A.set([p[0], p[1], u, k ? top : (unit ? -40 : -3)], (i * 2 + k) * 4); T.set([tx / tl, ty / tl], (i * 2 + k) * 2); } }
    const vao = gl.createVertexArray()!, bufs: WebGLBuffer[] = []; gl.bindVertexArray(vao);
    for (const [loc, d, size] of [[0, A, 4], [1, T, 2]] as const) { const b = gl.createBuffer()!; bufs.push(b); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); }
    gl.bindVertexArray(null); return { vao, bufs, n: (n + 1) * 2, per: R.per }; }
  private loc(n: string) { if (!this.u.has(n)) this.u.set(n, this.gl.getUniformLocation(this.P, n)); return this.u.get(n)!; }
  /** into the scene pass (its four layers bound, depth on): the perspective camera only */
  draw(o: { VP: Float32Array; PVP: Float32Array; eye: [number, number, number]; W: number; H: number; day: number; sun: [number, number, number]; hdr: boolean; look: number }): void { const gl = this.gl, L = this.def.look;
    gl.useProgram(this.P); gl.uniformMatrix4fv(this.loc('uVP'), false, o.VP); gl.uniformMatrix4fv(this.loc('uPrevVP'), false, o.PVP); gl.uniform3fv(this.loc('uEyeP'), o.eye); gl.uniform2f(this.loc('uSize'), o.W, o.H);
    gl.uniform1f(this.loc('uDay'), o.day); gl.uniform3fv(this.loc('uSun'), o.sun); gl.uniform1i(this.loc('uHDRo'), o.hdr ? 1 : 0); gl.uniform1i(this.loc('uLook'), o.look); gl.uniform1i(this.loc('uSnow'), L.snow ? 1 : 0); gl.uniform1f(this.loc('uR'), MOUNT_R);
    const layers = [{ c: L.tree, h: L.treeH, hz: [0.03, 0.3] }, { c: L.hill, h: L.hillH, hz: [0.12, 0.34] }, { c: L.mount, h: L.mountH, hz: [0.3, 0.3] }];
    gl.disable(gl.CULL_FACE);
    this.strips.forEach((s, k) => { const l = layers[k]!; gl.uniform1i(this.loc('uKind'), k); gl.uniform1i(this.loc('uMode'), k === 2 ? 1 : 0); gl.uniform1f(this.loc('uCap'), CAPS[k]!); gl.uniform1f(this.loc('uPer'), s.per); gl.uniform1f(this.loc('uSeed'), this.def.seed % 97 + k * 13);
      gl.uniform1f(this.loc('uH'), l.h); gl.uniform2f(this.loc('uHaze'), l.hz[0]!, l.hz[1]!); gl.uniform3fv(this.loc('uC[0]'), l.c.flat()); gl.bindVertexArray(s.vao); gl.drawArrays(gl.TRIANGLE_STRIP, 0, s.n); });
    gl.bindVertexArray(null); }
  free(): void { const gl = this.gl; for (const s of this.strips) { s.bufs.forEach(b => gl.deleteBuffer(b)); gl.deleteVertexArray(s.vao); } this.strips = []; }
}
