# Editable winding geometry in the ALE-current candidate

The optional winding input supplies line diameter, drum width, packing fraction
and flange radius. With winding enabled, the existing `radius` field means
**core radius**; without it, that field remains the constant effective radius.
The complete line inventory must fit the chosen flange envelope. Unsupported
packing fractions, missing/invalid dimensions and over-capacity drums are
rejected rather than silently truncating stored rope.

This is an equivalent-annulus approximation. It computes changing radius,
stored mass and polar inertia; it does not simulate individual layers, crossover
routing, level-wind mechanisms, compression of wound rope or guide friction.
Packing and other dimensions remain editable assumptions pending measurement.

The same instantaneous radius is used by the rope/reel speed conversion,
gear connection and both Coulomb ports. Radius derivatives enter the reel
energy equation and the acceleration constraint of a locked clutch. Merely
changing the displayed radius while retaining a constant-radius constraint
would violate that coupling; the wound locked-limit test explicitly checks it.

Thirty independent volume/inertia/finite-difference checks and the thin-line
constant-radius limit pass. Wound rigid-connection inputs roundtrip through the
source-bound checkpoint. The first whole-energy equivalence assertion exposed
a 5.82e-10 J cancellation difference; using the existing stable chemical-energy
expression makes the unchanged assertion pass. Its failure note is retained.

The wound 20 ms engagement/braking/capacity-drop/isolation campaign passes all
six declared gates at both maximum timesteps. Worst physical-state difference
is 1.145e-9, event difference 8.42e-17 s and maximum energy discrepancy
2.61e-8 J. `work/r13-flux-wound-campaign-v1` retains full parameters and states.
This is not evidence for long travel, real packing efficiency or full-body duty.

The independent-rotor checkpoint is being verified separately. Its first
corruption test tried to edit a Python tuple instead of the serialized JSON
array; the test now mutates the actual JSON representation. No physical
state, event tolerance or heat acceptance limit was changed for that repair.

The fresh full experimental regression passes 324 tests with unchanged sources
in `work/r13-flux-wound-regression-v1`. The independent-rotor checkpoint test
is not included in that count yet.
