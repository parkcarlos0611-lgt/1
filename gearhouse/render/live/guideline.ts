// The driving guideline's pass (docs/systems/133 §5, ui/guideline.ts builds the vertices): the band on the road and the
// brake boards, drawn over the composed picture depth-tested against the scene (hidden behind the cars and what stands
// before them; on the road's own height, so it follows the banking and the crests), not writing depth, pulled a little
// toward the eye so the road under it never wins. Its own program, made the first time on each context.
import { program } from './gpu';

const VS = `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec4 aC; uniform mat4 uVP; out vec4 vC;
void main() { vC = aC; gl_Position = uVP * vec4(aP, 1.); }`;
const FS = `#version 300 es
precision highp float;
in vec4 vC; uniform int uHDR; out vec4 o;
void main() { if (vC.a < .003) discard; vec3 c = vC.rgb / vC.a; if (uHDR == 1) c = pow(c, vec3(2.2)); o = vec4(c * vC.a, vC.a); }   /* premultiplied */`;

const PASS = new WeakMap<WebGL2RenderingContext, { p: WebGLProgram; vao: WebGLVertexArrayObject; buf: WebGLBuffer; uVP: WebGLUniformLocation | null; uHDR: WebGLUniformLocation | null }>();
/** the guideline's triangles (ui/guideline.ts GUIDE_FLOATS a vertex) drawn into the bound framebuffer; leaves blending
 *  off, depth writes on and no program bound to the vertex array */
export function drawGuide(gl: WebGL2RenderingContext, VP: Float32Array | number[], hdr: number, g: { v: Float32Array; n: number }): void { if (!g.n) return;
  let P = PASS.get(gl); if (!P) { const p = program(gl, VS, FS), vao = gl.createVertexArray()!, buf = gl.createBuffer()!; gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12); gl.bindVertexArray(null);
    P = { p, vao, buf, uVP: gl.getUniformLocation(p, 'uVP'), uHDR: gl.getUniformLocation(p, 'uHDR') }; PASS.set(gl, P); }
  gl.useProgram(P.p); gl.uniformMatrix4fv(P.uVP, false, VP); gl.uniform1i(P.uHDR, hdr);
  gl.bindVertexArray(P.vao); gl.bindBuffer(gl.ARRAY_BUFFER, P.buf); gl.bufferData(gl.ARRAY_BUFFER, g.v.subarray(0, g.n * 7), gl.DYNAMIC_DRAW);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -8); const cull = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.CULL_FACE);
  gl.drawArrays(gl.TRIANGLES, 0, g.n);
  if (cull) gl.enable(gl.CULL_FACE); gl.disable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(0, 0); gl.bindVertexArray(null); gl.disable(gl.BLEND); gl.depthMask(true); }
