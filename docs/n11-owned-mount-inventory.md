# N11 frame material joined to the owned mass model

`work/n11-owned-mount-package-v2` adds the screened offset-frame member
material to the actual N04 input package. It does not substitute a new frame
mass into any old trajectory. Person geometry and physical strap rest lengths
are preserved exactly during this inventory join.

Each ideal hollow square tube is represented by four nonoverlapping uniform
wall boxes. This uses the existing component contract and reproduces the
hollow-section mass and inertia, rather than using a solid-box inertia with
a hollow-section mass. The 33 members become 132 explicit equipment owners.

The joined member material is 3.70965 kg. Equipment mass rises from 53.45180
to **57.16144 kg**, or **177.16144 kg including the 120 kg person**. The
larger pre-frame mass than the older 53.15 kg candidate comes from widened
existing crossbars. Both dry-carrier and total mass increments match the
member inventory exactly once. The standard runtime derives the new COM,
principal axes and full carrier tensor from those components.

Three focused tests pass: analytical hollow-section inertia, exact-once
ownership/no refitting in the actual package, and invalid section/mismatched
mass rejection. This constructs a new physical input/model, not a dynamic
or fresh-equilibrium qualification.
V2 also verifies every source hash in the saved geometry receipt before
reusing it; V1 is retained as the earlier calculation without that import guard.

## Consequences of the added mass

The necessary gravity/load-line screen, still excluding the separately
identified deployed rope and hook from its approximate payload calculation,
finds about **695.5 N m lateral moment under one upright vertical line**.
Rigidly tilting the whole assembly until its COM lies under that line would
require approximately **51.3 degrees** in this geometry. This is not a
predicted articulated-person pose or a stability result. The nominal upright
single-line candidate remains unbalanced.

Two vertical lines can share the lateral load with approximately 50.29% on
the spatial-left exit, but there is now a 4.72 N m fore/aft moment. The body
was not moved to hide this new imbalance. Fresh full-assembly equilibrium,
actual harness compliance and off-axis guide retention must resolve it before
this package is credited with free-suspended operation.

## Still absent from the inventory or qualification

- End trimming and junction overlap corrections: the tube material is an
  **ideal untrimmed-member allocation**, not finished manufactured geometry.
- Actual eyes, fasteners, brackets, guards and their prices/ratings.
- A complete old/new frame load path under all equipment and cable loads;
  current beam results use the previously disclosed clamped interfaces.
- Body contact, articulated fit, motion clearance and single-line/dual-line
  free-motion qualification.

The 40 kg provisional target is missed by an even wider margin. Neither a
cheapness claim nor a lightweight/wearable feasibility pass is justified.
