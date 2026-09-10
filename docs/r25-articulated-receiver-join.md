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

R19/R20/R25 remain open. Full-load/full-stiffness/long-travel behavior, anatomical
joint/strap contact fidelity, operational control, twin integration and empirical
validation are not replaced by these enabling checks.
