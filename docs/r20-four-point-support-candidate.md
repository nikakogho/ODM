# R20: four-point support candidate

This is an inexpensive-in-principle geometric alternative in simulation,
not a completed wearable harness design or a purchasing recommendation.
Its purpose is to test whether the diagonal two-point layout contributes
to the lateral motion exposed by the finite-receiver stopping campaign.

The baseline uses points (+120, +50) and (-120, -50) mm in equipment XZ.
The candidate uses all four combinations of X = +/-120 mm, Z = +/-50 mm.
Each corresponding person-root point is 100 mm above the root in Y.
Each candidate connector has half the baseline connector's stiffness and
damping: 10 kN/m and 50 N s/m, versus 20 kN/m and 100 N s/m. Rest length is
unchanged at 0.37057 m. Thus the total vertical stiffness and damping remain
40 kN/m and 200 N s/m. No mass, inertia, controller gain or receiver parameter
is changed, and the simulation starts afresh, not from a changed live harness.

Three tests verify aggregate properties, initial force/energy/derivative
parity, exact preservation of body/drive models, rejection of unknown baseline
geometry, and the rank of the vertical-extension rotational stiffness term.
That last term has rank one for the diagonal and rank two for four corners;
this does not describe the full preloaded geometric stiffness or prove that
the baseline had a zero-frequency mode.

`work/r20-four-point-modes-v1` records the frozen-time tangent on two meshes
and three finite-difference steps. Weakly damped modes remain. There is no
claim that the layout eliminates sway based on the local spectrum alone.

The fresh `work/r20-four-point-support-probe-v1` runs to 1.5 s. Prospective
checks retain the original 1 mm/s threshold across person, equipment,
terminal and reel at all final-100-ms samples. Current, clutch, tracking,
energy, closure and taut straps also remain checked. The run **fails sampled
settling** while its other eight checks pass. The independent saved-state
audit reproduces the failure and passes all eleven combined audit/design tests.
An independent audit checks all 75 physical samples, not just endpoint
metadata; its three added tests reject corrupted early samples and a
stationary false positive. It reuses the five settling-audit tests.

Remaining physical questions include real mass/strength, body contact and
pressure, fit, strap routing, mount loads, available damping, failure of any
connector and whether that geometry is wearable. This candidate does not
close R20, R21, R24 or R40.

The candidate's final maximum speed is **2.113 mm/s**, compared with
**1.874 mm/s** in the two-point baseline continuation. The late trace is shown
in `work/r20-four-point-support-visual-v2/support-layout.png`. There is no
demonstrated settling benefit, so this candidate is **not promoted as a fix**.
This one-case comparison is not a general ranking of real harness layouts;
it would require mesh/time checks and broader body/geometry cases to make one.
Changing the attachment count alone is not an adequate anti-sway strategy.
