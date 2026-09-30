# Geometry-owned bank inputs

The optional N04 `caliper_bank` object requires `parameters` and `mounts`;
it also accepts optional Boolean `moving_pistons` (default false).
Parameters are the complete `n10_caliper_bank.Parameters` serialization except
`piston_axes_local`: those axes must be derived, not copied by the user from an
earlier body frame. The supply count and active-side indices remain explicit.

Each mount names its equipment caliper and supplies a component-local point,
unit axis, provisional piston material density and stroke bounds. The existing
mapper validates cylinder fit, nominal travel, residual component/body tensors,
unique ownership and active-disc membership. N04 derives the body-principal
mapping from the current package. Dimensions or component positions therefore
rebuild the result; they do not relabel a historical trajectory.

Initial chamber equilibrium is calculated at the **actual built assembly pose**,
including each axis's gravity component. Using the mechanical template pose
and then replacing only the body orientation would give the wrong piston
preload. The new input test explicitly uses non-axis-aligned gravity.

This adapter instantiates the existing supported bank. All six housing
coordinates must remain fixed during its finite-flow dynamics. The mapped
four-piston port is reported, but is not silently enabled in free-body dynamics.
Explicit `moving_pistons: true` enables that mechanical port only for sealed
references: zero regulator/supply/vent areas, no relief, and no leakage. The
existing mass inventory supplies the piston material once; translated piston
corrections enter mass, energy, constraint forces and impulses. This is not
the moving through-flow model. The broader 47-test implementation receipt is
`work/n10-moving-bank-tests-v1`; short trajectory qualification is separate.
It neither fixes the old air-supply package mass nor counts a gas-energy ledger
as gas momentum. The complete pneumatic inventory and moving-flow join remain
N10 tasks. No new default package or previously passing mission is changed.

Reproduction: run `python -m unittest scripts.test_n04_bank_inputs` with the
repository environment. Tests cover actual-pose gravity, changed dimensions
and location, unchanged total mass, complete source-bound restart, stale
hand-entered axes, undersized proxies and duplicate aggregate/bank ownership.
The fixture is an input/restart check, not an admissible supported equilibrium
or a new full mission. A fresh solve is still mandatory before motion.
