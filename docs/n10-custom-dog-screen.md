# N10 custom disconnect: necessary geometry bounds

30 September 2026. This is a bounded alternative to the catalogue disconnect,
not a selected replacement, complete CAD design or manufactured rating.
The running supported service simulation still uses its ideal clutch.

## Retained result

`python -m work.n10_dog_geometry --output FRESH_DIRECTORY` reconstructs the
annular-blank/pocket proxy and all 16 torque/material/load-sharing hypotheses.
The receipt is `work/n10-dog-geometry-screen-v1`; three focused tests in
`work/n10-dog-geometry-tests-v1` pass in 0.224 s with unchanged sources.

The male and female uniform-material proxies are 0.56403 and 0.45246 kg.
Adding an explicitly **undesigned** 0.4 kg actuator/latch allowance yields
1.41649 kg. This is not a complete assembly mass and cannot replace the
3.9916 kg bare catalogue unit in the equipment inventory. Bearings, shaft,
hub attachment, housing, retention, electrical supply and a realized actuator
remain additional or unresolved. No manufacturing quote or cheapness claim
is supported. Density, yield strength and notch factors are hypotheses.

Two of the 16 cases fail the declared necessary 2x yield-ratio proxy:

| Torque | Assumed dogs carrying load | Notch factor | Assumed yield | Ratio |
|---|---:|---:|---:|---:|
| 120 Nm | 1 | 3 | 250 MPa | 1.643 |
| 160 Nm | 1 | 3 | 250 MPa | 1.233 |

The other 14 cases passing that algebraic screen does not qualify them.
In particular, equal sharing by three teeth is not guaranteed by having six
teeth. The bending calculation assumes the contact resultant acts halfway
along a fully engaged tooth. Edge loading, incomplete engagement, root/rim
stress, tolerances, fatigue and impact are not covered. The contact-pressure
proxy is reported but no allowable contact rating has been supplied.

The rotated-corner geometric fit permits only +/-0.001190595 rad
(+/-0.06821 degrees) of relative phase about each matching orientation.
Checking only near-zero relative speed is insufficient: two stationary but
misaligned halves cannot magically engage. This result is for the ideal
rectangular geometry, without chamfer, deflection, runout or contamination.

## Decision and next join

Keep this as an unqualified custom candidate; do not promote its mass,
torque proxy or inertia into a successful machine trajectory. A positive
coupling is not a slip limiter; the separately accounted limiter remains.

Before common-runtime substitution, require finite axial motion/force/work,
phase alignment or a physically accounted indexing process, full engagement
confirmation, unloaded-release guards, backlash/impact accounting, and an
explicit power-loss state. Spring-engaged behavior could cause engagement
during launch; power-engaged behavior can remove the retrieval load path;
a mechanically retained two-position proposal needs an actual latch and
energy/feedback model. None is intrinsically safe merely by its label.

Then resolve shaft/hub, ring/root, bearings, material/process and assembly
tolerances; rebuild package mass and launch inertia/tail work; test the actual
joined normal and fault sequences. Do not spend on detailed custom manufacture
until it offers a defensible whole-device advantage over the catalogue route.

The immediate integration priority remains completing the physically owned
air/brake service cycle and finite disconnect behavior, not optimizing this
isolated proxy. N10 remains open; no user-only blocker is asserted.
