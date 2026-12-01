// Sphere-against-frustum tests for the live renderer (docs/systems/151): a thing whose bounding sphere lies wholly
// outside a view (the eye's, or the sun's box for the shadow map) is not drawn into it. The matrix is the renderer's
// column-major view-projection (m[col * 4 + row]); the planes are its rows' sums (Gribb and Hartmann).
export type Planes = Float32Array;   // six planes, a, b, c, d each, normalised

/** the six planes of a view-projection (into `out`, made when missing) */
export function frustumPlanes(M: ArrayLike<number>, out: Planes = new Float32Array(24)): Planes {
  const r = (i: number, c: number) => M[c * 4 + i]!;
  for (let k = 0; k < 6; k++) { const row = k >> 1, s = k & 1 ? -1 : 1;
    let a = r(3, 0) + s * r(row, 0), b = r(3, 1) + s * r(row, 1), c = r(3, 2) + s * r(row, 2), d = r(3, 3) + s * r(row, 3); const l = Math.hypot(a, b, c) || 1;
    a /= l; b /= l; c /= l; d /= l; out[k * 4] = a; out[k * 4 + 1] = b; out[k * 4 + 2] = c; out[k * 4 + 3] = d; }
  return out; }

/** whether a sphere (centre, radius) reaches inside the planes */
export function sphereIn(P: Planes, x: number, y: number, z: number, r: number): boolean {
  for (let k = 0; k < 24; k += 4) if (P[k]! * x + P[k + 1]! * y + P[k + 2]! * z + P[k + 3]! < -r) return false;
  return true; }
