// The suspension's part names and the bone each hangs on (kinematics.ts BONES). Nothing is imported here, so the mesh's
// own code (render/car/mesh.ts wheelsOf) can read it: a suspension part is never a wheel's, though the caliper, the
// disc and the hub sit inside one (the renderer moves them by their bones; the disc's bone turns with the wheel).
/** -1: it stands still on the chassis */
export const PART_BONE: Record<string, number> = { wishboneLower: 0, wishboneUpper: 1, upright: 2, hubFlange: 2, caliper: 2, brakeDisc: 3, tieRod: 4, toeLink: 4,
  damper: 5, damperRod: 6, spring: 7, antiRollBar: 8, dropLink: 9, steeringRack: -1 };
/** a Blender package's brake (docs/systems/139 §2-2b: `brake_FL_painted`, the disc and the caliper the wheel library
 *  brings): it steers and travels with the upright and does not turn with the wheel */
const PKG_BRAKE = /^brake_[FR][LR](_|$)/;
/** the bone a part hangs on (PART_BONE's, a package brake's the upright's); undefined: not the suspension's */
export const partBone = (name: string): number | undefined => PART_BONE[name] ?? (PKG_BRAKE.test(name) ? PART_BONE.upright : undefined);
export const isSuspPart = (name: string): boolean => partBone(name) !== undefined;
/** the parts a wheel's face hides: the builder's suspension view takes these off (the tyre and the rim's barrel stay) */
export const WHEEL_FACE = ['wheel', 'hub'];
