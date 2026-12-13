# N-programme execution ledger

The [project desk](../README.md) sets current priorities. This ledger preserves historical decisions and unresolved checks.

## 23 October: team-build and cash-budget correction

The user clarified that friends provide labour, a CNC machinist is available,
and selected work can be sourced from China. The [team build plan](team-build-plan-2026-10-23.md)
replaces the paid-facility default with one reusable drive module and a passive
contact mockup. USD 2,000 is the recalled whole-project target to investigate;
no priced complete BOM establishes it yet. Prior numerical failures and the
60–120 kg person requirement are unchanged.

## 23 October: physical experiment specification delivered

The [contact/harness fixture plan](contact-fixture-test-plan-2026-10-23.md)
defines the next unoccupied experiment. Fixed rollers and four tension straps
pass the declared separate-body static screen; a feet alternative fails at
60 kg. This is an experiment candidate, not a rated wearable. Static physical
holds precede a 50 mm traverse. The [facility brief](contact-fixture-lab-brief-2026-10-23.md)
is prepared but unsent. No purchase or physical test occurred. Prior N11 and
E04 failures remain open. More full-machine simulation is not the next task.

## 23 October: contact-assisted objective takes priority

The user requests contact-assisted climbing first for 60–120 kg people; no
weight or price ceiling was specified. The [contact-first decision](contact-first-decision-2026-10-23.md)
uses existing E02/E04 dynamics for a bounded geometry and mass comparison.
This is feedback to N02/N11, not completion or renumbering of the N programme.
The 73.135 kg free-suspension candidate is preserved and parked for this first
objective. Reduced pad contact must not be relabelled as feet or a fabricated
support. Consult the new report for actual passes, failed initialization,
numerical failures and physical-contact limits before advancing any old task.

New conversation: start with [the 23 October continuation handoff](continuation-handoff.md)
for exact inputs, source files, reproduction commands, next steps and limits.

Approved 29 September 2026. Stable scope and gates are in
[the roadmap](big-picture-roadmap-2026-09-24.md). No external action is authorized.

## Current integration boundary

### N11-S2 repair candidate (not S2 or S3 completion)

The [execution record](n11-coupled-suspension.md) now includes an explicitly
connected 50 mm hollow replacement frame and a six-branch harness comparison.
This passes nominal coupled static and clearance checks and local floating
mode checks; the original eight-branch and heavier/interference failures are
retained. Equipment is 73.135 kg before detailing the single conditional
core mount, whose nominal demand is about 1.28 kN / 657 Nm. That mount remains
unresolved, not a certified or fabricated connection. 68 selected regression
tests pass. The stiff-decay numerical control does not erase failed release
convergence. The continuous flexible mission is still unimplemented/not run.

### N11-S2 numerical and actual-frame findings; S3 not admitted

The [S1/S2/S3 execution record](n11-coupled-suspension.md) now contains finite
root demands, 84-coordinate floating flexible-support dynamics, independent
inertia/energy controls, nonlinear slack releases and a fail-closed S3 gate.
53 selected tests pass. The actual nonlinear disturbance **cases do not yet
pass** normal/tight velocity convergence, despite exact replay and small
energy residuals. More importantly, the listed old frame bars supply at most
about 9,109 Nm/rad in a generous corner screen, not the assumed 1e6 Nm/rad.
That stiff-root reference is diagnostic, not the current frame validated.
S3 has not been run: stronger explicit load paths and flexible-state runtime
ownership remain computer-side work. No human-only blocker is claimed.

### N11-S1 coupled suspension checkpoint

[The S1/S2/S3 execution record](n11-coupled-suspension.md) now supersedes the
one-pass sensitivity as the current static reference. The 40 and 50 mm
supports have consistent positive-tension equilibria after person motion and
frame bending are solved together, without changing strap rest lengths.
The thin and two braced comparisons fail stated geometry/strain/load gates.
27 selected tests pass. S1 is complete only as a small-strain nominal static
reference; S2 finite interfaces/local motion and S3 continuous mission remain
required. This is not completion of master N11.

### 1 October: lighter tilted suspension and the flexible-support gate

The lighter comparison is recorded in [the new suspension note](n11-light-suspension.md).
96 upper-eye and 288 same-face lower-eye variants failed the nonnegative
wrench solve; 12/81 crossed/staggered candidates passed nominal screens.
The lightest added only 1.75 kg, but reconstructing the actual guide tangent
exposed a 57.2 Nm balance error (`497887b1`). The tangent/COM correction and a
declared one-time preload redesign now restore reduced static balance without
carrier/person supports; the zero-preload slack control is retained
(`d45d55a1`). No moving-guide qualification is inferred.

The thin supports are structurally unsuitable in the linear screen. Thicker
40/50 mm sections reduce nominal displacement to 16.4/8.0 mm, but increase
equipment to 70.8/71.9 kg. The new one-pass deflection sensitivity makes all
eight straps slack at a fixed body pose, demonstrating that flexible support
and harness equilibrium cannot be checked separately. This is not a dynamic
fall prediction. No long mission has been started on that inconsistent
rigid-frame assumption. N11 remains open; the next bounded computer-side
work is N11-S1 coupled static suspension, then N11-S2 interfaces/local motion
and N11-S3 continuous free-body mission. Master N09/N10 physical joins remain
open. There is no human-only blocker and no selected cheap/light build.

### 1 October: current-package suspension prerequisite

`2b6001e6` records a fresh eight-strap/overhead-pickup candidate preserving
the actual person position and all 66.743 kg of existing equipment. The
explicit added tube material and pickup allocation are 9.86882 kg, bringing
equipment to 76.61182 kg. This is a diagnostic load-path candidate, not a
selected affordable/lightweight design. Its static equations require no
carrier/person restraints. Earlier narrow-frame and member-crossing failures
are retained; corrected geometry and 20 separately scoped selected tests pass.

The new source-frozen local equilibrium, pitch, roll and sideways disturbance
pairs pass, with exact saved-state replays (`n11-current-suspension-release-v3`).
These are new 0.2/1.0 s preloaded tests, NOT continuation of the old launch or
completion of N11. The member-only beam screen still predicts 4.36/13.08 mm
deflection under 1x/3x proportional load, and actual joints, deflected clearance
and the physical redirected rope remain unresolved. Local conservative mode
checks do not establish damping or global stability. The next architecture
comparison must address mass and real routing before more long rigid-frame
missions. See [the suspension correction](n11-current-suspension.md).

The independent sampled body review finds only 3.18 mm minimum projection
margin near the rear-side caliper, below the separate maximum static frame
deflection. This is not proof of a particular contact, but it rules out
crediting the rigid-frame nonintersection check as deflected-clearance
qualification. The 76.6 kg candidate is not selected as the final design.

### Approved four-step focus, 30 September evening

The user requests completion and a report after these four steps, not the
entire N11-N18 programme in this segment:

1. Seal the already-running brake checkpoint. The original restricted-air
   normal/tight pair, independent reviews and exact motion/hold replays now
   pass; wrapper reporting fails separately and is retained. The finite-body
   version also passes both complete runs, the full-state temporal
   comparison and exact motion/hold replays (`7167718f`, isolated checkout).
2. Reassess the actual updated whole package, including mass, torque, launch
   inertia and support needs; change unbought candidates only with evidence.
3. Run a continuous reduced mission for that coherent package, including
   equipment and body/harness reactions, explicitly distinguishing supported
   and free motion. A failed mission is a design finding, not completion by
   relabeling an old package trace.
4. Address physical detail that can change those mission conclusions: finite
   clutch engagement, moving air ownership and the required cable model.

Each step gets a separate evidence-backed checkpoint. No numerical gate is
relaxed and no physical testing or supplier contact is authorized. The local
fine-cable method investigation is parked after failed bounded alternatives;
another tolerance-only retry is not the next action.

Step 1 is sealed at its stated supported-bench scope. Both the original
ambient-body and new finite-body restricted-air cycles complete 16.84 s,
+0.400615 m lowering, motor stop, brake takeover, electrical isolation and
0.7 s hold. Both normal/tighter pairs and exact motion/hold replays pass.
The original wrapper reporting failure remains retained; the finite-body
wrapper is corrected and passes its physical and reporting checks.

The finite-body checkpoint is `7167718f` in
`C:/Users/nikak/.codex/worktrees/n10-finite-caliper-bodies/ODM`, built on
runtime `8877c1c1` and replay `57f9f6f6`. Its 24 temporal comparisons include
all 60 bank states and controller memory. Normal/tight runs take 2504.300 /
3473.518 s excluding setup; they are not an isolated speed benchmark.
After sealing the main package missions at `4dfd13d8`, the finite-body runtime
and its evidence were promoted to main in `61487efd` and `ee472e98`. The
producing checkout paths and hashes in historical receipts are preserved;
they are not relabelled as freshly generated main trajectories. There is no
endurance, complete wearable or hardware qualification.

Fresh post-promotion selected regressions pass: 85 mission tests and 30
bank/integration tests, each with unchanged sources and no failures. See
`work/n10-post-promotion-mission-tests-v1` and
`work/n10-post-promotion-bank-tests-v1`. These do not complete N16 acceptance
or join the fixed-housing pneumatic cycle to the free-body mission.

Step 2 retains the 66.743 kg incomplete package as a diagnostic candidate,
not a cheap/light final design. Its initial body review found battery/torso
overlap. Checkpoint `8f16f4c4` relocates only that battery and preserves all
mass, person geometry and straps, with 0.04 m minimum static box projection
clearance. The two earlier suffixes were stopped with explicit receipts.
The corrected source-bound launch passes. Step 3's supported suffix completes
0.495549 m rise and a full isolated hold. Its free branch intersects the body
proxy within 0.10 s of guide release; tighter/half-step replay reproduces the
counterexample. Checkpoint `fb8d66fa` retains that failure and the actual
438 N lateral / 608 Nm carrier-restraint reactions hidden by the guides.
Finite engagement/air/route joins remain step 4, not silently credited by
this sealed-air one-cell diagnostic. Suspension/contact is the immediate
computer-side gate. See [the four-step report](n10-four-step-report.md).

The current reduced package is now sealed in
`work/n10-current-package-seal-v1/summary.json`: nine checks pass, including
the complete supported tighter suffix and exact motion/hold replays. Both
supported runs finish at 35.18 s with 0.495549 m rise. The free-body rejection
is explicitly retained; this seal does not complete the physical joins.

The [seal-temperature audit](n10-seal-temperature-boundary.md) finds no usable
assembly-specific cold-transient rating in the checked public information.
Bulk-body heat storage does not identify the local seal's temperature or
establish that the cold exhaust transient is acceptable.

N09's isolated cost investigation (`0289a306`, `7877326f`, `c0c11205`) finds
an exact constrained structured-mass response with about 1.6x warmed operation
speedup, but repeated Newton failures still dominate the stalled 196-cell
case. The smaller derivative-step hypothesis is not supported by the initial
directional checks. These are diagnostic checkpoints, not another qualified
motion or an N09 completion. The main simulation's physical sources are
unchanged by that isolated work.

### Earlier checkpoint sequence

The paragraphs below preserve the evolving evidence at its named snapshots;
an earlier "next" or "running" statement is historical when superseded by
the current integration boundary above.

Latest N10 arming evidence: restricted air at the existing service timing
fails the actual two-caliper release guard at 1.2 s (254.015 kPa gauge versus
586.054 kPa required; 105.586 Nm capacity still applied). The energy/current
prefix checks pass, not the full mission. A separate paired 3 s charge / 3 s
release component screen reaches readiness at about 4.43 s but peaks at
401.461 K chamber gas and fails the conservative thermal screen. A 10x smaller
caliper inlet plus a 3 s charge / 10 s release wait now passes paired component
readiness/temperature/numerical gates in its exact invariant subspace, agrees
with the completed full-state baseline, and reaches readiness at about 10.34 s.
It remains a conditional component candidate, not a complete service cycle;
the tighter unreduced timeout and old timing failure remain retained.
See [arming decision and uncertainty](n10-arming-decision.md).

The ideal one-way inlet assumption now has an explicit
[real-part/topology audit](n10-inlet-topology-decision.md). A bidirectional
alternative passes the paired component arming screen and separate reverse-
transfer conservation/entropy tests. Its common-runtime join is tested; the
first full fresh mission is currently running, not yet qualified.
Real small check valves cannot be credited as lossless, leak-free substitutes.

The first longer common run reaches 11.946420 s and its 1800 s runtime
ceiling before the 13 s motion authorization; no full-cycle pass. Its small
pre-motion creep is 0.10746 mm, maximum sampled energy residual 7.22e-9 J,
and sampled vessel temperatures remain inside their declared range. The
fresh bidirectional common join now has 32 passing selected checks, including
a real reverse-flow/brake-event transient and restart. The next +0.4 m
line-payout mission uses an explicitly duration-scaled 5400 s budget and
sampled release-pressure persistence; no accuracy gate is relaxed.

During that source-frozen mission, a reporting-schema mismatch was found:
actual brake capacity is scalar, not the pair assumed by the new persistence
checker. A separate immutable-input reviewer now passes five real-observation
and failure-mutation tests. It will assess the saved physical receipt without
overwriting it; the frozen wrapper's final reporting failure remains distinct
from the physical solve. Eight replay-contract tests also pass after preserving
saved Jacobian settings and verifying explicit wrapper-source extensions.
See [the arming audit](n10-arming-decision.md).

The [whole-package rescreen](n10-launch-mass-rescreen-audit.md) exposes a real
60-degree one-line gearbox conflict for the current 66.743 kg inventory and
120 kg person. It also withdraws the old N02/N03 additive launch-energy
"necessary bound": an exact slack-flight counterexample proves that combining
initial kinetic and later potential peaks can falsely reject a candidate.
No current-package launch feasibility is inferred from that correction.
An additional [KEB output-brake comparator](n10-electromagnetic-brake-comparator.md)
adds primary-source mass/inertia feedback to the earlier electrical comparison;
none of its three checked N-family sizes provides a mass reduction. It is
parked, with no new integration branch or selected replacement.

N09 and N10 are active; N11–N18 are not complete. N01–N08 have the scoped checkpoints
described below, including reduced rather than final distributed missions.
Historical package masses and passes below belong to their named snapshots.

The explicit air-inventory candidate now replaces the old 1 kg allocation
with actual bare tank/buffer/regulator masses and regenerated initial gas.
Its snapshot is 58.75978 kg (+3.54530 kg), still excluding a complete finite
clutch and fittings/valves/mounts. Nine focused inventory/bank-input checks
pass. N04 rejects this initial-gas snapshot until variable-mass ownership is
joined; old trajectories are not retroactively qualified by a new inventory.
See [explicit air inventory](n10-explicit-air-inventory.md).

Adding both catalogue tooth-clutch comparators while retaining the old support
allowances gives a **66.74300 kg incomplete inventory**. The first placement
collides with both belt guards. The revised static proposal clears those
equipment envelopes with 113 mm upstream relocation and an unresolved 44 mm
connecting span per side. Eight selected geometry checks pass. No rotating
inertia, finite engagement or load path has yet been promoted to the runtime;
see [combined clutch layout](n10-disconnect-package-layout.md).

Finite tank/manifold wall heat storage is now joined to the existing bank,
shared energy accounting and strict restart; 20 selected checks pass. The
full-cycle adiabatic pair still fails gas temperature despite passing numerical
and release-pressure checks. Further thermal candidates encounter runtime
ceilings, so the active thermal question is narrowed to closed-inlet charging
and regulator failure, not falsely credited as a full brake cycle. See
[finite-wall decision and retained failures](n10-finite-wall-charging.md).

The last dynamically tested swivel snapshot is **55.21448 kg of provisional equipment**, with
120 kg person, one active line and the other stowed. Its supported equilibrium
and local conservative stability pass. The 20 ms disturbed yaw pair now passes
temporal, heat/energy and declared force-output checks. The upright one-line pose requires **805.452 N m external support
moment**, so it is not a free-suspended equilibrium. Joint/keeper completion,
slack/re-tension, longer motion and the launch-to-retrieval join remain open.
Nine off-axis static states retain groove-only contact: tested poses through
+/-45 degrees are brake-admissible; +/-60 degrees need 151.265 N m and exceed
the 145 N m provisional limit. These are separate static solves, not motion.
The earlier alternative-method failures remain; the existing adaptive solver
with explicit output-scale error units completes the pair in 406.696 s.
**N09 restart/longer motion and N10 independent integration remain active**;
neither short held-state motion nor component reference tests close them.
No human-only blocker has been reached.

Latest N09 cost decision: three 196-cell disturbed runs complete, but the
first adjacent temporal pair misses the internal-node velocity gate
(0.00532478 versus 0.005 m/s). The tighter pair passes. A saved-data-only
100-to-196 engineering comparison is within its limits, but is not qualified
through that failed temporal ladder. One further 3e-8 run fails its 1200 s
interval budget before any interval is accepted. Tolerance-only retries and
mesh doubling for this fixture are now parked, not passed; representation/
cost review is required. See [fine decision](n09-fine-initialization-decision.md).

The supported four-caliper bank now joins the common circuit, physical brake
capacity, event roots, pressure stops, heat/mass accounting and exact restart.
The stowed side's calipers never add active-disc torque. A 52-test runtime
checkpoint and a later 44-test service-adapter checkpoint pass with unchanged
sources. A custom pressure-bound restart bug was found and repaired with
non-default-value coverage. The normal full bank service run passes: 0.400605 m
over 5.02 s, including the full isolated hold. Its fresh-process hold replay
matches the complete final state exactly. The tighter time run and all 25
temporal comparison checks pass, including every bank state, pressure path,
event/phase clock and controller memory. The actual-state -0.400294 m return
pair also passes, completing at 10.05 s without refilling or resetting stores.
Its 25-check temporal comparison and exact full-state hold replay pass.
Free-moving gas/bank mechanics and the complete
inventory remain open. See [bank integration](n10-caliper-bank-integration.md).

Latest protection update: optional relief is now part of that same owned
bank (31 selected regression tests pass). The actual closed-inlet held-load
regulator-failure pair rejects both the unprotected 50 mL design and its
nominal 16 mm2 / 5 ms relief variant. The fault changes only the regulator
flag after a fresh healthy charging prefix; stores are not reset. A physical
buffer-volume change is being tested, with pressure, numerical agreement and
hardware suitability kept separate. The current adiabatic charging model
also exceeds the catalogue medium-temperature limit of the buffer comparators.
See [buffer decision](n10-relief-buffer-decision.md); no complete protection
or vessel/hardware qualification is claimed.

30 September actuator/air update: the old unregulated supply does **not** meet
the catalogue release pressure during the three numerically passing cycles.
A finite regulated supported reference keeps four independent calipers above
release pressure over three cycles, but one blocked exhaust fails to reapply
its brake and regulator fail-open reaches the pressure limit at 0.409104 s.
A retrospective inlet audit found that the old relief study checked only
chambers. The slow and small relief cases also fail the inlet limit; the
corrected all-pressure-event reference keeps only its nominal case below
the limit. The subsequent actual closed-inlet common-runtime case fails
even with nominal relief, as described above. Undersized and stuck-closed
cases remain failed. No actual
relief product, complete pneumatic package, mass budget or redundancy is yet
qualified. See [air-supply review](n10-air-supply-design-review.md).

The sealed single-piston mechanics are now joined to the common runtime's
mass/load, mode selection, constraint impulses, energy and restart. Thirty-eight
new/legacy tests pass. The source-verified accepted 20 ms physical pair plus
actual midpoint replay passes; the serialization failure and separate repeat
timeout remain retained. Independent two-caliper jam mechanics also pass, but
that multi-caliper assembly and the regulated supply are not yet one free-body
mission. Exhaust recoil is too large under the broad bounds to silently omit.
See [moving-actuator contract](n10-moving-actuator-contract.md).

The independent sealed bank has since joined all one-to-four piston reaction
paths in common mass, energy, mode selection and impulses. Forty-seven
selected regression tests pass. The 2 ms four-piston free-body time pair,
in-process replay and fresh-process exact full-state replay pass; the earlier
fresh-process runtime failure remains recorded. Gas is sealed and disc
friction is zero in this trajectory witness. An independent translating
open-mass flux reference now checks recoil and inertial-frame exports, but
rotating/separated gas stores, piping and common moving through-flow remain
open. See [gas-port boundary](n10-moving-gas-port.md).

N09's 100-cell normal trajectory completes, while its first tight attempt
times out. Its saved normal yaw-rate discrepancy versus 52 cells is 0.006305
rad/s, compared with the unchanged 0.005 gate; this diagnostic is not a pass.
The cost-reviewed tight retry completes in 794.46 s: time refinement passes,
but the 52-to-100 spatial yaw-rate error remains 0.006306 rad/s, above 0.005.
The disabled actuator path preserves the old cable RHS in explicit parity
checks. Accuracy/energy/force gates remain unchanged. N09 is not closed.

Latest N10 checkpoint: revised 0.4 m healthy and full-battery descents both
pass paired temporal qualification. The actual continuous retrieval from
4.0 to 8.0 s now also passes refinement and an exact fresh-process hold replay.
Adaptive worn-brake and half-capacity hot-brake pairs pass; the delayed worn
hold has an exact replay. The open/hot-dump pairs agree on terminal overvoltage
at 1.2674 s, which remains a mission failure. One surviving 4-ohm dump branch
passes a conditional full-battery service pair, not full independent redundancy.
An attempted third cycle is inhibited by residual output-gear motion; both
passive waiting and zero-terminal-voltage motor damping fail the declared
two-second readiness window. A coast reference agrees with the full plant,
so these are not repaired by resetting rotor speed. Zero/double gearbox-loss
estimates both fail motor-stop tracking. A sampled integral controller with
actual reflected-inertia feedforward now passes the full descent temporal
pair and an exact fresh-process physical/controller-memory motion replay.
Continuous retrieval, the third consecutive cycle and true plant-loss endpoint
descents now pass refined comparisons. Both loss-bound retrieval pairs also
pass, completing the declared two-direction endpoint screen. No new
synchronization hardware is selected for the normal cycle. The
earlier integral attempt that omitted rotor inertia failed stopping and stays
retained. N09's explicit-remainder and fixed-step implicit candidates fail;
the existing adaptive solver's accepted 20 ms heat-audited pair also passes
the declared force comparison and a 0.2 s continuation with exact restart.
Static 16/28/52-cell comparisons pass. Localized, equivalence-checked Newton
probes now complete the 52-cell temporal pair, but both dynamic spatial pairs
fail the unchanged guide-yaw-rate gate. Conservative modes explain only part
of the discrepancy; see [spatial diagnosis](n09-swivel-spatial-diagnosis.md).
Moving spatial qualification remains open. A small output synchronizing brake
passes an independent new-design reference; it is an unselected fallback,
not a silently added physical component or a common-runtime qualification.
A no-new-part comparator also passes independently: retain the existing clutch
for 0.5 s after electrical isolation before opening. Shorter 0.1/0.3 s holds
fail; this is not yet joined into the common service runtime.
A separately owned mounted-piston mechanics reference now passes energy,
momentum, time and restart checks with a sealed gas chamber and moving housing.
It is not yet the operating pneumatic/brake or common-device join.
The catalogue-pressure audit also finds all three PI cycles below the stated
full-release pressure. Their numerical passes do not establish actual caliper
release. Finite regulated-air sizing exposes a mass/consumption tradeoff and
the unresolved meaning of the drawing's air-volume value; see
[supply review](n10-air-supply-design-review.md). No 1 kg supply/endurance claim.
See [continuous cycles](n10-continuous-cycle-contract.md) and
[integrated scenarios](n10-integrated-scenario-protocol.md). N10 is not complete.
Both the 20 ms and 100 ms assumed inverter-loss-
to-brake-trip pairs now agree numerically (four runs, 1,134.611 s). The 100 ms
case fails the 0.15 m drop bound; both retain undamped post-lock oscillation.
Neither a held drum nor numerical agreement establishes a settled payload or
a real interlock. The revised healthy descent also has an exact fresh-process
3.30-to-4.00 s isolated-tail restart (138.485 s).

N10A now has an opt-in common-runtime shaft/traverse loss join, separate heat
owners and exact restart. Twenty-nine focused checks pass in the source-bound
`work/n10-drive-loss-tests-v1` receipt, including reduced stiff-interval time
refinement. This does not close N10: backlash, thermal and actuator/fault joins
follow [the N10 checkpoints](n10-common-runtime-checkpoints.md).
N10B adds optional non-adhesive backlash consistently to mesh forces, stored
energy, losses, selection and restart. Twenty-four focused checks pass in
`work/n10-backlash-tests-v1`, including both engagement directions and a full
flank reversal. Thermal and actuator/fault integration remain next.
N10C now has nine thermal stores and signed cooling, retained across restart
without duplicate energy accounting. Thirty-two focused tests pass in
`work/n10-thermal-tests-v1`. Thermal limits and actuator feedback are not yet
applied; temperature values still use provisional capacities/conductances.
N10D.1 now applies temperature to requested current and actual clutch/brake
capacity, including static selection and dense-output capacity-loss events.
Thirty-seven focused checks pass in `work/n10-feedback-tests-v1`. Physical
actuator delays, wear and fault plumbing remain open; temperature thresholds
are explicit sensitivity inputs, not measured or manufacturer ratings.
N10D.2a adds a separately tested finite-air/piston/pad reference and six fault
scenarios. It is not yet the shared cable runtime. Fresh manufacturer evidence
also excludes treating the selected PFS calipers as continuous service brakes;
see [the actuation audit](n10-pneumatic-brake-audit.md). Routine service stopping
must use the motor/regen/dump path or a separately qualified service brake.
N10D.2b joins the pneumatic states and pressure-derived brake torque to the
common runtime under an enforced fixed-housing boundary. Forty-six focused
checks pass in `work/n10-pneumatic-join-tests-v1`, including exact restart and
released motion versus pressure-free holding. Continuous phase/event handling,
valve delay/pilot power, wear and moving-carrier coupling remain open.
N10D.2c now has corrected continuous supported pressure/brake/payload traces.
Capacity activation and physical derivative scales are repaired; 56 focused
checks pass. Normal and blocked-exhaust cases both pass paired temporal checks
under the declared dense-v1 protocol, preserving raw discontinuous-root force
diagnostics. The blocked exhaust produces continued descent (2.968 m/s at
0.35 s), not a safe-stop pass. See [the scoped bench report](n10-supported-pneumatic-bench.md).
Finite valve response/pilot-power coupling is next; N10 overall stays open.
N10D.2d now joins that reduced valve response and actual bus consumption.
Seventy-two selected checks pass; normal and blocked continuous cases each pass
paired dense-v1 checks. Valve lag adds a genuine extra slip/recapture episode;
blocked exhaust still fails to stop the load. See [the valve contract/results](n10-valve-integration-contract.md).
Full/depleted battery protection events are the next electrical correction;
wear, service duty, other electrical faults and moving housing remain open.
N10D.2e now localizes full/depleted battery events and latches physical battery
disconnection. Fifty-one selected checks pass, including independent RC timing,
actual rotor regeneration after trips and legacy electrical regressions. Bus
voltage can still rise after BMS opening. [Dump switching/faults](n10-dump-switching-contract.md)
are next; these are still reduced integration checkpoints, not completion of N10.
N10D.2f.1 now owns hysteretic dump switching and physical open/shorted-switch
fault paths. Forty-nine selected checks pass, including independent RC decay,
rotor-driven on/off events, retained overvoltage terminal states and restart.
The 80 V test stop is a reference model-domain limit, not a bought-controller
rating. Diode behavior after inverter-control power loss, dump thermal trips,
wear and service-duty integration remain open.
N10D.2f.2 now distinguishes powered zero command, passive diode conduction
after inverter-control loss, and isolated-phase snubber behavior. Forty-one
selected checks pass in `work/n10-inverter-join-tests-v1` (94.406 s, sources
unchanged). Actual rotor regeneration can charge the bus with gate power lost;
the bridge blocks once current extinguishes unless back-EMF triggers conduction.
See [the inverter contract](n10-inverter-loss-contract.md). Dump thermal trips
are next; these reduced witnesses still do not close N10 or qualify a VESC.
N10D.2f.3 now joins dump thermal trip/recovery to the actual electrical sink.
Forty-six selected checks pass in `work/n10-dump-thermal-tests-v1` (103.440 s,
sources unchanged). Regeneration can reach the terminal bus limit after a
thermal trip; a shorted switch ignores the controller's attempt to turn off.
See [the thermal fault contract](n10-dump-thermal-contract.md). Frozen-wear
brake cases and useful service/duty missions remain next, with N09 still open.
N10D.2g now maps the source-pinned nominal wear table into a local pneumatic
spring/pad equilibrium rather than a fixed brake torque. Forty selected checks
pass in `work/n10-worn-brake-tests-v1` (78.794 s, sources unchanged). New,
partially worn and exhausted pads have different actual hold/slip/heat outcomes.
This is fixed-wear force matching, not a wear-rate or real travel-geometry fit;
see [the worn-brake contract](n10-worn-brake-contract.md). Next is the continuous
[service-motion bench](n10-service-bench-contract.md), not N10 completion.
N10E.1 exploratory service runs now demonstrate actual preload/release,
movement, motor stopping and (compiled run) brake transfer/isolation. They are
**not accepted missions**: the initial controller settles 16 mm short, and both
backends hit their runtime review budgets. The unchanged physical trajectories
agree closely over their shared interval. The tail bottleneck is repeated
pneumatic Jacobian evaluation near ambient pressure, not heat quadrature or
observed loss of holding. Controller compensation and pressure-resolved
derivatives are the next bounded corrections; failed traces remain retained.
N10E.1a repairs that derivative resolution without changing the flow law or
conservation gates. Thirty-eight selected checks pass. At the retained physical
hold state, the same 2 ms interval takes 0.155 s instead of 15.855 s at equal
integration tolerance, with matching mechanical endpoints; refined comparison
also passes. An earlier equality-boundary regression remains recorded, not
hidden. [Derivative report](n10-pressure-derivative-contract.md). Corrected
full service motion and its temporal/restart checks are next; N10 stays open.
N10E.1b adds actual motor-stop inhibition, corrected loss compensation,
301-point physical-time observations and phase checkpoints. The first corrected
run reaches 2.86 s with stop/transfer/position gates satisfied, but fails ledger
quadrature and is retained as incomplete. The cause is floating-point
cancellation in the near-equal-pressure nozzle expression. An algebraically
equivalent stable expression passes independent 80-digit checks and the failed
local interval, without changed physics or gates. Forty-five selected tests
pass in `work/n10-nozzle-precision-tests-v1` (71.505 s, unchanged sources).
Fresh full normal/refined missions and executable phase-restart qualification
are ongoing; the new comparison/restart tools alone are not evidence of a pass.
The subsequent stable-expression retrieve/descend cases both stop at 2.89 s
on the integration evaluation budget, despite passed motor-stop/position/
isolated-hold checks over their accepted prefixes. The refined retrieval
also hits its 600 s case budget before isolation. A smaller Newton equality
window passes a 10 ms diagnostic but fails normal-tolerance ledger quadrature
over the remaining tail (117.133 s); the refined tail completes in 132.511 s.
That candidate is not adopted as a complete fix. The next bounded change is
the explicitly provisional [viscous restriction model](n10-low-flow-restriction-contract.md),
not another pressure threshold. Four analytical composite-law tests pass;
common-runtime joining and complete mission qualification remain to do.
Actual-state release/holding/isolation guard helpers and a full isolated-tail
restart check are prepared, not yet qualified as part of a successful mission.
The explicit viscous restriction option now passes a paired new-model seeded
hold through 5 s, with about 8.1e-9 maximum velocity disagreement and less
than 1.4e-9 J cumulative energy discrepancy. A subsequently added near-closed
area stress test found an arithmetic defect; that failure is retained and
the conductance-form repair passes its high-precision edge cases. Forty-two
selected tests now pass. Release and pre-unload holding guards are integrated;
source-frozen full retrieve/descend pairs and saved parameter-sensitivity
evidence are underway. Neither this hold nor the selected tests close N10.

The guarded retrieval completes 3 s with all 301 samples and single-run
gates passing. Two independent fresh processes load ten phase checkpoints
and exactly reproduce the complete isolated tail's final state. The tighter
retrieval and descent pair remain underway. The no-release fault pair passes
its distinct response/time-comparison gates; nominal retrieval remains false
for that inhibited case. [Service evidence](n10-service-bench-contract.md).
The new [catalogue disconnect screen](n10-disconnect-hardware-screen.md)
rejects three drop-in comparators against the old mass/inertia/speed/torque
allocations; seven focused tests pass. This is a real package uncertainty,
not permission to continue treating the ideal disconnect as qualified.

Both nominal retrieve/descend pairs and both fresh-process phase/held-tail
restart checks pass at the supported service scope. No-release and slow-
release fault pairs also pass their separate inhibition responses; the blocked
exhaust pair now also passes its retained-motor-support response and refinement.
A combined inverter/pilot loss exposed a
connected-battery diode-event closure defect, reproduced by a new small test.
The pilot-only case completes but leaves elastic payload oscillation despite
locked drum; an independent closed-form check reproduces it. Details and the
minimal numerical repair are in [the diode investigation](n10-diode-event-investigation.md).
The diode event now captures its own branch sign instead of a subsequently
overwritten battery-loop variable. The 149 tests in 39 selected N10 modules pass, with no
skips and unchanged sources, in `work/n10-all-selected-tests-v1` (266.532 s).
This is the selected N10 suite, not a whole-project regression. A fresh-prefix
four-case power-loss campaign is checking the repaired integrated response.
These results do not close physical clutch choice, fault duty, moving housing,
N09 dynamics, N10 as a whole, or the later integration/release milestones.

The fresh combined-loss pair now completes and passes temporal comparison:
maximum downward displacement after loss 46.49 mm, observed peak payload speed
0.6015 m/s, drum recapture at 0.959874 s, and 42.21 J added brake heat. The
payload is still oscillating at 1.3 s; this is **not a settled-stop result**.
All four power-state pairs are now sealed (eight runs, 1,932.705 s total):
inverter-only loss descends 0.70758 m and is still moving at 2.29826 m/s,
violating the provisional 0.15 m fault-descent screen. See
[the campaign and required interlock](n10-power-loss-campaign.md).
The nominal slow descent consumes
379.85 J of chemical energy and generates zero dump heat, so E.2d needs a
genuinely regenerative profile. Its prospective 0.4 m / 1.5 s motion is defined
in [the integrated protocol](n10-integrated-scenario-protocol.md), with eight
scenario-selection/timing tests passing; no such trajectory is yet credited.
Its first full attempt regenerates but fails the motor-stop speed guard at
2.3 s. The original stopping limits remain, brake vent is inhibited, and an
exact-state settling suffix is running before another full attempt. This is
not an N10 completion or a newly discovered external-only dependency.

## N01 — mission and acceptance contract

The machine-readable contract is `simulation/configs/n-programme-v1.json`.
It declares 14 scenario families, the fixed motor/120 kg constraints, provisional
design ranges, 60/90/120 kg probes, prospective output-error budgets, engineering
limits, runtime review budgets, seven explicitly scoped reusable capabilities
and commands, and unsupported external claims. The R/N mapping is extracted
from the approved plan and checked for all R01–R40 obligations.

The new `N-output-v1` protocol does not replace older stricter cable-node or
scenario limits. Force error has a 2 N absolute plus 0.5% relative budget;
position 2 mm, velocity 5 mm/s, attitude 0.005 rad, current 0.2 A, temperature
0.5 K, event time 0.1 ms. Energy uses 1e-6 J absolute plus 1e-5 of a declared
physical energy/work scale (not numerical defect compensation). These are
prospective computational engineering criteria, not physical safety margins.
The long-duty case means 16 m initially deployed and 8 m retrieval, not an
undeclared 16 m vertical ascent. Free-suspended and wall-supported cases differ.

N01 evidence is recorded under `work/n01-contract-v1` and `work/n01-tests-v1`.
No physical trajectory is newly qualified by a contract audit.

N01 completed at `d9c4b47`: eight focused contract checks pass; this is not
physical qualification. The C04 command's missing `--spec` was found and fixed
during N02; the corrected command reproduces the original 576-case screen.

## N02 — conditional architecture decision

[Full report](n02-whole-device-screen.md). The latest 864-case screen has zero
all-target survivors and 38 passing all stated bounds except the provisional
40 kg goal. The 648-case stress envelope retains failures. Direct winding is
the conditional N03 reference because it avoids the traction-tail changeover;
its current 43.137 kg allocation explicitly misses that target. The physical
load requirement and motor remain unchanged. Thirty-seven focused tests pass.
The early omitted-storage-inertia result is retained as superseded, not a pass.

N02 checkpoint: `500a9d1`.

## N03 — conditional package checkpoint

[Package report](n03-provisional-package.md). The explicit reference currently
weighs 45.854 kg and has a bulky 0.726 x 0.800 x 0.570 m proxy envelope. Mass
ownership and nominal overlaps are audited; no compact/cheap hardware claim.
Updated projectile/drum/launcher mass invalidates the old 15 m/s launch screen;
a distinct 13 m/s candidate passes necessary bounds except mass. Physical launch
force history, exact mechanical interfaces, level winding and pricing remain
unqualified and must not be manufactured from assumptions.

The V4 correction closes the computable inertia-bounding gap but finds another
launch failure: exact drum inertia plus the conservative output-interface bound
needs 617.099 J at 13 m/s, exceeding the assumed 500 J. The optimistic zero-
interface case needs 441.667 J. V3's 421 J screen is superseded. Geometry edits
now rederive shell/flange/disc properties and stale derived inputs are rejected.
The conditional model can enter N04/N05 supported retrieval; it cannot receive
launch or manufactured-package acceptance. The N06 launch design gate is open.
Thirty-six focused tests pass at this bounded-package checkpoint.

## N04 — owned runtime and parameter adapter

[Report](n04-owned-runtime.md). The package now feeds one active-line common-
stage variational mechanics/current model with the other line physically stowed.
Full tensors, frame transforms and separate mass/energy ownership are checked.
The 165.854 kg total includes the 120 kg person. Restart is source/configuration
bound. V2's five probes pass energy, time/ref-formula comparison and restart
checks with 45 focused tests. V3 adds strict input/topology/provenance rejection.
V3 reran all five cases and 46 focused tests successfully in 56.84 s (including
48.13 s first compilation); source hashes stayed unchanged during each case.
These millisecond probes are not useful-motion or launch acceptance.

Compiled execution is the main path, uncompiled formulas the oracle. Its
explicit-step cost triggers a method comparison before N05's longer motion;
another unbounded tiny-step campaign is not the plan.

## N05 — supported useful motion, reduced checkpoint complete

[Working report](n05-supported-motion.md). The common-state model now has an
explicit guided vertical equilibrium and a stiff interval adapter checked
against its small-step oracle. The carrier-feedback controller exposed a real
oscillation/battery-trip counterexample; spool-coordinate damping corrects the
nominal path. V2 completed about 0.506 m movement and brake transfer but missed
the ten-second hold gate by 0.02 s. That failure is retained; the next run has a
16 s horizon. The failed-preload case correctly inhibits movement. Weak-brake
qualification and source-frozen refinement/restart/replay checks remain active.

V3 and its finer run now pass the full 16 s mission, including 10.38 s of
brake-only hold. Peak accepted-step/midpoint current is 48.644704 A. Weak-brake
V2 completes as an expected unsafe descent, not a safe design pass. Both
fresh-process resumes match the baseline final state exactly. The six-category
seal in `work/n05-seal-v1` passes; 36 interval and seven additional focused tests
pass. Actual-state replay geometry and displayed values were browser-checked.
The earlier failures above remain in the repository. See the report for scope.

## N06 — same-store launch/payout/capture, reduced checkpoint complete

[Report](n06-launch-capture.md). Seven scenario outcomes and a finer nominal run
pass, alongside 61 focused physics/runtime tests and four geometry tests. Both
fresh-process continuations reproduce final state exactly. The finite-stroke
launch, recoil, drag, payout, keeper, receiver failure and end buffer share N04's
physical state; no cable-store swap or energy reset. The final 5 ms brake command
clock is independent of solver retries. Nominal final excess material is 2.204 m;
the replay explicitly says its slack curve is unresolved. The 500 J actuation
profile is conditional, not a verified 1.5 kg launcher. Peak tension is about
3.82 kN; real component ratings and detailed cable fidelity remain open.

`work/n06-seal-v2` passes; the source-frozen campaign took 206.16 s. Earlier
diagnostic failures and the immediate-engagement overload fix are retained.
The final seven-case actual-state replay is `work/n06-replay-v3/replay.html`.

## N07 — continuous reduced single-line mission, checkpoint complete

[Report](n07-continuous-mission.md). One recorded clock now runs from before
launch through capture, approximately 2.204 m slack recovery, actual weight
transfer, 0.496 m rise, stop, guarded isolation and 10.5 s brake-only hold.
The first full run failed the hold-speed gate; a sustained low-motion handover
guard fixes the controller without changing that acceptance limit. Peak hold
speed is now 0.0002204 m/s, peak current 48.8295 A. The failed run is retained.

`work/n07-seal-v3` passes: 84 focused tests, event/output refinement, two exact
fresh-process restarts and missed-capture loading inhibition. Baseline and
refined suffix wall times are 634.14 and 995.28 s including compilation;
the launch prefix has its separate N06 refinement seal. The three-case replay
was browser-checked and remains explicit about ideal guides and unresolved
slack shape. N07 does not qualify the full-fidelity system.

## N08 — cable-detail decision, assessment checkpoint complete

[Report](n08-cable-detail-decision.md). The source-bound seal covers 192 cases,
13 temporal comparisons and 38 focused tests. Nominal reduced endpoint results
are adequate for four tested subcases, but launch and support loss need detail.
Stiff-stop forces remain spatially and temporally unqualified despite conserved
energy. Missing harness/current/capture outputs are explicitly unassessed.
This is a decision checkpoint, not a distributed-system qualification.

N09–N18 remain open; N19–N22 retain their external-evidence dependencies.

## N09 — distributed cable, active diagnostic checkpoint N09.1

[Working report](n09-distributed-cable.md). Moving-material straight/curved/slack
fixtures use the same N04 physical RHS. The 8/16 curved spatial comparison fails
although a 16-cell temporal comparison passes endpoint outputs. The 32-cell
case hits its 600 s budget at 0.0278 s; this is an incomplete numerical run,
not a physical failure or a human-only blocker. Stationary guide force/energy/
friction ports and an independent circular-contact limit are tested. Twenty-nine
focused tests pass. N09 is not complete; method/constitutive sensitivity and
local guide resolution are next, followed by actual integrated qualification.

N09.2 adds exact constraint/viscosity optimizations, with 60 source-frozen
focused tests passing. The damped curved fixture now completes 64 elements;
16/32 and 32/64 endpoint comparisons pass, as does 32-element time refinement.
That fixture becomes unloaded early, so it is not sustained loaded-motion
qualification. A 0.5 s, 8-element full-mass disturbance gives a preliminary
2.442 kN receiver peak and ongoing body oscillation; its refinement remains
active. Local guide integration, remaining transitions and the distributed
mission are still open. See the working report for retained failures and limits.

N09.3 separates output sampling from solver restarts and adds an explicit BDF
comparison without changing physical parameters. The 0.5 s held-drum disturbance
completes at 8 and 16 elements and passes their decision-output comparison.
The 32-element and tighter-time cases remain incomplete under runtime budgets;
they are not passes. A 1 s, 8-element loaded-sway case completes, with refinement
still running. Twenty-eight focused tests pass. An analytical held-case tangent
is locally tested but its failed performance trial remains experimental.
The independent vertical reference and remaining loaded/transition cases are
active; N09–N18 are not complete and no human-only blocker has been established.

N09.4 verifies the straight held-drum case against an independent consistent-mass
vertical reference and its tighter-time solution. The 3D/reference receiver
history differs by 2.50e-5 N. A released-holding-path case at 8 elements completes
and passes time refinement, but predicts unsafe descent (1.063 m in 0.5 s).
Its 16-element refinement remains open. Passive heat quadrature now shares a
global interval budget; state-rate evaluation avoids an unnecessary mass solve.
Heat-inconsistency retries refine the same state against an unchanged requested
limit. Twenty-four focused tests pass. Sway performance remains unqualified;
all historical incomplete runs and heat failures are retained. N09 is still open.

N09.5 integrates guarded held-case derivatives and exact compiled spring/air
ports. Fifty-two source-frozen focused tests pass. The full 16-element sway
run now completes, but the retained 8/16 comparison fails hook speed by
0.000598 m/s beyond its 0.005 m/s gate. Cheap derivative/ledger calls now have
separate bounded accounting with the original shared wall limit. New load
comparisons require vectors, not only magnitudes. The finer sway, release and
slack-transition comparisons remain active. This is a runtime/verification
checkpoint, not completion of N09 and not a human-only blocker.

N09.6a completes the 16/32 loaded-sway spatial comparison and a 1e-7/1e-8
temporal comparison with full load-vector checks. Both pass the declared
decision-output limits. An even tighter run remains incomplete and retained.
The body-attached guide force/work port passes 17 focused tests but is not yet
an integrated, locally resolved mission route. Finer brake release and slack
pickup remain numerically incomplete; local mesh, remaining transitions and
distributed mission qualification are still open.

N09.6b/c retain the failed full-release spatial comparison and verify a separate
engineering failure boundary: with both holding paths removed, the 0.15 m
descent limit is crossed at about 0.211798 s. The 8/16 boundary spatial and
16-element temporal comparisons pass without crediting the later fall.
N09.6d adds a branch-consistent free-payout derivative with 30 focused tests
passing; finer slack/runtime trials remain active. No constitutive law or
acceptance threshold has been softened. The local-mesh integration contract
is documented, not implemented. N09–N18 are still open.

N09.6e adds an explicit DOP853 method without changing the physical RHS. A
32-element diagnostic slack pickup completes with conservation, and 29 focused
tests pass. Canonical spatial/temporal comparisons remain open after 600 s
runtime limits on the concurrently busy host. A documented 1,200 s comparison
budget and isolated source checkout permit qualification alongside local-mesh
integration. This does not close N09 or any historical failed nodal gate.

N09.7a integrates affine local material partitions through the common physical
equations, input/restart contract, tangents and independent vertical limit.
The expanded regression passes 62 tests. Unsupported local self-contact and
explicit local-mesh stability reject. A loaded planar contact equilibrium has
passing 32/48 local-mesh and 16/32 quadrature load comparisons, with coarse
failures retained; three comparison/balance tests pass. Real guide selection,
motion, remaining transitions and distributed missions are still open.

N09.7b adds an owned guide rotor and a finite-width grooved contact/bearing
port, with exact mass/inertia and restart ownership. Forty-five broad tests
pass at the first source state. An initial route rejects a problematic groove
entry; corrected open-groove geometry retains the seam guard and passes eight
focused tests. The corrected short loaded-guide disturbance is active, not
qualified. The static guide figure is explicitly labelled as the earlier
spherical diagnostic. N09–N18 remain open.

N09.6f closes the canonical isolated slack-pickup spatial and temporal
comparisons after an exactly equivalent scalar-energy audit optimization.
The source-isolated qualification is preserved at `f2ea8375`: 25 tests and
all three full trajectories pass, with unchanged sources. Endpoint spatial
force error is 1.04039 N; temporal force error is 2.9592e-5 N. The old internal
nodal failure remains, as do guide/route and full-mission obligations. Receipt:
`work/n09-explicit-qualification-v13`; details in the working cable report.

N09.7c/d retain rolling-transient runtime failures and add exact corner-aware
guide geometry. Twenty-two focused checks and the complete 16-element temporal
comparison pass. The 32-element spatial run remains incomplete; practical
routed mission runtime is still open. See the guide-route and runtime reviews.

N09.8a verifies the isolated finite end-stop/reversal using existing physical
ports: 8/16 and 16/32 spatial comparisons plus a 16-element time refinement
pass, with five focused fixture/comparison tests. It does not qualify routed
reversal or the full mission. See `n09-capacity-reversal.md` for boundaries and
reproduction commands. N09–N18 remain open; no external-only blocker is claimed.

N09.8b completes straight payout/retrieval limiting cases: six full 0.2 s runs
and four spatial/temporal comparisons pass under frozen sources. These are
near-unloaded straight cases, not loaded routed motion. The routed person/
strap/receiver initial equilibrium is now under explicit join verification;
it is not a launch continuation or an N09 completion claim.

N09.7f completes the short rolling-guide disturbance's method, 16/32 spatial
and 32-element temporal comparisons using a guarded local/block derivative.
Thirteen focused checks pass. The largest spatial guide-vector error is
11.1112 N against the existing absolute-plus-relative budget; temporal error
is 0.0015351 N. The real-person/strap/receiver static join and short undisturbed
hold are recorded separately. Spool-to-outlet geometry and frame clearance
remain explicit gaps; next is their resolution and routed motion. N09 is open.

N09 J1 repeated/refined holds complete at 16/32 local cells, including a tighter
time setting, with RuntimeWarnings promoted to failures. The diagnosed BDF
unused-scratch warning is resolved by deterministic scratch initialization;
no physical law, solver coefficient or acceptance limit changes. Four focused
checks pass and all three holds retain unchanged sources. This closes that
initialization warning, not routed retrieval or physical spool geometry.

N09 geometry review rejects the present fixed outlet as a complete spool route:
the tangent sweep reaches 58.04 degrees fleet and a 39.45 N m zero-fleet torque
discrepancy. A moving level-wind needs explicit carriage work/inertia and remains
an integration candidate, not a solved mechanism. A same-mass four-bar frame
candidate removes the static outer-route obstruction; seven checks pass.
The review also discovers an inner-barrel/rope-radius mapping defect in N04,
which must be corrected and rechecked before crediting new physical-layout runs.
See `n09-spooling-layout.md`. None of these findings is a human-only blocker.

N09 radius mapping is corrected to keep rope centrelines outside the actual
barrel wall. Nineteen focused tests and three corrected open-frame holds pass.
The 8 m-inventory static torque estimate rises from 79.58 to 87.09 N m; affected
old assembly mission receipts are not automatically requalified. The geometry
report now identifies the centreline-annulus version explicitly. The V1 summary
reporting failure and source-verified recovery are retained in its receipt.

The corrected-geometry driven probe remains incomplete: the original derivative
reaches 0.26 s, and the exact electrical/local-contact derivative reaches 0.34 s
before a runtime review stop. Neither reaches brake release or earns retrieval
credit. Thirteen focused tests and a 0.1 s old/new method comparison complete.
The retained-state conditioning diagnostic motivates a bounded exact-coordinate
rescaling trial; the physical equations and acceptance limits remain unchanged.

Exact coordinate rescaling did not complete BDF preload and is retained as an
experimental branch. The existing Radau method completes the full 1.05 s
preload/release probe with final energy discrepancy 9.32e-10 J and unchanged
sources. A constraint-decoupling diagnostic rejects a suspected torque-leak
cause. Continue with Radau into actual motion, not another BDF micro-benchmark.
The source-frozen 50 mm retrieve/stop/hold campaign and its time/mesh comparisons
are active; no useful-motion or physical-route pass is claimed yet.

The first full routed baseline hits an unresolved explicit post-root hop at
brake zero-slip; its incomplete receipt is retained. A same-time projection/
capacity reselection fixes that join without loosening the stability gate.
The fresh V3 baseline completes the 50.386 mm lift, stop, unloading, isolation
and short hold. Refinement comparisons remain active, not passed. Twelve
focused support tests and a complete-state fresh-process hold restart pass.

The finite-guide layout screen exposes a swivel/shaped-path requirement in
the nearby-fixed-outlet candidate. Removing that optional outlet permits a
direct axial exit with a fixed-axis finite guide on a straight phased rail.
Three geometry/inventory/work tests pass over the 0.6–16 m free-span envelope.
This is the next single-layer integration candidate; it is not yet integrated,
mass/cost-qualified, or physically validated. See `n09-spooling-layout.md`.
N09 and N10–N18 remain open. No external-only blocker is claimed.

The complete V3 ideal-inlet lift/stop campaign now has all three trajectories.
The temporal, event-time, load-vector, body-motion and peak comparisons pass;
the spatial comparison FAILS guide-wheel angle (0.0205753 rad against 0.005).
This is not a spatially qualified route. The complete post-audit is retained
at `work/n09-routed-retrieval-campaign-v3/post-audit.json`, including source
and input hashes. No threshold is relaxed. A 100 ms fresh-process isolated
hold restart passes; neither a long hold nor all-phase restart is claimed.
Rather than refine the obsolete ideal inlet solely to polish wheel phase,
the next physical-route fixture concentrates cable elements around the finite
bend and must independently pass the unchanged guide-phase gate.

The direct physical route is integrated with owned helix storage, moving
takeoff/carriage, screw inertia and finite-guide work. Corrected static
layout/equilibrium and 27 targeted source-frozen checks pass. Equipment is
52.701 kg, so the provisional 40 kg target still fails. The first driven run
lost its unsaved trajectory to a reporting type mismatch; the corrected V2
campaign saves raw results first and is active. No driven-route pass is yet
credited. The retained corrected-layout 100 ms fresh-process hold restart
passes a source-bound representation-corrected re-audit with exactly equal
physical states. See `n09-retained-result-audit.md`; the original false-failure
summary is retained. N09 and N10–N18 remain open.

The direct V2 baseline and tighter temporal run complete the 6.2 s supported
50 mm retrieve/stop/isolate/hold sequence. All seven development checks and
the strict temporal comparison pass. Seven fresh-process near-boundary
restarts and four actual phase-crossing restarts match the complete state,
controller and event history exactly. These do not qualify long holds,
free-body operation, launch integration, or spatial convergence. The 32-cell
campaign fails its fresh equilibrium acceleration gate before integration.

An external-wrench audit finds a 0.390 m COM/load-line offset and 659.8 N m
moment masked by the supported fixture. Removing the supports yields only
a 0.09 s accepted prefix of a requested 0.2 s case before a runtime review
stop. Smaller derivative perturbations do not complete the next interval.
Fine-mesh force residual diagnostics and a bounded full-3D Newton experiment
identify coordinate-precision conditioning as the next initialization
investigation. See `n09-direct-route-results.md` for the retained failures.
All of this remains computer work; no external-only blocker is asserted.

The V3 supported direct-route time and successive 16/32/48 contact-window
comparisons now pass. Original fine-case budget stops remain separate from
the exact-state continuations that complete them within reviewed total budgets.
The free-span discretization and longer holds are still unqualified. A new
brake-only local derivative passes three targeted checks; its long-hold utility
must be demonstrated. The independent N11 mounting audit rejects the upright
two-collinear-strap fixture: its unbalanced pivot moment is 471.666 N m.
Do not spend further solver-method sweeps trying to qualify that as a finished
wearable mount. A revised explicit load path and whole-system balance are
prerequisites for representative free-wearable missions. N09–N18 remain open.

The supported direct route now also has a ten-second brake-only extension
with time refinement, and 0.4 s taut unloading with independent 4/8/16
free-span comparisons plus tighter-time agreement. These are completed
scoped comparisons, not full N09 or operational endurance. The refined time
run required one reviewed exact-state suffix; a reporting-join failure was
fixed with raw-first retention and four focused tests, retaining the old
failure. At EA=810 kN the same disturbance reaches the actual brake-capacity
event at 0.346275 s. The stronger 250 kN disturbance reaches slack but stalls
at 0.073913 s; re-tension and slip/event refinement remain open.

Early N11 work finds force-balanced ideal attachment nodes are insufficient:
two straight straps intersect the drivetrain. The routes are rejected, and
a bounded spacing comparison produces three conditional nominal-clearance
candidates. No frame-member inventory, full harness/contact join or free-body
qualification is claimed. Continue from these concrete geometry/physics
findings rather than re-running the rejected two-strap free-release fixture.

The explicit N11 member subassembly now reuses the existing 3D beam solver.
Twenty/twenty-five mm tube candidates add 3.245/4.146 kg before joints and
fittings; ideal-clamp nominal deflections are 2.000/0.975 mm. Five focused
tests pass. Neither is a complete installed frame or free-suspension result.
The source-bound orthographic figure has been rendered and visually checked.
Meanwhile the slack profile identifies short-cell velocity/Newton failures,
not dominant heat errors. The unchanged zero-bending model still needs a
completed routed slack/re-tension case; local bending sensitivity is separately
labelled unmeasured and has not been used to hide that numerical failure.

The guarded held-response optimization agrees with original mechanics in five
saved-state probes and three focused tests. Eight per-stage Newton tests pass.
Together they still fail to complete the unchanged 10 ms/120 s slack interval;
internal time reaches 8.114 ms, not an accepted restart boundary. The failed
receipt is retained and further tuning is parked. Seventeen separately selected
frame/bending/Newton tests pass, with imported work helpers explicitly included
in the source manifest. No sums of these overlapping test counts are claimed.
Next is the actual 810 kN brake-capacity transition; N09 remains open.

The actual 810 kN capacity-root suffix now completes to 0.4 s: 1.2635 mm
payout, 4.0258 J brake heat, and recapture after 26.0681 ms. Its energy error
is 2.36e-8 J and sources are unchanged. The guarded event join changes no
physical state and passes the initial five capacity/zero-slip checks. A full
initial-state baseline/tighter-time campaign is active; no temporal/spatial
pass or N09 completion is inferred from this development suffix.

The subsequent strap/member screen rejects six previously unchecked pairs.
The first offset-frame change is also rejected for disc and rear-member
conflicts. A widened/rear-offset candidate with eight explicit standoffs
clears nonincident capsule and equipment/body proxy checks, with 3.70965 kg
of member material and 1.80435 mm ideal-clamp deflection. Thirteen focused
tests pass after correcting an explicitly retained absolute-vs-body-relative
geometry assertion; the package builder moves the body 0.184675 mm. Actual
joints, installed inventory, full load path and moving fit remain open.

The ideal untrimmed frame material is now owned in a new actual N04 package,
using four nonoverlapping wall boxes per hollow member. Three focused mass/
inertia/ownership checks pass. Equipment reaches 57.16144 kg (177.16144 kg
with the 120 kg person), still excluding unresolved fittings/trim corrections.
The unchanged body/strap inputs now leave a 4.72 N m two-line pitch imbalance;
the necessary single-vertical-line rigid-tilt screen is about 51.3 degrees.
This is not a fitted-person pose or a new dynamic/fresh-equilibrium pass.

The complete supported 810 kN release/slip/recapture case now passes its
tighter-time common-clock, event, peak and energy comparisons after one
reviewed exact-state continuation. The original timeout remains retained;
spatial qualification of this case is still open. Supported off-axis static
states converge through 25 degrees but increasingly load the guide corner
and rim. Both direct initialization and incremental continuation fail at
30 degrees; this is not evidence of either physical retention or escape.
N09 remains open, with actual slack/re-tension and guide architecture still
material uncertainties. No external-only blocker has been reached.

The independent 30-degree potential search plus Newton polish finds an
admissible equilibrium, but inspection shows **zero guide contact**: a
different unguided rope route, not a successful guided state. Local supported
translational stiffness is positive and independent energy curvatures agree;
neither result proves dynamic escape or retention. The saved unguided route
clears existing equipment/drum proxies, which also does not qualify winding
or the actual physical transition. Ten focused static/diagnostic tests pass.
The source-bound groove/corner/rim figure was rendered and visually checked.

An existing-BDF cross-check also fails the 120 s routed-slack interval budget;
no tighter case is attempted and no physics parameter is tuned to compensate.
The next useful work is an explicit retained/aligned guide load path and a
different, justified slack representation question, not repeated implicit
solver tuning. N09–N18 remain open; no human-only dependency is asserted.

Explicit short-cell slack events also reach a declared 100-event chatter
limit; their energy-valid prefix is not re-tension qualification. A tiny-
extension analytic toy does not reproduce the chatter, so another blind
tolerance sweep is not justified. The incoming-tangent swivel candidate
aligns geometrically but collides with the original drum/carriage proxies.
Relocation screens find conditional housing-clear layouts; the nominal-only
20 mm shift fails at 0.6 m free span, while 40 mm outward / 50 mm side
displacement survives the sampled 0.6–16 m / +/-60-degree housing screen.
The replacement mount, pivot, retainer, belt alignment, owned dynamics and
full route remain absent; none of this is a new qualified machine.

The bearing-supported pivot screen rejects the first ball-bearing comparator
at the 5000 N stress coordinates and all 36 initial compact needle-bearing
layouts for drum/guide envelope conflicts. A bounded further relocation finds
joint guide/pivot-clear sampled layouts at 120 mm outward / 50 mm side shift,
with 60 mm near-bearing distance and spacing. Bearings plus uniform shaft
and housing subtotal 0.85355 kg per pivot; connections and retention remain
additional. The declared static bearing ratio passes, but does not qualify
shaft/fatigue/assembly loads or dynamics. Eight focused tests pass; the
catalogue-source HTML/PDF retrieval limitation is explicitly retained.
No complete replacement mount, newly owned dynamic package or N09 seal yet.

Finite-mass yaw is now integrated into the common variational mass/potential,
compiled derivatives, rolling-guide force/work/heat, N04 component ownership
and restart contract. The old constant-mass and restricted structured shortcuts
reject yaw. Thirty-eight focused new/legacy checks pass with unchanged sources;
a 10-second supported pendulum limit agrees with the independent nonlinear
period across 19 cycles and step/tolerance refinement. These verify the new
state, not retention or the relocated hardware mission. The actual route,
replacement bracket/keeper, fresh loaded equilibrium and slack qualification
remain open. Details: [yaw integration](n09-swivel-runtime.md).

The extended route now reconstructs paid/wound inventory, takeoff phase,
guide position, contact window and belt envelope together. Eighteen focused
new/legacy checks pass. Six hundred rebuilt guide/pivot/shaft/flange poses
retain the 120 mm outward / 50 mm side candidate; the projecting shaft needs
an explicit 40 mm setback to avoid the guide. The updated shoulder/yoke/
keeper inventory and actual loaded yaw equilibrium are the next integration
join, not evidence already supplied by that geometry screen.

The provisional swivel package now owns bearing/shaft/yoke/support material:
55.21448 kg equipment, including 1.01510 kg active yawing mass. A real 1 mm
bearing/brace intrusion was removed by a 5 mm brace offset change. Fifteen
assembly poses have no unintended envelope hits after analytic cylindrical
separation checks; 40 named joint-envelope issues remain unresolved. Twenty-two
focused checks pass with unchanged sources. This is not a complete BOM,
manufactured clearance, fresh loaded equilibrium or N09 completion. See
[owned swivel package](n09-swivel-owned-package.md).

Fresh supported equilibrium with the actual swivel mass and free yaw passes:
1718.854 N receiver load, 76.599 N m brake reaction, force and acceleration
gates satisfied. Full conservative local stiffness has no negative mode;
lowest frequency 1.572 Hz with derivative-refinement/energy-curvature checks.
Nine focused checks pass. The 20 ms, 1 rad/s yaw-impulse motion probe fails
the 120 s budget at internal 1.207 ms, with no accepted interval or heat audit.
Static evidence must not be promoted to dynamic qualification. The source-bound
assembly figure was rendered and inspected. Details and retained failure:
[loaded swivel checkpoint](n09-swivel-loaded-checkpoint.md).

The whole-system wrench audit additionally requires 805.452 N m of external
support moment in that upright one-line pose; independent COM quadrature
confirms it. The static rope fits the new hollow pivot and clears the added
yoke/brace envelopes. Neither establishes an unsupported wearable pose.
Solver forensics attribute most initial cost to full-mechanics finite Jacobians.
A force-only variable-yaw Newton candidate passes full-response/metric and
directional derivative checks, but still times out at internal 2.414 ms of
20 ms. No new motion accepted. The next bounded equivalence/performance question
is a directly constrained variable-yaw response with exact brake reaction.
See [runtime investigation](n09-swivel-runtime-investigation.md).

Nine fresh free-yaw off-axis static states now converge and retain groove-only
contact. All tested poses through +/-45 degrees fit the brake capacity; both
60-degree poses fail with 151.265 N m demand. This addresses the static guide
alignment design question, not keeper/dynamic retention. The separate state-
unit motion trial still times out at internal 10.341 ms of 20 ms with no
accepted heat audit. Twelve focused checks pass. An existing-BDF loaded-
transient comparison and +/-30-degree local stability/clearance audit are
underway. [Off-axis checkpoint](n09-swivel-offaxis-checkpoint.md).

The off-axis audit is now complete: all nine saved rope paths clear the added
hollow pivot/yoke/brace material, and both +/-30-degree states pass the local
stiffness/refinement/independent energy-curvature gates. This supports the
static swivel design, not the still-unqualified motion, keeper or joints.

The BDF loaded-impulse comparison also times out: internal 7.028 ms of 20 ms,
no accepted interval/heat audit. The bounded local solver comparison is parked,
not passed. Independent N10 drivetrain/thermal work proceeds next; N09 remains
open and must be revisited before the full-fidelity/release milestones.
