# Current simulation status

**Finer recordings** · [All four numerical comparisons](span-refine.md) passed at 0.25 and 0.125 ms. The original 110 and 120 kg cases held, and both cases with added turning moment tilted. A [status mismatch](phase-boundary.md) at 4.00 s in the 120 kg case still fails the full check. The angle exceeded the limit when the controller updated. The recorded frame retained the earlier status.

**Fit** · [Two poses of the same mannequin](articulated-overlay.md) reversed every line intersection result. [Upper arm length alone](arm-reach.md) cannot rule out the line being in reach in a freely rotating model. The shoulder placement and actual contact surfaces remain unknown.

**Changing balance during the climb** · The [110 and 120 kg simulations](span-disturbance.md) lost pressure at one contact, reached the tilt limit and later lost both wall reactions under a positive pitch change. The negative 120 kg case held. Motion hashes repeated but six terminal sample counts differed, and the coarser tilt runs failed energy checks. At 120 kg, [changing the pressure split alone](span-bounds.md) cannot preserve all of the original motion. [Legacy arm graphics](span-proxy.md) conflict with the nominal replay and remain excluded.

**Balance at the same mass** · [Changing the pitch demand](span-sensitivity.md) at each of the seven known poses exposed two limits. Readjustment missed the contact share margin at 110 kg and could not balance the positive change at 120 kg. These are static results.

**One spacing** · [Shifting and tilting one rigid pair](contact-span.md) recovers all seven starting balances when the required force and moment are supplied. [All seven climbs](span-motion.md) then passed, with additional timestep checks at both ends. The [replay](span-replay.md) shows the force at each point. A practical way to find the settings remains untested.

**Starting balance** · [Three simplified settings](contact-start.md) missed at least one of seven prepared poses. Translating both contact points together restored the total wall force but left a pitch imbalance in six cases. This test holds the pose fixed and does not simulate a new ascent.

**Two contact points** · [All five forward runs](contact-rows.md) at 60, 90 and 120 kg completed the half-metre climb and hold when two contacts compressed independently. Both stayed loaded. The minimum share was 15.08%. Each mass started with its own calibrated contact positions and compression. The earlier [inverse comparison](contact-inverse.md) matches force and pitch in every archived frame with a small yaw discrepancy.

**Climb dynamics** · In the [90 kg replay](tilt-replay.md), moving and fixed contact offsets gave almost identical rises after 3.86 seconds. Only the fixed offset had triggered a tilt fault. The fault repeated at smaller steps for both [60 kg](contact-passive.md) and [120 kg](contact-refine.md). The coarse 120 kg simulation exceeded the numerical mismatch limit. The [seven successful recordings](motion-replay.md) all rely on ideal moving wall support.

**Ballast enclosure** · [21,600 finite segments](box-clearance.md) cleared the nominal box across 2,160 poses. The closest strap was 48.179 mm from the box. The model excludes the side attachment volumes and human body geometry.

**Latest geometry check** · [Reversing the ideal contact](contact-face.md) kept all 1,728 off-centre static solutions inside the nominal box face. For the first sliding model, [matched side path checks](relative-clearance.md) show 96 off-centre cases below the old reference compared with 32 centred. Neither comparison measures real clearance.

**Contact assumption** · [Common rotation](contact-rotation.md) cannot recover fixed-length balance for any of the sideways offsets. [An ideal sliding contact](contact-relative.md) admits static solutions for all 1,728. These are different models. They leave the physical contact law unresolved.

**Latest static comparison** · [None of 1,728 off-centre examples](contact-lateral.md) balanced at fixed geometry. The [equipment-specific layouts](contact-centre.md) recover all 54 centred checks per mass where [the original failed some lighter cases](contact-mass.md). [Virtual side paths](contact-clearance.md) expose a close approach missed by point checks. [Body clearance](body-envelope.md), packaging, passive stability and dynamics remain open.

**Latest numerical result** · [The 120 kg fault case agrees at finer timesteps](contact-convergence.md). This resolves the timestep question for that simulation alone. The coarse failure remains recorded.

**13 December 2026** · [Evidence review and verification](evidence-review.md) · [Project desk](../README.md). The [fit comparison](fit-study.md) is a separate body measurement study. It leaves the simulation results unchanged.

## October 2026 record

Latest execution direction: [team-built prototype and cash-budget reset](team-build-plan-2026-10-23.md).
User/friends supply labour and have a CNC machinist; selective component and
fabrication sourcing replaces the paid turnkey/facility default. Existing
model results below are unchanged. No new physical evidence exists.

Latest deliverable: [unoccupied contact/harness physical test plan](contact-fixture-test-plan-2026-10-23.md)
and [facility brief](contact-fixture-lab-brief-2026-10-23.md). Fixed rollers and
four straps pass separate-body statics under the stated assumptions. Physical
load sharing, stability and slip are unmeasured; fixture construction/rating
remain unresolved for whichever workshop executes it. A test facility is now
an optional route. Existing dynamic failures are not closed.

Latest priority and evidence: [23 October contact-first decision](contact-first-decision-2026-10-23.md).
The first target is now contact-assisted climbing over 60–120 kg person mass.
The dated status entries below remain historical, source-specific records.

Planning audit: [24 September big-picture roadmap](big-picture-roadmap-2026-09-24.md)
defines proposed N01–N22 execution milestones mapped to the existing R programme.
Approved 29 September; [execution ledger](n-programme-progress.md) tracks the
active programme. Approval does not change the physical/numerical acceptance status below.

## 30 September: supported direct route and mounting redesign

The owned single-layer store, moving guide/carriage and screw inertia are now
integrated in the supported 50 mm retrieval. Its time and successive 16/32/48
guide-contact-window comparisons pass. Original fine-case runtime failures
remain retained separately from their reviewed exact-state continuations.
A further ten seconds of brake-only holding and its time refinement pass.
These are source-bound numerical witnesses, not physical validation.

Independent 4/8/16 **free-span** refinements now complete a 0.4 s supported
unloading/reloading disturbance and both spatial comparisons pass; its tighter
time comparison now passes after a reviewed exact-state continuation. The
cable remains taut in that case. The stronger disturbance reaches geometric
slack at 0.063913 s but stalls numerically after 0.073913 s; re-tension remains
unqualified. The 810 kN rigidity case reaches the actual 145 N m brake-capacity
event at 0.346275 s. An exact-state suffix now slips, pays out 1.2635 mm and
recaptures at 0.372343 s, completing to 0.4 s with energy accounting intact.
The full initial-state temporal/event comparison is running; spatial and
full-case qualification are not yet claimed. The original budget failures remain.
See [capacity release results](n09-capacity-release-results.md).
See [direct-route results](n09-direct-route-results.md).

The old free-release fixture is not a finished harness: two collinear straps
cannot balance its 471.7 N m carrier mounting moment. Its body box also
intersects the battery/calipers. Early N11 layout changes remove the screened
body/equipment intersections and reduce the approximate two-line weight moment,
but increase equipment mass to 53.15 kg before unfinished mounting inventory.
An eight-branch ideal-node load balance passes, but the subsequent geometric
screen rejects both upper-front strap routes for drivetrain intersections.
Revised lateral spacing clears that nominal route. An explicit member-level
frame screen adds 3.25–4.15 kg before joints/fittings and predicts 2.00–0.975 mm
nominal deflection with ideal rigid joints and clamped crossbar interfaces.
This is not a complete inventory or a free-body qualification; see
[member screen](n11-mount-frame-screen.md). The saved figure shows projections
of those actual geometry inputs, not a motion replay.
Single-line upright balance remains unresolved. See
[mounting audit](n11-mount-load-path-audit.md) and
[layout candidates](n11-layout-candidates.md).

N09 is still open; N10–N18 are not complete. Launch/retrieval continuity with
the detailed physical route, routed slack/reversal/capacity, representative
free-body harness dynamics, complete thermal/fault/control joins and full duty
remain computer work. No external-only blocker or full-system pass is asserted.
The older dated sections below retain their original source-specific limits.

## 29 September: N09 integration and corrected winding geometry

N01–N08 have checkpoint evidence; N09 remains open. The short rolling-guide
contact disturbance, canonical isolated slack transition and finite end-stop
probes have qualified comparisons within their stated scopes. They are not a
complete routed launch/retrieve mission. See the execution ledger for receipts.

The physical-route audit finds excessive fleet angle at the existing idealized
outlet and advances a moving level-wind candidate, with carriage work/inertia
still to integrate. A four-bar frame clears the static outer route but has no
strength or moving-clearance claim. A real inner-barrel/rope-radius mapping bug
is fixed: 19 focused tests and corrected static/hold probes pass. Old assembly
mission traces using the smaller radius remain historical until requalified.
Details: [spooling review](n09-spooling-layout.md). The older dated sections
below describe historical source states, not a current whole-system seal.

## 24 September: energy-consistent resolved cable correction

An opt-in fixed-material reference now reuses the existing nodal cable law,
with explicit geometry and endpoint masses. Forces and energy share one
tension-only potential. It conserves energy without a defect ledger and
continues through slackening and re-tensioning. The tightened conservation/
transition campaign passes. The increment-state correction plus tighter
integration now passes two successive late re-tension timestep comparisons
for the 16-segment, 100 ms case. **Trajectory qualification remains open**:
spatial velocity agreement still fails. Independent linear normal modes
reproduce that mesh error; even 1024/2048 differs by 2.14e-4 m/s against
the 1e-4 target. No acceptance threshold was relaxed. The final focused
checkpoint has 60 passing tests, not a complete full-system regression.
It is not yet joined to payout or the full person/winch model. Details and
retained failures: `docs/r30-increment-refinement-diagnosis.md` and
`docs/r30-resolved-energy-slack-correction.md`.

## 23 September: curved motion and slack tests

Four 30 ms curved cable/carrier/reel runs pass their accounting/closure/
momentum/bounded-speed gates. Timestep comparisons pass; 8/16-cell spatial
comparison passes narrowly in velocity. **The physical slack-transition gate
fails:** terminal-support removal is refused after the last accepted 6.6 ms
step when boundary tension would clamp. This is retained, not skipped.
Numerical damping is substantial relative to the small initial wave energy,
so these results do not justify production promotion. Detailed evidence and
stress-run outcomes: `docs/r30-curved-motion-slack-stability.md`.

The 0.3 s tenfold-wave and 30 ms alternating/in-plane stress runs complete,
but the **in-plane energy-growth screen fails**: negative numerical defect
reaches 14.64 times the initial disturbance energy. Accounting balance does
not establish passivity. The backend remains unqualified for promotion;
45 focused regression tests pass while preserving these scenario failures.

## 23 September: opt-in curved backend integrated

Curved acoustic reconstruction is now locally connected to the full
equipment/drive/person/receiver RHS. Both DOP853 and Radau complete a 50 us
vertical-start probe; transverse Jacobian probes no longer trigger the old
domain refusal. Production defaults remain unchanged. Radau takes about
91 s for this probe, and curved transient/event/slack/energy-stability gates
remain open. See `docs/r30-curved-backend-integration.md` for exact scope.

## 23 September: local curved-cell reconstruction

Standalone inverse hydrostatic reconstruction now recovers the curved
reference tensions without normalizing cell geometry: 440 sampled cases
pass. This is not yet a moving-cable or coupled-backend correction. See
`docs/r30-curved-cell-reconstruction.md` for acceptance gates and remaining
flux/energy/slack work. No production physics was changed; R40 remains open.

This page distinguishes current verified substeps from the full requested
deliverable. It does **not** mark all computer work complete.

## Read this first: what is and is not joined

- The longer lift/stop/brake/isolation replay uses the older provisional
  equipment inertia and its supported-reference initialization.
- The editable tilted-input branch has a smaller assumed equipment inertia
  and verified 16/32-cell motion for **50 ms**, not the longer mission.
- The caliper/gearbox mass screen is a separate necessary-condition calculation.
  Its candidate masses, discs, release system and uncertain wear/friction have
  **not** been imported as a complete physical assembly into either trajectory.
- None of these receipts establishes safe person suspension, arbitrary-wall
  attachment, a complete dual-line mission, or calibrated hardware behavior.

The next engineering integration is optional explicit equilibrium/controller
initialization (R30.g4), then actual mass/harness sensitivity trajectories
(R30.g5). Runtime work supports those campaigns; passing a local faster policy
does not substitute for them. Launch/capture/failure, guide contact, dual-line
and compound-fault joins remain computer work. The eventual measurement gate
is real, but it is not the current stopping point.

R30.g4.a now audits the complete stationary residual. Neither the nominal
reference nor the deliberately tilted input meets all stationary targets.
The nominal reference has a [diagnosed hydrostatic boundary residual](r30-hydrostatic-boundary-diagnosis.md):
first/last cable cells accelerate at approximately half gravity because the
current endpoint rule uses cell-center tension. Eight focused tests and ten
mesh/flux diagnostic cases verify the explanation. This is not person
acceleration and does not invalidate transient comparisons; it prevents an
exact-equilibrium claim. Gravity-balanced reconstruction is the next numerical
correction gate before the bounded initialization solve.
The [opt-in vertical correction](r30-vertical-gravity-flux-candidate.md) now
passes 13 focused tests and six 50-microsecond static/perturbed cases. This
small cable-only result is not the 50-millisecond person trace and has not
replaced its production flux. Coupled/generalized reconstruction and the
bounded initialization solve remain computer work.

23 September: the [coupled vertical operating-point candidate](r30-coupled-vertical-operating-point.md)
now passes instantaneous total-momentum/energy checks and a five-variable
bounded initialization on both 16 and 32 cells. Twenty focused tests pass,
including impossible/asymmetric and immutable-input cases. Both fresh solves
meet all declared hold targets without changing model parameters, anchor or
harness geometry. This is a vertical-only candidate, not default-backend
adoption, elapsed-motion/controller qualification or completion of R30.g4.
An actual 50-microsecond continuation probe completes with DOP853 but refuses
Radau's transverse Jacobian probes, which are outside the candidate's strict
vertical domain. This retained numerical-domain limitation requires a
generalized backend; it is neither physical instability nor a human-only blocker.

## Newest bounded result: finite-receiver transfer and replay

Latest extension: the explicit tilted-input 32-cell 50 ms trace and the
16/32-cell comparison pass all declared gates at 11 saved times. Maximum
cable-tension difference is 0.02028 N. See the
[sampled trace checkpoint](r30-explicit-sampled-trace.md). A separate frozen
29-test focused run covers the sampled postprocessor and integrated caliper
screens; the older 766-test full receipt does not cover those later additions.
The parts grid reproduces its 576 case records byte-for-byte on the main
checkout. The [R12 profile and opt-in stepping benchmark](r12-explicit-trace-runtime.md)
now pass: exact reference replay plus three warm comparison pairs, median
observed speed ratio 1.361 over one event-free 5 ms interval. The faster policy
also passes the 16-cell accumulated 50 ms/startup comparison at 1,897
within-interval times, with an observed integration speed ratio of 1.416.
The 32-cell accumulated comparison also passes at 2,079 within-interval
times, observed speed ratio 1.367. Fourteen focused preflight/observer/audit
tests pass. The faster policy is not promoted to the production solver;
eventful/fault policy gates remain. The next initialization work is explicitly
named [R30.g4.a-e](r30-equilibrium-initialization-next.md).
R40 remains open and computer work is not exhausted.

The actual 8/16-cell states now continue through brake application, motor
unloading, a qualifying observation window and 20 ms of isolated holding.
All 14 [transfer refinement checks](r06-finite-transfer-refinement.md) pass.
This does not retroactively make the earlier stop/settling deadline pass, nor
validate real brakes, sensing or indefinite support. The
[3D replay](r37-finite-receiver-replay.md) displays 203 actual saved frames
from the 8-cell branch, with body frames, strap endpoints and cable geometry.
Desktop and narrow-browser checks are recorded there.

The expanded regression ran 687 tests with unchanged sources: 686 passed and
one hit an elapsed-time budget during a documented host sleep. The exact
unchanged-source replay passes in 12.772 s. This is not labeled an
uninterrupted full-suite pass; see the [regression receipt](r13-support-layout-regression.md).
The subsequent frozen full run **passes all 717 tests** in 780.965 s, with
zero failures/errors/skips. This new pass does not overwrite the older receipts.
The later [explicit-input full regression](r13-support-layout-regression.md)
passes **766 tests** in 1111.642 s with unchanged sources and zero failures,
errors or skips. It includes the 50 ms trace/diagnostic implementation but
predates the later standalone caliper feasibility modules.

The [manufacturer brake audit](r31-brake-catalogue-audit.md) now rejects one
previously plausible torque-only parts combination on carried mass. Catalogue
switching times are mean values, not guaranteed bounds. The next simulation
change is explicit actuator-delay sensitivity, not a claim that the existing
assumed 50 ms ramp represents a purchased brake.
The first [delayed application](r06-delayed-receiver-brake.md) now passes
seven checks at two tolerances plus an independent twelve-test audit. At
1.58 s its reel is locked, but equipment still moves at 1.624 mm/s and the
clutch carries 109.57 N m; the brake carries only 0.088 N m. It is a separate
timing-sensitivity branch, not the already replayed baseline transfer chain.
That delayed branch now also passes unloading, independent state/energy audits,
guarded ideal isolation at 1.76 s and holding to 1.78 s on the 8-cell mesh.
Both unloading files exactly reproduce the fresh-process reference. Its
16-cell chain and full spatial comparison now pass: 14 checks and five tests
over 98 paired samples. Maximum cable-tension difference is 0.02513 N.
The existing 203-frame replay shows the older zero-delay branch; the separate
209-frame [delayed replay](r37-finite-receiver-replay.md) shows the new trace.

The [equipment mass-property audit](r30-equipment-inertia-audit.md) now has
tested component/COM/tensor calculations and necessary envelope screens.
The assumed 40 kg tensor does not fit the illustrative compact envelope;
that envelope is not a selected package. Geometry-consistent inputs and
fresh initialization are tracked as [R30.g1-g5](r30-input-initialization-contract.md).
No measured dimensions or real-hardware qualification have been inferred.
The [component-layout input path](r30-component-layout-inputs.md) accepts
explicit dimensions/tensors and provenance. The
[fresh-state constructor and audit](r30-explicit-initial-state.md) preserve
supplied geometry, pose, current and heat without rebuilding the old fixture.
The later 44-test focused receipt passes; seven instantaneous parameter/pose
probes pass ten checks, including an independent mass/acceleration balance.
These later additions are not included in the earlier 717-test full receipt.
The explicit-input path now passes a [2 ms tilted transient](r30-explicit-short-trajectory.md)
and a [separate-process saved-state restart](r30-explicit-restart.md), with
exact same-schedule full-state equality. Its extension to 5 ms passes temporal
and split checks on both 16 and 32 cells, and a separate
[15-check endpoint spatial audit](r30-explicit-mesh-refinement.md).
The [50 ms sampled transient](r30-explicit-sampled-trace.md) now passes eight
grouped temporal/split, heat, clock and accepted-state geometry checks.
General equilibrium/control, operational-duration motion and full-trace
spatial refinement of this changed-input case remain open.

The [lighter caliper review](r31-light-caliper-screen.md) now has a tested
torque/wear/friction screen and a [combined feasibility grid](r32-combined-caliper-envelope.md).
Of 576 conditional cases, 91 meet the declared necessary conditions; six
configurations pass all six sampled wear/friction cases. They depend on an
explicit 8 kg residual-kit allowance and are not selected or qualified BOMs.
After integration, 28 selected comparison/caliper/drivetrain tests pass in
`work/r30-r32-integrated-selected-v1` with unchanged sources. That is separate
from the earlier 766-test full receipt.

## Detailed history and limits

Latest loaded rotating result: a centered **100 ms** full-stiffness, 160 kg
open-loop motion produces about **0.588 mm** rise. The 16/32-cell dimensional
error and effective temporal-refinement campaign passes all nine gates;
the earlier mixed-coordinate spatial-gate failure is retained, not relabeled.
The off-center outlet's separate explicit continuation now agrees with its
implicit endpoint within 5.47e-11 (the old mixed-unit mesh failure is retained).
The articulated-person/strap join passes a 5 ms full-stiffness supported hold
with 120 kg person plus 40 kg carried mass; this is not supported motion.
A full 0.7 s exact-state rotating rise/stop now passes all 13 gates and nine
tests: 29.946 mm rise, body and payout endpoint speeds below 0.58 mm/s.
It remains motor-supported, not brake-only holding. The separate-person
startup V1 failed a Jacobian-probe-contaminated geometry monitor. V2 corrects
that monitor and passes all 14 gates and 13 tests with exact saved-state parity
to V1. Its independent whole-person spatial/temporal audit also passes.
The separate-person full 0.7 s rise/stop now passes 14 gates and 13 tests:
29.918 mm rise, final person total speed 0.621 mm/s, equipment vertical speed
0.971 mm/s. Its independent full-person 3D trace audit passes five gates and
three tests. This remains motor-supported (about 64.3 A at the endpoint),
not brake-only hold. A full 50 ms finite brake-capacity application from that
endpoint now passes nine gates and 11 tests, preserving the original physical
state and energy reference. Powered motor unloading now passes eight gates;
recomputed final brake reaction is 109.63 N m with negligible gearbox torque.
The nominal guarded-disconnection campaign and the missing-observation refusal
campaign each pass eight gates and 17 tests. Nominally the same state continues
through ideal clutch opening/electrical isolation into a **20 ms brake-only
hold**, not indefinite support or realistic switching qualification.
The prior 5 ms application from the moving startup state passes
its numerical checks but neither arrests the reel nor completes load transfer.
A separate fresh finite-receiver scenario now passes a 5 ms terminal
perturbation screen. It replaces the ideal anchor with three explicit spring/
damper axes and has strict editable/provenance-bearing inputs. Its first
8/16 comparison slightly changed support geometry through the preload builder;
a stricter same-geometry 8/16/32 follow-up now passes: the terminal-speed
difference halves on refinement. The fresh 100 ms controlled startup passes
14 gates and ten tests; the separate physical-motion audit also passes. Its
saved states were continued through the 0.7 s rise/stop: all three settings
pass numerical checks but fail stopping (terminal speed about 8.19 mm/s).
An unchanged-controller 1.5 s exploratory extension also fails, now mainly
because of sideways equipment motion. A fresh four-point support candidate
also fails (2.113 mm/s maximum final speed versus 1.874 mm/s baseline), despite
unchanged aggregate strap stiffness/damping; it is not promoted as a fix.
An explicitly still-moving brake-application probe passes its numerical
checks as a separate branch. Powered unloading then transfers about 109.5 N m
onto the brake at 1.7 s, with negligible motor current and clutch reaction.
The first 12 ms guard window correctly refuses insufficient dwell. A 30 ms
window with unchanged thresholds permits ideal isolation at 1.73 s and a
20 ms brake-only continuation. Independent physical-state decision/energy
replay passes; this is not indefinite support or whole-body qualification. The 8/16-cell
settling comparison passes its numerical gates but confirms the earlier
quietness failure rather than resolving it.
See [stop diagnosis](r24-receiver-stop-diagnosis.md).
This receiver has not yet been qualified through
the lift/stop lifecycle and does not model capture or retention failure.
See [finite receiver](r04-person-compliant-receiver.md).
See [person tracking](r24-person-tracking.md),
[person join](r13-articulated-person-local-flux.md),
[continuous control](r24-rotating-continuous-control.md), and
[loaded windows and limits](r13-rotating-loaded-windows.md).

The expanded support-layout regression ran **665 tests** with one runtime
budget error in a historical clutch-reversal test, no assertion failures and
unchanged sources. It is not a pass; the exact isolated one-test replay passes
in 43.265 s. The isolated 669-test full run has zero failures, errors or skips,
but its source-set receipt fails because one plotting script was added during
the run. All originally recorded hashes are unchanged; the precise difference
is retained separately, not relabeled as a clean frozen-source pass. See
[regression diagnosis](r13-support-layout-regression.md).

The latest passing receiver/control regression has **643 tests**, no failures,
errors or skips, in 1006.08 seconds with unchanged sources
(`work/r13-receiver-control-regression-v1`). It adds receiver inputs/control,
saved-state motion checks and the continuous ideal-anchor lifecycle audit.
The subsequently added gearbox-loss and local-spectrum tests are separate.

The preceding receiver/isolation regression passes **631 tests**, no failures,
errors or skips, in 892.36 seconds with unchanged sources
(`work/r13-receiver-isolation-regression-v1`). It includes the explicit
command-boundary/mode-history checks, rotor-unloading adapter and finite
receiver force/energy/preload tests. The later receiver design-input,
tracking-policy and startup-observation tests are separate from this count.

The preceding person/events regression passes **623 tests**, no failures, errors
or skips, in 733.29 seconds with unchanged sources
(`work/r13-person-events-regression-v1`). It adds accepted-state closure,
person tracking/trace/input tests, coefficient-cache parity and the explicit
friction/event/capacity-ramp continuation tests. The later rotor-unloading
adapter's two tests are separate, not included in this count. This regression
does not close the parent integration or human-safety gates.

The preceding supported-person regression passes **592 tests**, no failures,
errors or skips, in 1175.19 seconds with unchanged sources
(`work/r13-supported-person-regression-v1`). This includes the compiled
person/strap backend and shared exact-lock core, but predates the separate
person tracking controller and explicit friction-phase tests.

The preceding anchored-inventory regression passes **559 tests**, no failures,
errors or skips, in 475.32 seconds with unchanged sources
(`work/r13-anchored-inventory-regression-v1`). The separately tested stable
momentum-arithmetic candidate matches four reference trajectories within
1.55e-13 and passes three tests, but takes longer (7.26–16.14 s versus
6.40–14.66 s). It is retained as an unpromoted diagnostic, not a performance
improvement (`work/r12-stable-operator-v1`).

The [market screen](r31-market-screen-2026-09-16.md) now identifies concrete
gearbox/limiter/brake classes without selecting or purchasing them. An 864-case
necessary-condition sweep passes six tests: 278 combinations meet its assumed
mass/current/torque/tolerance bounds, and none are declared hardware-ready.
Evidence: `work/r31-market-capacity-screen-v1`. The larger gearbox candidate
exceeds the 40 kg carried budget under the screen's explicit 16 kg other-kit
assumption; lower mass is not supplied silently by the model.

Latest additional checks: unchanged compiled mechanics passes the full 0.7 s
motion comparison and a **500-test** source-frozen regression. Explicit input
configurations pass five bounded startup scenarios and four separate tests;
see [compiled mechanics](r12-compiled-mechanics.md) and
[parameterized startup](r30-supported-inputs.md). **R22.b.3 is complete
within its two-cycle, preattached translating boundary**: exact final-state and
full-trajectory equality, four fresh-process checks, all eleven campaign gates.
The historical in-progress paragraphs below retain prior checkpoint context.

A sparse Jacobian candidate now passes dense-state parity at 8–64 cells,
three short event references, source-bound fresh-process restart, a 5 ms
powered mesh/time/solver screen and 24 nonvertical Jacobian stress probes.
See [sparse integration](r12-sparse-integration.md). Full 0.7 s 8/16-cell
motion comparison now passes its bounded vertical gates. The expanded source-frozen
experimental regression now passes **510 tests**, zero failures or skips;
the subsequent directional-drive regression now passes **514 tests** (zero
failures/errors/skips, unchanged sources). The separate historical simulation
suite passes **1,408 tests**, with exact test-ID coverage and unchanged sources.
These suites are separate software checks, not a combined full-system validation.

The subsequent rotating-current regression passes **537 tests**, zero failures,
errors or skips, in 659.59 seconds with unchanged sources
(`work/r13-rotating-current-regression-v1`). It includes the new rotating cable,
current, exact-lock and independent angular-audit tests. Later compiler and
event-locator candidates retain separate tests and are not included in 537.

The directional cable now passes full-stiffness 10 ms transverse disturbances
with both brake-held and connected powered modes, mesh/time/second-solver checks.
The full 25:1 controlled disturbed-cable rise/stop passes all ten gates at
16/32 cells (maximum paired height difference 1.65e-7 m). A fixed-material
moving-attachment adapter also passes dynamic rotation and conservation checks;
rotating material-inventory boundary equations now pass coupled signed-flow
trajectories, and the actual-current rotating join passes ten short powered and
isolated open-port runs. Exact clutch/brake lock integration passes nine short
mesh/solver-refined trajectories and ten focused tests;
short soft-material arrest/capacity transitions and source-bound restart now
also pass. Loaded rotating travel is not yet qualified. An ideal fixed anchor
has been added. Numerical derivative/strain-resolution repairs now let the
full-stiffness runs complete and agree between solvers, but the 1 ms powered
case fails its minimum-rise gate. Longer loaded motion remains open; see
[supported rotating inventory](r13-ideal-supported-inventory.md).
See [rotating cable](r13-carrier-cable-join.md),
[rotating current](r13-carrier-current-join.md),
[directional drive](r13-directional-drive.md),
[moving mount](r13-moving-body-port.md), and [material port](r13-carrier-material-port.md).

## Earlier progress records (superseded where noted above)

16 September work in progress: R22.b.3 joined lifecycle implementation passes
a source-frozen **468-test** regression; the fresh two-cycle physical/restart
campaign is still running and is not yet a pass. See
[joined lifecycle](r22-joined-motion-lifecycle.md). Separately, a directional
cable-flux candidate improves periodic transverse-wave accuracy, but its
finite-amplitude slack mesh gate remains under investigation. See
[directional flux screen](r12-impedance-flux-screen.md). Neither closes R12/R13.

The subsequent source-frozen directional-candidate regression passes **484
tests**, zero failures/errors/skips (`work/r13-directional-regression-v1`).
Directional fixed-endpoint and translating ALE component screens pass their
bounded gates. The nonlinear periodic slack screen still retains a pointwise
monotonicity failure; a separate exact pickup-front oracle passes and explains
why that criterion is not sufficient for discontinuous fields. See
[pickup-front interpretation](r09-pickup-front-oracle.md). A necessary
[drivetrain sizing screen](r32-drivetrain-necessary-bounds.md) also flags that
the 16:1 reference and assumed 120 A clamp are not hardware qualification.
These separately reported sizing/oracle tests are not included in the 484 count.

Latest continuation: **R22.b.2 brake-handover supervisor restart** passes exact
uninterrupted/resumed comparisons, historical nominal parity and fresh-process
restores. Missing disconnect observations correctly produce refusal with the
clutch retained, even after actual modeled motor current becomes negligible.
The source-frozen regression passes **461 tests**, no failures or skips. See
[brake-handover restart report](r22-brake-handover-supervisor-restart.md).
Next is R22.b.3: phase-local origins/history and a fresh joined lifecycle.

Previous continuation: **R22.b.1 startup-supervisor restart** now preserves phase,
preload origin and release-guard dwell. Nominal and insufficient-current physical
runs match uninterrupted execution exactly, including saved decision-boundary
state; fresh Python-process restores also pass. A tuple/list comparison defect
is retained and repaired by separate exact canonical reassessment. Final
experimental regression: **456 passed**, unchanged sources, no failures/skips.
See [startup supervisor report](r22-startup-supervisor-restart.md). Next:
R22.b.2 brake-handover supervisor restart, then R22.b.3 full phase/history join.

Earlier 13 September update: powered-motion boundary restart and short startup
from the actual brake-held endpoint now pass their bounded campaigns. Startup
preloads actual motor/gear state before brake release; an insufficient-current
counterexample correctly retains the brake. The expanded experimental regression
passes 448 tests after the transitive source-manifest audit. See [r22-powered-motion-restart.md](r22-powered-motion-restart.md),
[r24-startup-preload.md](r24-startup-preload.md) and the exact
[remaining execution plan](remaining-execution-2026-09-13.md).

## What now runs

- A three-dimensional variable-material cable/chassis/rigid-person system with
  rotating storage, actual motor current, clutch/brake transitions, compliant
  ideal receiver capture, and explicit mechanical/electrical energy ledgers.
- A separate articulated-person join with editable segment masses, inertias,
  attachments, straps, routed straps, surface contact and passive soft swing
  cones. Input files include pose, commands, parameters and provenance.
- Two lines sharing a chassis/person, one battery and two actual currents,
  four clutch/brake ports, independent ideal receivers and complete restart.
  An eight-run short launch/fault/refinement campaign passes.
- An articulated two-line mechanical/current join, with a one-segment recovery
  test against the rigid-person model. Four-port clutch/brake events now pass
  focused tests. Dual ideal receivers and complete captured-state restart now
  pass focused tests; continuous articulated dual duty remains separate work.

The latest full experimental regression at this update is **428 tests**, with
no failures/errors/skips and unchanged sources. The production suite's earlier
1408-test result is separate evidence; these counts must not be added together
and labeled integrated validation.
The current report is `work/r12-event-scalar-regression-v1/summary.json`.
It includes the reproduced brake-entry scalar defect, its repair and strict
[numerical-policy handoff checks](r12-event-time-scalar.md).
It includes a separate powered-stopping reference and guarded stopped-state
handover implementation. Coupled campaign results are recorded separately in
[powered stopping](r24-powered-stopping.md) and
[motion-to-brake handover](r24-motion-brake-handover.md); unit/regression passes
alone do not establish those physical sequences.
The controlled handover's one-sample dwell overcount is repaired and its v2
coupled campaign passes numerical refinement and exact-observation replay.
Bounded-noise disconnect supervision now also passes a two-timestep physical
campaign by waiting for sufficient actual observations. The inner motor loop
still uses exact state; common-mode false-zero observations remain an explicit
counterexample. See [handover audit](r13-controlled-load-transfer.md) and
[observation boundaries](r23-transfer-observations.md).

A separate first-order material-flux candidate now includes changing stored/free
mass, a translating carrier, optional equivalent-annulus winding and the actual R08
current/compliant-gear network. Both the rigid connection and a subsequent
independent clutch/brake event join pass short balance, half-step and isolation
cases. It has no rotating harness or resolved guide yet. See
[ALE interface boundaries](r13-ale-flux-reel.md) and
[split port gates](r13-flux-split-ports.md).

## Important results, including failures

| Check | Result and boundary |
|---|---|
| Four-cell implicit versus explicit, through 0.5 s | Pass, including capture, modes and energy ledgers; soft EA6000 N, zero gravity |
| Four-cell implicit half timestep, through 0.5 s | Pass; not spatial convergence |
| Sixteen-cell implicit versus explicit, through 0.5 s | **Fail**: generalized q 0.01046, rate 0.3799, event 0.272 ms; both show large transverse growth |
| Sixteen-cell implicit tolerance 1e-9 versus 1e-11 | **Fail**: rate 0.0400, event 22.76 microseconds; low energy error does not establish trajectory convergence |
| Eight versus sixteen cells, through 1 s | **Fail**: 29.34 mm position, 3.382 m/s material rate, 10.85 ms capture-time difference; transport/boundary reformulation remains open |
| Original geometry, through 4 s | Completes but **no quiet hold**; substantial body rotation remains |
| Aligned geometry and constitutive observation, through 4 s | Controller hold at 2.917 s; half-step complete-state comparison and final sampled body-motion criterion pass; elastic-observer ablation has identical physical endpoint |
| Full-weight static reference | 120 kg person + 40 kg carried mass, EA2.5 MN; approximately 88.26 N m brake reaction at provisional 56.09 mm radius |
| Full-weight short release/hold | 100 N m numerical capacity holds; 10 N m slips; under-capacity half-step check passes over 20 ms |
| Rigid twin short launch campaign | Capture/miss/weak receiver/isolation, each refined, passes over 40 ms; EA100 N and zero gravity |
| Articulated twin short launch campaign | All eight corresponding scenario-file-driven runs pass fixed behavior/refinement checks; same short/soft/zero-g limits |
| Unequal-line articulated launch | Complete v2 inputs/restarts; coarse rate refinement fails, next finer pair passes over 40 ms; no spatial qualification |
| Full-weight articulated twin equilibrium | 120 kg person + 40 kg carried, EA2.5 MN, two lines; 44.216 N m static brake reaction per line at assumed geometry |
| Configured rigid input entry point | Exact complete-state and supervisor parity with the old 20 ms baseline; explicit observation convention |
| New flux branch, reel-speed retrieval | **Fail** body-speed criterion: 8.57 mm rise but 0.14457 m/s upward speed at 0.15 s; solver and controller-step refinements pass |
| New flux branch, body-aware retrieval | Pass over 0.3 s: 20.076 mm rise and 0.100291 m/s upward speed, with tighter-solver/half-controller-step agreement; preloaded translating 160 kg load and changed 0.2 s ramp |
| New flux branch, powered stopping | Three settings and full sampled-trajectory comparisons pass through 0.7 s; 29.921 mm rise, final-window peak body speed 0.8845 mm/s and reel speed 3.236 mm/s; motor still supplies holding torque |
| Continuous stop-to-brake handover | Three settings pass using exact saved stop states; baseline clutch release at 0.757682 s, then 20 ms observed brake-only hold; body stays below 0.8 mm/s during transfer and motor unloads to near zero current |

The new powered case is documented in [body-aware retrieval](r24-powered-body-tracking.md).
Powered stopping is separately verified in [the stopping report](r24-powered-stopping.md).
The completed continuation into brake holding is in
[the joined handover report](r24-motion-brake-handover.md). Its original event-
scalar failure is retained; the corrected numerical policy has explicit source
provenance and does not rewrite historical checkpoints.
These cases do not establish startup, full travel, spatial refinement or a
rotating harness. Its 120 A command clamp and component parameters are assumed,
not verified hardware ratings. A separate refreshable-Jacobian candidate passes
a short fixed-command replay with fewer evaluations, but has not established
a material elapsed-time improvement or been adopted for these trajectories.

The original controller observes elastic traction even when viscosity is active.
The saved-frame discrepancy reaches 34.44 N. That input only affects the current
controller's quiet/hold decision, so it does not explain the pre-capture mesh
disagreement. A new configurable entry point explicitly supports total traction
as well. Neither quantity is automatically a calibrated drum load-cell signal.

The geometry investigation is separate from the old spatial gate. At 3.5 s the
original fixture has slow payout but about 1 rad/s chassis rotation. Its initial
100 N cable traction has a roughly 40 N m moment about the supported person
centre. A separately labeled aligned-load-path case is being tested; changed
geometry cannot be used to retrospectively pass the old case. Its four-second
run completes with maximum energy error 9.37e-8 J and controller hold at 2.917 s.
The declared sampled body-motion criterion also passes at the final time.
The same-geometry elastic-observation ablation has now completed: its final
physical state is exactly equal, and both observers enter hold at 2.917 s.
Half-timestep verification also passes. This is not general equivalence
of the two observation conventions.

The full-weight articulated dual reference also passes a 2 ms release/hold
check and half-step comparison. Reducing one numerical brake capacity from
50 to 10 N m produces 1.4825 mm payout and 0.26431 J brake heat; the other line
remains held. Both 50 N m capacities hold the reference. This short component
check is not a stopping-distance, full fall, endurance or hardware rating test.
Evidence: `work/r13-articulated-dual-release-assessment-v1/summary.json` and
`work/r13-full-weight-dual-regression-v1/summary.json`.

## Software work still required

1. R09–R13: resolve the spatial discrepancy and practical stiff integration;
   qualify the chosen guide/termination/storage chain in the continuous model.
2. R14–R18: detailed attachment/contact and failure physics, environment and
   structural compliance beyond ideal point receivers.
3. R19–R21/R26: complete articulated dual-line events, restart, scenario inputs,
   body/harness load sharing, fit and long-duration motion tests.
4. R22–R25: commands and measured-signal models, body-aware hold/performance
   criteria, closed-loop launch/transfer/retrieval/stop over the required range.
5. R27–R29: integrated compound faults, worst-case/uncertainty/endurance and
   full-system numerical qualification. Component passes do not close these.
6. R30–R33: final unified input/uncertainty contract, defensible part feasibility
   and design optimization, and finalized measurement/validation protocol.
7. R37–R39: complete synchronized viewer, solver-backed scenario editor and
   reproducible integrated release.

R34–R36 will require applicable external measurements and held-out validation.
Those data cannot be fabricated, but they are **not yet the only remaining
dependency**. No hardware safety, manufacturability or empirical validity claim
follows from the results above.

## Evidence

See [execution ledger](r-through-r39-execution.md),
[stiff solver investigation](r12-viscous-stiffness-investigation.md),
[full-weight reference](r13-supported-weight-equilibrium.md),
[observation audit](r24-cable-observation-audit.md),
[dual receiver campaign](r26-dual-ideal-receivers.md), and
[articulated twin join](r26-articulated-twin-join.md).
# 23 September: curved equilibrium reference checkpoint

Added an independent elastic curved-cable equilibrium oracle and eight
unmodified-operator diagnostics. The oblique case reproduces the boundary
residual; the strongly curved case reveals that a taut continuum can have
apparently slack coarse cell averages. No general 3D correction has been
adopted. See `docs/r30-curved-cable-equilibrium-oracle.md` for equations,
tests and the next reconstruction requirements. R30.g4/R40 remain open.
