# N06 browser QA

Source-frozen replay loaded at http://127.0.0.1:8954/replay.html.

- Seven cases are available. Weak receiver ends in `failed capture`, zero
  receiver load; it is not presented as a successful retention.
- Nominal final display: 2.000 s, retained, 8.125 m projectile height,
  10.689 m paid length, 8.485 m separation, 2.204 m unresolved excess length.
- Whole-scene and receiver close-up screenshots were inspected. A label overlap
  found in V1 was corrected before this export. The dashed connector explicitly
  states that it is not a resolved cable curve. Bench support is visible.
- Scrubbing, case changes and close-up controls were exercised. General narrow-
  screen, arbitrary-orientation and full explorer qualification remains N17.
- Four automated geometry tests pass (inventory/poses, excess material without
  invented curve, duplicate-clock rejection, unsupported-orientation rejection).

This is separate from the 61-test physical/runtime campaign and numerical seal.
