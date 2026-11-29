// The game's feature switches: a part of the game held back for now, its code kept. Turning a switch on brings every
// entry point back (the garage's button, the title's line, the builder's own "new design").
export const FEATURES = {
  /** a new car designed from nothing (the class, then the body lump): off since the direction decision of 2026-11-29
   *  (road cars are bought and tuned, docs/systems/135-137); saved designs still open, drive and race */
  newBuilder: false,
};
/** what shows where the new-car button was while it is off */
export const NEW_BUILDER_OFF = '새 차 제작은 준비 중입니다';
