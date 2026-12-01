// The game's feature switches: a part of the game held back for now, its code kept. Turning a switch on brings every
// entry point back (the garage's button, the title's line, the builder's own "new design").
export const FEATURES = {
  /** a new car designed from nothing (the class, then the body lump): off since the direction decision of 2026-11-29
   *  (road cars are bought and tuned, docs/systems/135-137); saved designs still open, drive and race */
  newBuilder: false,
  /** the number plates on every car (the race, the viewer, the garage, the title, the field): off since 2026-11-30. The
   *  switch is read where a design's mesh is built (render/car/bodies.ts; the old kit bodies, not in the
   *  game, keep theirs); a design's own plateF/plateR and plate text are kept, and the body's plate recess stays (it is the body's shape). Off, the
   *  builder's plate controls are hidden (ui/builder3d.ts) */
  plates: false,
  /** the old cars drawn by the game's own code (the 959, the stock N33 on its code body, the large saloon, a saved
   *  design on those bodies): off since 2026-11-30, the Blender package cars (core/bodies.ts PKG_STOCK_IDS) are the
   *  game's cars. Off, they are left out of the car pick, the garage, the showcase, the title and the race's field (its
   *  opponents are package cars, race/onemake.ts pkgField). The developers' mode brings them back (ui/shell/dev.ts legacyOn) */
  legacyCars: false,
  /** the old making tools the garage opened (its engine tile: the engine workshop; its wrench: the parts builder with its
   *  paint step, the one place a car's colour is changed): off since 2026-12-01, the garage picks a car and goes driving.
   *  Off, the garage shows only the showcase beside the drive, the title's "continue" never reopens the builder and the
   *  drive's way back to the builder is gone; the screens stay registered (ui/shell/main.ts). The developers' mode
   *  brings them back (ui/shell/dev.ts workshopOn) */
  workshop: false,
};
/** what shows where the new-car button was while it is off */
export const NEW_BUILDER_OFF = '새 차 제작은 준비 중입니다';
