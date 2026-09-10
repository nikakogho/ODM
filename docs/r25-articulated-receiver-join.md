# R25 articulated receiver/environment join

The articulated actual-current branch now carries the cable environment in
its own model. Launcher and receiver springs, optional drag/strain damping,
bending and conservative self-contact therefore enter the same force and
energy evaluations as the articulated body and straps. The environment must
refer to the identical cable/chassis model. Disabled behavior is unchanged.

An ideal finite-aperture receiver brackets capture/miss and capacity failure
without reconstructing mechanical or electrical states. Capture creates a
zero-preload spring at the actual event position. Failure removes that spring
and explicitly transfers its stored energy to the declared fracture ledger.
It does not represent penetration, keeper dynamics or arbitrary-wall gripping.
As in the prior rigid branch, detection is endpoint/bracket based: swept contact,
tangential friction and multiple encounters are not qualified by these tests.

Ten additional tests cover disabled equivalence, environmental energy gradients,
external wall reactions, current-driven energy and momentum accounting,
timestep refinement, capture/miss/failure, preserving pre-existing environmental
forces, exact restart before/after each event and rehashed semantic corruption.
The full source-frozen experimental regression passes **174 tests**, no failures,
errors or skips, in 74.89 seconds:
`work/r25-articulated-capture-regression-v1`.

The restart contains the complete underlying hybrid model/state, receiver,
anchor/event/fracture state, future command schedule and original energy
reference. It rejects histories incompatible with the retained capture state.
The expected model remains an explicit caller input; a general user-facing
parameter loader is still separate work.

The new `scripts/run_articulated_receiver_campaign.py` is a deliberately small
continuous spring-launch fixture: 40 ms, EA100 N, one cell, no gravity, 40 kg
equipment and a synthetic two-segment 120 kg person. It exercises the newly
connected path before longer/stiffer campaigns. It is not full-duty retrieval,
real anthropometry, mesh convergence or physical validation. Each case has a
300-second investigation budget, complete state/frames on failure, unchanged
adaptive tolerances and a source-bound restart on success. Campaign results
must be recorded separately; launching a runner is not a passing result.

## Continuous short campaign result

The capture, miss, immediate weak-receiver failure and electrical-isolation
cases all complete with unchanged sources. The greatest energy discrepancy
across these cases is 8.15e-9 J. Capture occurs at 4.273901 ms. The deliberately
weak 0.5 N receiver fails immediately because engagement damping alone produces
about 1.86 N; this is a retained adverse outcome, not a successful attachment.
The powered and isolated cases produce different actual currents.

The 100/50 us outer-step comparison passes fixed q/v/circuit/event bounds
1e-6/1e-5/1e-5/1e-7 respectively; its largest velocity discrepancy is 1.30e-11.
Both use the same inner adaptive tolerance, so this tests outer-step/event and
command consistency, not independent solver or spatial convergence. Two
assessment tests reject incomplete/source-mismatched cases and deliberately
failed numerical/event gates. Evidence and the inspected state-derived figure:
`work/r25-articulated-launch-assessment-v1`. Exact end-state restart checks pass
for every case. The source-bound raw cases retain complete geometry and states.

The body moves only slightly in 40 ms; nearly overlapping strap curves are
expected and do not demonstrate useful lifting performance. There is no quiet
hold/full-retrieval claim here.

R19/R20/R25 remain open. Full-load/full-stiffness/long-travel behavior, anatomical
joint/strap contact fidelity, operational control, twin integration and empirical
validation are not replaced by these enabling checks.
