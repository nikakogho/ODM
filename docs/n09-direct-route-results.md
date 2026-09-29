# N09 direct-route baseline and support boundary

## Complete supported baseline

`work/n09-direct-retrieval-campaign-v2/base16.json` completes 6.2 s of actual
current-driven preload, 50 mm lift, brake transfer, unloading, isolation and
short hold. Raw output is independently retained in `base16-raw.json` before
clearance processing. All seven development checks pass, including energy,
unchanged sources and clearance at every saved accepted frame. This does not
establish continuous swept collision clearance or numerical refinement.

This source snapshot includes the deposited helix, moving takeoff, phased
carriage, screw inertia and finite-guide contact. The installed equipment is
52.701 kg plus the required 120 kg person. The 40 kg screening target still
fails. The comparison campaign's finer time/space cases remain separate gates.

The tighter-time 16-element run subsequently completes. Its strict saved-run
audit passes common-clock histories, event order/time and accepted/midpoint
peaks with identical physical inputs and sources
(`work/n09-direct-time-strict-audit-v1`). The baseline's final rise is
49.6084 mm, peak current 44.4782 A, and peak isolated person speed
0.000289854 m/s. This is temporal, not spatial, qualification.

The 32-element case fails before motion: maximum initial unlocked acceleration
is 0.000154592 m/s2 against the unchanged 0.0001 gate. Its failed receipt and
campaign summary are retained; the 48-element run is not attempted by that
campaign after this prerequisite failure. Locating and correcting the residual
is still computer work, not a physical-evidence blocker.

`work/n09-direct-motion-figure-v1/motion.png` plots actual saved output and
was visually inspected. Both body translations sideways and both attitudes
are externally constrained; vertical body motion, rope motion and wheel
rotation remain simulated. No launch or free-hanging pose is implied.

## External wrench exposes a real missing design requirement

`work/n09-direct-support-balance-v1/summary.json` computes total COM from the
gravity derivative of the owned potential, including distributed and stored
rope and moving carriage. With the actual finite-receiver force, the upright
pose has a 0.389655 m horizontal COM/load-point offset. Its external moment
about COM is approximately (-567.400, 0.016, -336.826) N m, magnitude
659.844 N m. The residual net force is only 0.055 N horizontally; vertical
weight balance remains tight. Force balance alone concealed this moment.

Two independent algebraic tests cover the weight-times-offset limit,
translation/rotation covariance and collinear zero-moment limit. This is a
necessary static-balance result, not a prediction of final swing angle or
uncontrolled instability. Internal motor, brake and strap forces cannot cancel
the net external moment of the entire assembly.

Consequences for N11/N13: solve an actual free equilibrium and transient;
assess the carrier/person relative pose and pickup locations; require a
declared wall/ground contact where used. A second line can change the external
wrench, but cannot simply be assumed to remove all pitch/roll demand. Moving
a pickup must retain physical routing, guide angular range, occupied body
clearance and the resulting mass/inertia. No invisible support is a design fix.

## Retained unsuccessful dynamic release

`work/n09-direct-support-release-v1/raw.json` preserves a 0.2 s prospective
free-support release attempt. The initial zero-velocity state and strap lengths
were unchanged; all ten artificial support coordinates were unlocked. Radau
hit its 120 s interval review budget during heat quadrature at a trial time
of 0.002894 s, before accepting the first 10 ms output interval. No completed
dynamic release or stability result is credited. This is a numerical failure,
not a human-only barrier or physical proof of failure.

The unchanged supported refinement campaign and moving restart campaign
continue. N09 is open; free-pose/contact/harness work remains an explicit
integration obligation rather than being hidden behind this baseline pass.

### Warm-start release diagnostic and independent wrench checks

V2 explicitly evaluates the mechanical RHS before starting the unchanged
120 s interval budget; all setup time is still reported. This removes the
first-interval compilation failure, but does not solve the entire runtime
problem. Nine 10 ms intervals are accepted with energy discrepancy at most
1.514e-8 J. The next interval exhausts its integration budget after 48,151
mechanical evaluations. Accepted end is 0.09 s of the requested 0.2 s; the
case remains incomplete (`work/n09-direct-support-release-v2`). Total wall
time including setup is 645.390 s. Do not extend the timeout blindly.

The accepted prefix shows 5.186 rad/s carrier rotation-vector rate and
0.423 m/s person speed. The logged carrier angle includes its nonzero initial
principal-axis orientation and must not be read as an angle change from the
upright assembly. A relative rotation must be computed from both orientation
matrices for any user-facing tilt measurement. These are short-prefix model
outputs, not a converged free-motion envelope or an eventual-stability verdict.

Two independent tests in `test_n09_direct_free_momentum.py` pass in 88.096 s:
actual package mass/kinetic/RHS parity against the independent reference with
both body attitudes free, and total linear/angular momentum rate under gravity.
They include the person, guide rotor, stored helix and phased carriage. This
supports the wrench diagnosis without resolving the long-run numerical failure.

### Bounded numerical-method review

The two smaller centered-Jacobian steps in
`work/n09-free-derivative-probe-v1` both fail the unchanged 120 s interval
budget from the accepted 0.09 s origin. Steps 1e-7 and 1e-8 reach trial
times 0.006586 and 0.006934 s respectively within the requested next 0.01 s;
neither produces an accepted continuation. Sources remain unchanged. This
rules out simply repeating that stencil adjustment as a sufficient fix.
An explicitly bounded comparison with the existing initialized BDF method
is the next method diagnostic; it is not a new physical model.

`work/n09-initial-residual-probe-v1` independently retains the full initial
RHS before the fine-mesh gate rejects it. The 32/48 contact-cell maxima are
1.545922e-4 and 2.818180e-4 m/s2. Their largest constrained force residuals
are approximately 2.63e-9 and 3.23e-9 N on tiny cable elements. They are not
an unbalanced person or a missed macroscopic support force. The original
1e-4 m/s2 acceleration gate still fails.

The bounded full-position Newton experiment
`work/n09-initial-correction-probe-v1` includes all three cable coordinates,
not just the initializer plane. Twelve additional corrections do not pass
either mesh: best accelerations are 1.143824e-4 and 2.356317e-4 m/s2.
Residual oscillation at this scale motivates an exactly translated,
guide-centred coordinate-frame test to reduce cancellation, with unchanged
physical geometry and unchanged acceptance limits. No fine-mesh pass is
credited from these unsuccessful diagnostics.

The guide-centred frame experiment then passes both unchanged acceleration
gates after one full-position Newton correction: 32 cells 2.644201e-5 m/s2,
48 cells 3.543388e-5 m/s2 (`work/n09-initial-frame-probe-v1`). The integrated
initializer reproduces those values, and the 16-cell value is 2.695287e-5.
All three fresh source-bound receipts complete in
`work/n09-initial-residual-probe-v2`. All world-position coordinates and world
spring endpoints move together; body-local dimensions, attitudes and physical
forces are not changed. Four tests pass for force/heat/mass covariance,
gravitational energy-origin shift, round-trip coordinates and invalid inputs.

This resolves initialization, not spatial trajectory qualification. A fresh
four-case V3 campaign uses that source snapshot for both meshes and time
refinement. Four isolated processes may run together, with BLAS/OMP each
limited to one thread and the existing 1,500 s per-case review budget retained.
The complete numerical comparison and each saved-frame clearance check remain
mandatory; successful worker exit alone is never sufficient.

V3 baseline and tighter-time runs complete. The 32/48 cases stop at the
unchanged 1,500 s whole-case review limit, at accepted times 6.04/4.54 s.
Their raw states and failures remain retained. The slow cases are dominated
by the finer numerical model, not a detected energy or actuator failure.
To finish the already declared comparison, permit one exact-state continuation
per case, with at most 1,500 s additional case work and 3,200 s total including
explicit restart warmup. Per-interval budgets and all accuracy gates remain
unchanged. This is a documented method/runtime review, not a practical-mission
runtime pass. Further retries beyond this continuation require another review.

`work/n09_continue_direct_campaign.py` binds the original source/input/model,
complete state, energy origin, controller flags and event history. Its result
must merge at exactly the saved boundary without resetting heat or erasing
prior peak failures. Three focused combiner tests pass. The original failure,
restart packet, continuation leg and combined report are retained separately.
V1 lifecycle packets regenerate report metadata, so the source-bound original
report's numerical world translation is explicitly carried alongside the packet.
