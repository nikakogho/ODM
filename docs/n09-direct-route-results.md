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

### Free-body method checks and comparison-frame correction

The existing initialized BDF method also fails the next 10 ms free-body
interval within 120 s (`work/n09-free-method-probe-v1`). A prospective,
explicitly opt-in unit-aware error allocation (`free-guide-v1`) keeps the
same physical equations and end-to-end gates, but does not solve the stall
at either tolerance 1e-6 or 1e-7 (`work/n09-free-scale-probe-v1`). All four
method/stencil checks stall near absolute time 0.0966 s. No completed
continuation or refinement agreement is claimed. Further tolerance retries
are not the next action; retain trial states to inspect the local dynamics.

The selected regression passes 24 tests without skips in 126.128 s
(`work/n09-frame-and-error-scale-tests-v1`). The comparison postprocessor now
undoes each declared numerical world translation before comparing absolute
body/hook positions. It does not subtract measured displacements or align
away a real motion error. This will be applied as a separately retained
post-audit to the source-frozen V3 trajectory campaign; its original report
is preserved. Nine targeted comparison/IO/observer tests pass in
`work/n09-common-frame-comparison-tests-v1`.

### Trial-state diagnosis: unloading, guide lift-off and slack

`work/n09-free-interval-profile-v1` preserves solver trial states separately
from accepted trajectory data. The stalled interval unloads the rope: guide
penetration falls from about 90 micrometres at 0.09 s to below 0.4 micrometres
near 0.096587 s, and the number of active contact samples falls from 110 to 2.
Several long-span elements enter negative strain while neighbouring elements
remain barely taut. These trial states are not a completed physical solution.

A centered position perturbation of 1e-7 m can cross taut/slack branches in
the short contact elements. The next derivative candidate therefore freezes
and subtracts the existing cable force only inside the Newton Jacobian,
then restores its analytic active-branch tangent, including the rotating
first-point map derivatives. The actual ODE, unilateral force law and heat
ledger are unchanged. Three force/tangent/scope tests pass in
`work/n09-free-pose-cable-tests-v1`; full-RHS and continuation tests are still
required. This is a falsifiable solver diagnosis, not yet a proved resolution.

The current 16/32/48 spatial campaign refines the guide-contact window, not
the entire deployed free span: all three retain four long-span elements.
Even a passing contact-window comparison will not close the outstanding
free-span wave, slack/re-tension and full mission resolution obligations.
The 48-contact-cell run is substantially slower; if its original 1,500 s
review budget is reached, retain the incomplete trajectory. A separately
budgeted, exact-state continuation may finish that specific comparison after
a runtime review; do not call the partial run complete or silently change
its budget. No new physics or relaxed output criterion is justified by cost.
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

### Completed V3 supported comparison (30 September)

The separately budgeted 32/48 continuations both finish 6.2 s, preserving
the original review-budget failures and exact complete-state joins. Their
combined solver/warmup costs are 1661.508 s and 2566.725 s. The strict
common-world-frame time, 16-to-32 and 32-to-48 post-audits all pass without
changing a threshold. Evidence: `work/n09-direct-v3-*-post-audit` and
`work/n09-direct-space{32,48}-continuation-v1`. This qualifies this supported
short retrieval's contact-window comparisons, not its four-cell long span,
long holds, free wearable mounting, launch or full-mission runtime.

### Ten-second supported brake-only extension

The same complete 6.2 s physical end state continues for another 10 s with
the clutch open and brake holding. A guarded local Jacobian changes the
Newton derivative, not the ODE or heat gate. Baseline/tighter-time runs both
complete with unchanged sources in 233.139/251.492 s including warmup. Peak
person speed is 0.000270383 m/s versus the existing 0.005 m/s hold gate;
the maximum energy discrepancy is 3.50e-10 J. The common-clock body, hook,
force, current and guide-phase comparison passes. Evidence:
`work/n09-long-hold-v1-{base,time,comparison}`. This is a quiet supported
hold, not hot-brake endurance, capacity loss, free-body stability or 16 m duty.
The imported source-identical *physical* model and state are checked; the
new numerical method means this is not labelled an identical-source replay.

### Free-span unloading and public-class stiffness

`n09_direct_package.reference` and the fresh initializer now accept independent
`free_cells` and `ea_N` inputs. Three new input-contract tests, together with
the three brake-only derivative tests, pass. Guide-contact resolution is no
longer silently presented as long-span resolution. The first 4/8-cell, 1 m/s
upward-velocity perturbations retain whole-case runtime stops at 0.31/0.28 s;
neither reaches its requested 0.4 s horizon. Both remain taut and energy-valid.

A separately named, opt-in `brake-guide-v1` numerical allocation uses physical
units: at tolerance 1e-6, positions/angles 1e-8, ordinary speeds 1e-6 and guide
spin 1e-3 rad/s. The latter is 3e-5 m/s at the 30 mm rim. This changes local
solver effort, not force laws, physical damping or the end-to-end output gates.
Its scope/refinement test passes. V2 completes the full 0.4 s at 4/8/16 free
cells in 322.14/326.61/345.00 s including setup. Both spatial comparisons pass.
The complete retained V1 prefixes also agree under the existing output gates;
those prefix checks do not relabel the old whole-case failures.

Seven strict comparator tests pass. The V2 tighter-time 8-cell case stopped at
the original 600 s whole-case budget, with an accepted 0.36 s prefix. One
reviewed exact-state suffix completes 0.4 s at 777.149 s combined cost; its
strict full-horizon time comparison passes (`work/n09-wave-v2-time-comparison`).
The first suffix physically finished but lost its raw output to a reporting
exception: a dense 0.36 s observation was incorrectly required to equal the
accepted 0.36000000000000015 s state. That failure is retained. The corrected
combiner checks complete restart state separately from the common observation
clock and retains raw suffix data before postprocessing. Four focused tests
cover dense/boundary distinction, full-state identity, clock defects and failed
postprocessing retention. Original runtime stops are not relabelled passes.

A 1.5 m/s perturbation and an 810 kN material case are separate probes
aimed at actual unloading into slack; none is a launch or commanded manoeuvre.
The impulse's added kinetic energy is explicitly included in its initial
energy reference. A 145 N m brake capacity event terminates as a physical
outcome rather than silently increasing the brake rating.

The fresh 16-contact/8-free-cell equilibrium at EA=810 kN completes in 105.77 s;
maximum unlocked acceleration is 7.53e-5 m/s² against 1e-4. The published
stiffness class is documented in `n09-rope-public-input-review.md`; it is not
measured rope identity, cyclic behavior, calibration or a load rating.

The 810 kN dynamic run stops at 600 s with accepted time 0.31 s. Its reviewed
exact-state continuation reaches **brake capacity** at 0.3462752298 s, with
combined cost 772.351 s and an energy-valid prefix. This is a numerically
reached physical outcome, not the requested full 0.4 s horizon or an accepted
holding design. Brake-slip continuation and event refinement are outstanding;
do not increase the configured 145 N m capacity to hide the result.

The stronger 1.5 m/s, EA=250 kN disturbance reaches geometric free-span slack
at 0.0639127563 s. It accepts through 0.0739127563 s; the next interval fails
the unchanged 120 s review budget. The accepted energy discrepancy remains
2.71e-8 J or less against 0.001934 J. No re-tension pass is earned.

An opt-in contact-branch Newton derivative addresses a specific defect of the
old 1e-7 m centered stencil: an inactive contact closer than that to its
boundary gets artificial averaged stiffness. Two primitive tests pass. At
the saved slack state both old/new guide position blocks are actually zero;
the corrected whole-guide finite-difference probe agrees on velocity blocks
to 4.1e-10 relative or better. Thus this is not evidence the defect explains
the stalled interval. The earlier V1 probe incorrectly added guide heat to
force; V2 fixes that diagnostic and supersedes its velocity discrepancy.
The bounded actual interval trial determines whether the branch derivative
helps during subsequent contact changes. The physical RHS is unchanged.
That bounded interval **also fails** at trial-relative time 0.002125 s after
120 s of integration work (252.170 s including explicit warmup), almost the
same location as the old derivative. Park it as a failed remedy. Eleven
source-frozen tests pass, including a full assembled derivative and short
interval equivalence check, continuation guards and box/segment geometry.
Those algebraic passes do not override the failed slack trajectory.
