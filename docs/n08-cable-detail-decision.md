# N08 — cable-detail decision (assessment complete)

N07 is committed as `b2917c5`. It is a reduced guided integration witness,
not the final cable model. N08 asks which outputs change when the cable has
internal degrees of freedom, before paying for complete long 3D missions.

## Prospective comparison contract

Use N-output-v1's existing position (2 mm), velocity (5 mm/s) and force
(2 N + 0.5%) budgets. Compare vector norms at both endpoint ports over common
sample times, plus accepted-step/midpoint peak loads and speeds. Report impulse
differences without inventing a new pass threshold after looking at them.
Cable shape and nodal velocity are reported separately; the historical failed
nodal-velocity gate remains failed. Numerical conservation and temporal
agreement must be distinguished from agreement between spatial reductions.

The fixed-material diagnostic uses the existing tension-only segment potential
and a consistent linear-element mass matrix. Tests match its locked-material
inertia exactly against the owned variational runtime and compare the mass
solve with a dense solve. The additional viscosity law is tension-only and
passive, with clipped unloading explicitly entered as heat. No numerical
energy correction or damping fitted to a desired answer is introduced.

The endpoint cable force includes distributed-cable inertia: it is recovered
from the endpoint mass equation, not silently equated with the nearest
segment's constitutive tension. Both measures remain available. One endpoint
is an aggregate 120 kg person plus equipment mass, not an articulated person.
There is no motor, bus, harness, payout or keeper in this diagnostic.

| Subcase | Boundary and purpose | Explicit limitation |
|---|---|---|
| Long-line launch transient | 16 m fixed material, 17 m/s tip velocity with affine internal velocity, free endpoint masses, 40 ms | Neither spool payout nor actual launcher/capture outcome |
| Sag/curved perturbation | 8 m 3D gravity equilibrium, 1 mm/s transverse perturbation, 200 ms | Prescribed equilibrium endpoint forces, not a full harness |
| Slack pickup | 8 m material in a 7.9 m straight span, 0.35 m/s affine extension, 400 ms | 1D slack-to-taut limit; a hanging 3D slack loop remains unresolved |
| Abrupt stop response | 1.6 kN preload, aggregate mass moving away from a fixed receiver at 0.5 m/s, 350 ms | Ideal fixed receiver; no brake or receiver compliance qualification |
| Asymmetric pull | Curved 3D equilibrium, 100 N in each of two axes ramped over 20 ms, 200 ms | One line; not dual-line load sharing |
| Support loss | Remove the aggregate body's equilibrium external support, 300 ms | Other endpoint retains its prescribed load, not a verified receiver |

Initial material velocity fields and loads are deliberately specified, not
claimed to have come from the actual mission. This isolates spatial reduction
error; it cannot validate missing component outputs. Current, body orientation,
harness loads and capture outcome must be marked unassessed, never zero.

## Investigation and resource bounds

Initial 1/8/16-element V1 cases all complete their conservation gates. They
already show why endpoint displacement alone is insufficient: in the launch
transient, 1 versus 16 elements differs by only 1.22 mm in endpoint position,
but 0.0680 m/s in velocity and 23.9 N in force history. That does not establish
the 16-element answer as converged. The support-loss velocity discrepancy is
also just outside the 5 mm/s decision budget. Other default cases are closer.

Completed comparisons: 1/8/16/32 elements; EA = 10 kN, 250 kN, 2.5 MN; density
= 0.015 and 0.03 kg/m; material viscosity = 0, 2 and 20 N s (provisional
sensitivity coordinates, not measured cable properties). The full EA/density
grid uses zero viscosity; the two additional viscosities use nominal EA/density.
Repeat nominal 16/32 cases with half acoustic step and tighter tolerance.
Six hundred seconds per case and 1,800 seconds per investigation remain review
ceilings. Save every completed case and preserve incomplete/failing campaigns.
Do not extend refinement merely to force every cable-node velocity to pass.

Higher density changes this diagnostic's active cable and remaining material
on its drum; the opposite stowed line is held at the baseline inventory. This
is a named one-line sensitivity, not a requalified whole-package BOM.

## Sealed findings

`work/n08-seal-v2` checks 192 main cases, 13 temporal cases and 38 passing
focused tests against current sources. All cases pass their conservation
checks. This completes the fidelity **assessment**, not qualification of every
regime or the full system. Nominal spatial case time totals 100.63 seconds;
the focused regression took 30.71 seconds. No case crossed the review ceiling.

| Nominal subcase | Endpoint-output decision | Boundary |
|---|---|---|
| Sag, asymmetric pull, straight slack pickup, stop | Reduced adequate for tested endpoint outputs | Only stated fixture and material; not current/harness/capture or 3D slack |
| Support loss | Distributed detail required | 1 versus 32 elements changes endpoint velocity by 0.005210 m/s; detailed comparisons pass |
| Launch transient | Reduced inadequate; detailed reference still inconclusive | Velocity differs by 0.06830 m/s, force by 24.21 N; both successive force mesh comparisons do not pass |
| Stiff-material stop | Inconclusive in space and time | Conservation passes but force convergence fails |

All nominal 16/32 temporal comparisons pass. Material-grid agreement alone
is not temporal qualification: the nonnominal settings do not have the same
complete temporal campaign. At EA=2.5 MN and density 0.015 kg/m, a finer
16-element stop run changes force history by 739.56 N and a peak by 119.27 N.
Its position and velocity comparisons pass. The roughly 5.9–6.1 kN resolved
peaks therefore must **not** become qualified component design loads.

The viscosity coordinates are sensitivity probes, not measured damping or a
selected material. `maximum_slack_segments` counts zero-tension segments,
including exactly unloaded taut segments; it is not a geometric slack-loop
measurement. Initial V1 evidence and all inconclusive outcomes are retained.

[Saved-data diagnostic figure](../work/n08-figure-v2/cable-detail.png) and its
SVG/hash receipt are generated by `scripts/n08_plot.py`. The decision table is
in `work/n08-decision-nominal-v1`; the final seal recomputes its comparisons.

N09 must test moving material, actual declared compliant boundaries, curved
slack/contact and relevant output convergence. No unresolved old nodal-velocity
gate is waived. Motor current, body orientation, harness force, payout, capture
outcome and lifecycle-event convergence remain unassessed by this diagnostic
and must be evaluated in the integrated runtime during N09–N14.
