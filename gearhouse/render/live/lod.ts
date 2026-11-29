// The two models of a car (decision 2026-11-29, docs/systems/132 §3): a close-up model for the garage, the builder, the
// photo mode and whenever the camera is near; the race model otherwise. The close-up one rides on the race one
// (Mesh.close, GpuMesh.close); a car without one is always drawn as it is.

/** within this many metres of the camera a car is drawn with its close-up model */
export const LOD_NEAR_M = 9;

/** which of a car's models to draw: the close-up one in a close-up context or near the camera, else the race one */
export function pickLod<G extends { close?: G }>(g: G, o: { closeUp?: boolean; dist?: number }): G {
  return g.close && (o.closeUp || (o.dist !== undefined && o.dist < LOD_NEAR_M)) ? g.close : g; }

/** the camera's distance to a point (m): the perspective eye's, or for the flat (orthographic) view the distance at
 *  which a lens of about 28 degrees would show the same scale (mm a pixel, the picture's height in pixels) */
export function viewDist(v: { eye?: readonly number[]; mm: number; H: number }, p: readonly [number, number, number]): number {
  return v.eye ? Math.hypot(p[0] - v.eye[0]!, p[1] - v.eye[1]!, p[2] - v.eye[2]!) : v.mm / 1000 * v.H / 0.5; }
