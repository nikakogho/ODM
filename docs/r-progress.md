# R01–R33 execution ledger

Original endpoint: R33 inclusive. Current requested stopping point: R13.04
inclusive. Baseline: `538e966`.
Checkpoint definitions remain in [remaining-checkpoints.md](remaining-checkpoints.md).
No later checkpoint is complete merely because a prerequisite exists.

R13 now has explicit remaining-work stopping points:
[R13.01–R13.22](r13-numbered-substeps.md). These are open integration gates,
not a renaming of earlier successful component experiments.

| Checkpoint | Status | Evidence |
|---|---|---|
| R01 | Complete | [R01](r01.md): 771 full tests; 100 exact restarts |
| R02 | Complete | [R02](r02.md): finite evolving arc, contact-loss guard, seven campaign gates |
| R03 | Complete (component scope) | [R03](r03.md): passive friction ports, 1,000 randomized cases, five campaign gates; runtime coupling remains R13 |
| R04 | Complete (component scope) | [R04](r04.md): coupled dynamic taut cable/connector, modal and release-time refinement; 56 focused tests |
| R05 | Complete (component scope) | [R05](r05.md): finite smooth winding, material energy/momentum flux, ideal stop impulses; 50 focused tests |
| R06 | Complete (component scope) | [R06](r06.md): independent rotor states, exact common lock/hold, 2,000 switching steps; partial-slip numerical limits explicit |
| R07 | Complete (component scope) | [R07](r07.md): power-conjugate 140 KV motor, compliant/backlash gearbox and thermal ledgers; 33 focused tests |
| R08 | Complete (component scope) | [R08](r08.md): finite electrical stores, passive fault paths, expected overvoltage failure; 818 full tests |
| R09 | Complete (component scope) | [R09](r09.md): nonlinear slack ALE, dynamic connector pickup, failed coarse peak gate resolved at 128/256 cells; 63 focused tests |
| R10 | Complete (bounded component scope) | [R10](r10.md): planar sag/contact and conservative remap; 51 focused tests; abrupt-boundary energy uncertainty explicitly remains for R12/R13 |
| R11 | Complete (bounded component scope) | [R11](r11.md): 3D guide/bending and moving-guide work, torsion port, self-contact domain guard; 60 focused tests and exact R10 replay |
| R12 | Complete (bounded component scope) | [R12](r12.md): guarded exact linear propagation, simultaneous dry contacts, resolved guide quadrature and stateless subcycling; 43 focused tests |
| R13 | In progress, not sealed | [Integration substeps](r13-integration-work.md): closed storage/distributed material, evolving articulated assembly, electrical/gear join, switching and limiter latch. [Optional compiled integration](r13-compiled-hermite.md) passes reference event equivalence and 1019 full tests; measured whole-material steps are about 2–3x faster. [Remaining closure gates](r13-closure-gates.md): practical realistic-stiffness runtime, finite ends, multi-turn routing, thermal feedback, supported seal and broader event/fault qualification |
| R14–R33 | Pending | Proceed in order after passing predecessor gates |

## Current status (2026-09-09; R13 still open)

R13.01 and [R13.02](r13-02-robust-stepping.md) are complete in their declared
numerical-foundation scope. All four original 64/128-element-per-turn pulse
cases now complete with exact replays, and 23 focused tests pass. R13.03 remains
open: a new local final-velocity comparison fails the 1% temporal gate at 3.93%,
so finer runs are in progress. Independent R13.04 reference work is enabling
evidence, not a seal. A subsequent reference-branch full suite passed 1220 tests;
final selected-method validation still remains. The main baseline subsequently
passed 1223 tests with no changed sources (`r1301-r1304-main-assembled-full`,
commit `4a16df0`); later diagnostic/acceptance-tool additions do not alter that
historical manifest. The further 2.5/1.25-microsecond final velocity comparison
also fails, at 4.48%. [Current execution suffixes](r13-numbered-substeps.md)
make the unresolved work explicit.

### Earlier status snapshot (superseded for solver failure and test counts)

The latest completed full suite has **1,199 passing tests** and unchanged
sources, 495.7 seconds (`r13-incremental-and-import-main-full`). More recent
solver changes have 20 passing focused tests (`r13-cold-retry-focused`); the
new complete regression is running and is not yet claimed passed.

The unsplit endpoint-Coulomb reference completes 32- and 64-element fine-time
cases with exact replays. Tightening the root tolerance to 1e-10 m/s does not
resolve the 128-element Newton failures. A reconstructed rejected step succeeds
with a cold impulse guess; [failure diagnostics and certified retry](r13-newton-starting-guess-audit.md)
are implemented, and the new 128-element campaign is running. The one-percent
spatial refinement gate remains open. Numerical loss is explicitly distinct
from physical friction heat. This model is not enabled in the supported runtime.

A common translating-carrier precursor passes nine dynamics/Jacobian tests,
including momentum exchange, gravity, refinement and dense/banded agreement.
It prescribes carrier orientation and is not the full articulated-body join.
Its new on-disk checkpoint test exposed a digest mismatch under Windows newline
translation; the failed test is retained and that driver is not accepted.

The separate reduced clutch's 50 Nm transfer case now passes its bounded
energy/refinement checks with about 169 Nm transient tooth torque, using an
ideal actuator and a prescribed slow load transfer. Actual hardware suitability
is not established; [market restrictions](r13-clutch-market-boundary.md) rule
out treating a generic tooth-clutch torque rating as lifting qualification.

Outstanding integration still includes finite full-retrieval stops, actual
multi-turn/storage/tail-drive geometry, the selected brake/limiter/clutch path,
free-orientation articulated support, and complete electrical/thermal/fault
campaigns. R14–R33 remain pending, not silently skipped.

## Earlier R13 substeps and retained evidence

Earlier R13 substep: [common thermal join](r13-thermal-join-contract.md) now
passes hot/cold refinement and exact restart, with separate resistance reference
temperature. The original thermal implementation passed 1,024 full tests;
the reference correction passed 15 focused tests and seven campaign gates.
This is a short join/accounting test, not endurance or a completed R13 seal.

Subsequent R13 work: [editable capstan mount offset](r13-mount-offset.md) passed
1,031 full tests and six mechanical campaign gates. [Passive receiver/pad
boundaries](r13-support-boundary-contract.md) passed 1,036 full tests; a finest-
step energy failure was retained and traced to tiny battery updates. Optional
[compensated summation](r13-battery-roundoff.md) passed 19 focused tests, five
electrical-event gates and all eight corrected contact-crossing gates. Actual
supported geometry, multi-turn contact, finite inventory and stiff runtime
qualification remain open; these are not new completed R numbers.

The [coupled guide/inventory impulse](r13-inventory-contact-impulse.md) now
passes 20 seeded cases, contact refinement and seven campaign gates; full
regression is 1,044 passing tests. Boundary time localization and unilateral
holding/release are still the next integration work.

[Finite reserve events](r13-finite-inventory.md) now localize lower-limit impacts,
hold, rebound and release on the shared clock, with exact restarts and 1,051
full passing tests. The abrupt upper-limit impact remains explicitly rejected
by the retained-contact idealization; a finite-duration retrieval-stop solution
and the other R13 closure gates remain open.

[Numerical performance work](r13-numerical-performance.md) adds pure basis
caching and opt-in stateless DOP853 trials. Full regression: 1,060 passing
tests, exact IDs and unchanged hashed inputs (345.5 s). Nine soft-material
cross-integrator runs passed; short stiff 1/2-cell probes restart exactly but
do not demonstrate spatial convergence or practical useful-duration runtime.
Failed solver/setup probes are retained. R13 remains open; the redundant
contact-assembly optimization is currently only an isolated exact candidate.

The single-owner material/contact assembly is now adopted with 32 focused
tests and exact pre-change stiff trajectories. A separate
[fixed-material compiled-engine experiment](r13-fixed-material-engine.md)
passes axial modal and 3D free-cable prerequisites, but its soft-contact sweep
has an explicit failed region. It is not a replacement runtime or an R13 seal.

The optional contact investigation confirms and removes a 50-contact-per-pair
representation cap using disjoint edge patches with shared physical nodes.
Four schema tests and nine independent partition cases pass; the latter
recover all 384 six-turn contacts without duplicate mass/elasticity/contact
edges. Holding/slide probes and original failed capstan trajectories are
retained. Fine multi-turn runtime and contact passivity remain failed/open;
R13 is not complete and R14 onward are not being skipped.

Full source-bound regression after the contact partition: **1,067 tests pass**,
exact test-ID coverage and unchanged inputs, 324.3 s. Evidence:
`simulation/results/r13-contact-partition-full/regression.json`.

Further R13 experiments are documented in
[development engine build](r13-development-engine-build.md) and
[explicit contact reference](r13-explicit-contact-reference.md). The new native
implicit route damps axial modes and fails large-step capstan tests; its Python
bindings also have a reproducible Windows linker failure. The independent
conservative-contact reference passes six prerequisite tests but still has
unresolved friction convergence and runtime. A stale cross-file JIT cache was
caught and its outputs rejected; new experimental kernels disable disk caches.
Neither route is adopted and R13 remains open.

The independent cone-program oracle confirms the frozen friction formulation;
the worst retained coordinate-solver case reaches its original target at 3,721
iterations. Full regression: **1,073 passing tests**, exact IDs and unchanged
inputs, 324.8 s (`r13-contact-reference-full`). Dynamic convergence and useful
runtime remain open; the remaining requested endpoint is still R33.

The banded implicit contact prototype now completes four short six-turn cases,
but substantial numerical kinetic loss disqualifies a fast-transient accuracy
claim. Analytical recurrence, derivative and restart checks are retained in
[the implicit reference report](r13-implicit-contact-reference.md). Frozen
moving-carrier/relative-rotor contact maps pass power, inertia and momentum
checks; their owned projected friction solver converges in all 20 cases.
Four independent cone-oracle cases retain reduced-precision status, explicitly
not counted as strict oracle passes. These are prerequisites, not an evolving
body/drive join. Full regression: **1,075 passing tests**, exact IDs and
unchanged inputs, 339.5 s (`r13-warm-contact-full`). R13 remains open.

The midpoint alternative removes the artificial kinetic loss by a checked
work identity, with **1,080 full passing tests** (`r13-midpoint-full`, 335.8 s).
Its fine short contact run has sub-microjoule net energy error and exact
restarts. Equilibrium probes also uncovered mesh-dependent endpoint geometry;
that defect is corrected in a separate fixed-end fixture. Smooth-load runs
are faster, but still fail spatial/model-equivalence comparison. All failures,
scope limits and source hashes are retained in the implicit reference report.
R13 is still open; R14--R33 have not been represented as completed.

The follow-up isolates another fixture issue: the 100 mm free leads were not
subdivided when the wrap was refined. With complete-span refinement, the 100 N
pulse's fine-mesh peak displacement agrees within 0.18% and friction loss within
0.40%. An independent small-deflection continuum string limit converges to
0.28% trace error. Full regression: **1,081 passing tests**, exact IDs and
unchanged inputs, 329.7 s (`r13-refined-leads-full`).

A separate [evolving rotor reference](r13-rotating-contact-reference.md) now
passes analytical impulse, momentum, passive-work, derivative, cross-integrator
and exact-restart prerequisites. Its carrier remains fixed and its evolving
cross-check is only 0.2 us; six-turn moving-rotor and actual supported-chain
campaigns are still required. No R13 seal or later checkpoint is claimed.

Eight six-turn evolving-rotor runs now finish with exact restarts after fixing
roundoff in prescribed endpoint coordinates. Full regression is **1,083 passing
tests**, exact IDs and unchanged inputs, 336.8 s (`r13-rotating-pins-full`).
Finer rotor runs retain a failed spatial/time-resolution gate, so a generated
128-element-per-turn equilibrium is prepared for the next comparison.
An orientation-locked translating carrier also passes local momentum, energy,
gravity, moving-frame and restart prerequisites. It is not yet the actual
articulated supported-body join, and R13 remains open.

The 128-mesh rotor study passes completion, reversal, passivity and energy
bookkeeping but fails the declared one-percent final-speed refinement gates.
Further temporal/spatial checks remain in progress. A force-only line-search
path is independently exact in 36 cases and replays the retained six-turn and
translating-carrier trajectories exactly. The expanded source guard includes
all scripts; **1,084 full tests pass**, zero changed inputs and exact IDs,
379.5 s (`r13-force-only-full`). The positive-clutch integration requirements
are written down explicitly, but that mechanism is not yet implemented.
R13 remains open and R14--R33 are not marked complete.

The 256-mesh fixed-carrier rotor run now completes with exact restart, and its
fixed-timestep comparison against 128 elements per turn meets the declared
one-percent spatial gates. The finer timestep comparison still fails final
spin and peak displacement; this is explicitly retained. A further force-only
geometry simplification passes 36 exact value cases, 11 focused tests and exact
32/64 trajectory replays. The last full suite remains the preceding 1,084-test
run; further temporal cases are in progress, with visible progress records.

The next temporal campaign fails qualification: the 15.625 us final spin changes
substantially and the 7.8125 us case exceeds its budget before completion.
Inspection also found an overwritten source-manifest variable in the six-turn
runner. Its old reports have invalid source-freeze certification; this is now
documented explicitly in `r13-proximal-contact-investigation.md`, not repaired
retroactively. A separate passive-impulse/conservative split is being tested.
R13 remains open; subsequent R checkpoints cannot inherit a passing status from
these incomplete or nonconverged experiments.

The reduced positive-clutch reference is committed, including power-off,
misalignment and actuator-work checks, plus a saved-state load visualization.
Its preceding full suite passed 1,096 tests. The new optional conic-assisted
friction split completes coarse cases but rejects finer ones at its strict
contact certificate. Current full regression passes **1,101 tests**, exact IDs
and unchanged source inputs, 416.0 seconds (`r13-proximal-full`). R13 remains
open; its next contact-solver refinement has independent analytic tests but
has not yet qualified the integrated motion.

The conservative split's energy/tangent repairs and the reduced 50 Nm clutch
transfer are now checkpointed. The continuous Radau alternative has verified
force derivatives, bordered linear algebra, explicit dimensioned local error
scales and a separate fail-closed refinement audit. Full regression passes
**1,137 tests**, exact IDs, no changed sources, 493.1 s
(`r13-radau-contract-full`). See `r13-radau-contact-reference.md` for the failed
full-pulse attempts and the limited successful 1 ms prefixes. Unit/regression
success does not resolve their practical full-duration contact gate.

An inconsistency in `r13-drive-join-contract.md` is also corrected: its reduced
fixture order differs from the candidate hardware load path. Neither the old
fixture nor the isolated positive clutch establishes the required brake/load
holding behavior for the candidate chain. R13 remains open. R14--R33 have not
been claimed complete or bypassed.
