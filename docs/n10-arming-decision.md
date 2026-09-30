# N10: startup timing and caliper filling

The restricted-supply architecture cannot be credited from a closed-valve
temperature test. It must actually release the active brakes. The common
120 kg supported service prefix is being run to its existing 1.2 s guard;
no following motion is credited by that deliberately truncated experiment.

The common prefix now completes to that exact guard with unchanged sources
(`work/n10-wall-service-release-v1`). It takes 223.278 s setup plus 444.436 s
in the cycle driver, 667.80 s total. Preload passes; maximum recorded global
energy error is 1.863e-9 J and the current gate passes. At 1.2 s each active
chamber has only **254.015 kPa gauge** (required 586.054 kPa), clearance is
negative, and **105.586 Nm** braking capacity remains. The actual release
guard fails. No movement is authorised or credited. The full-mission `passed`
field correctly remains false, with the declared prefix-stop exception.
This single-tolerance prefix is not a time-refinement qualification or full
cycle; its large readiness failure is consistent with the independent screen.

## Independent arming study

`work/n10-arming-screen-v2` keeps one complete bank on a continuous clock:
3 s charging with all brakes applied, then 3 s releasing only the active two.
The other two remain applied. This is a supported external-50 V component
bench, not the finite-battery mechanical mission. Its default spring is the
existing thermal reference, not a newly fitted catalogue or measured spring.

Both 1e-7 and 1e-8 runs complete in 143.967 s combined and pass mass, energy,
phase-clock, per-state and sampled-temperature refinement gates. Release
readiness first appears in the sampled record at **4.43 s** and holds throughout
the final half-second. Peak manifold gas is **369.790 K**, but active chamber
gas peaks at **401.461 K**. The conservative 373.15 K all-gas screen fails.
That number is a Festo vessel limit, not a known brake gas-temperature rating.
The result is not a hardware pass, and cannot qualify an unknown seal rating.

Waiting helps pressure readiness but does not by itself remove rapid chamber
filling heat. The next bounded design question is a permanent **supply-only
restriction at each caliper**, leaving its separate exhaust path unchanged.
This is a changed physical candidate, not a changed temperature threshold or
an instantaneous pressure reset. Slower release has a usability cost and must
not be described as meeting the original service timing.

The declared next probe is 3 s charging followed by 10 s release, with caliper
supply area reduced from 1e-6 to 1e-7 m2 and the exhaust unchanged. The same
1e-7/1e-8 tolerance pair and .01/.005 s maximum steps are retained. Its runtime
ceiling is 180 s per case because the simulated release interval is over three
times longer; no accuracy gate is relaxed. Six focused arming/wrapper tests
pass in 1.192 s, including the supply-only change and invalid-duration checks.

The slower-inlet baseline completes in 30.950 s: sampled readiness begins at
10.3396 s, peak chamber gas falls to 344.127 K, and manifold gas stays at
369.791 K. Its tighter repeat, however, reaches the 180 s budget during release.
The candidate is **not numerically qualified** (`work/n10-arming-restricted-inlets-v1`).
Do not promote the baseline alone. The next bounded method check uses the
exact stationary inactive-caliper / identical active-caliper subspace, while
continuing to evaluate the full bank law and retain every physical ledger.

## Conditional arming candidate retained

The exact active-state reduction completes both restricted-inlet runs in
159.995 s (`work/n10-arming-active-subspace-v1`) with unchanged sources. The
full bank still has all four calipers and their individual ledgers: inactive
calipers remain analytically stationary, active calipers have identical
commands/state and are reconstructed without averaging. Any changed inactive
state, active asymmetry or nonzero axial gravity is rejected. Seven focused
reduction/arming/comparison checks pass in 1.080 s, including corrupted-input
negative controls. A separate full-state baseline comparison passes all
declared gates, including actual physical-law hashes and readiness timing.

The tight result reaches sampled readiness at **10.34 s**, holds it throughout
the final half-second, and has sampled gas peaks of **369.790 K manifold** and
**344.127 K active chambers**. Mass/energy and time-refinement gates pass;
the conservative 373.15 K all-gas screen passes. This supplies a conditional
model candidate: 3 s charge, 10 s release wait, 1e-7 m2 effective supply-only
inlet area per caliper. It does not restore the old 1.2 s readiness target.

The full-state tighter timeout remains a failure. Exact-subspace qualification
applies only to its invariant input class, not asymmetric or faulty operation.
The next join is the common finite-battery service cycle with these explicit
timings and inlet parameters; application, transfer, faults and repeated duty
are not supplied by this arming experiment. No bought part is changed.

The saved-data pressure/temperature figure was rendered and visually checked:
`work/n10-arming-tradeoff-figure-v2/arming-tradeoff.png`. It compares actual
component traces, not an animated or inferred full-machine trajectory.

The first arming harness invocation failed immediately because its closed-bank
adapter omitted the explicit regulator-fault argument. Its failed receipt and
exact source are retained at commit `ab5f172c`; no simulation interval was
credited. Three arming checks subsequently pass, and five combined wrapper/
arming checks pass in 1.362 s with unchanged sources. These verify state
continuity, readiness logic, conservation and hook restoration on exceptions;
they are not a whole-system regression.

## Unclosed modelling assumptions

- Chamber dead volume is provisional; the catalogue air-volume reference
  pressure is ambiguous. Do not shrink it silently to make release faster.
- The current supply law is one-way. That requires an explicit non-return
  path or a revised bidirectional model and its loss/mass/packaging treatment.
  Ordinary valve behaviour has not been shown to provide this automatically.
- Wall conductances and effective capacities are hypotheses, not measured
  assembly thermal parameters. Caliper heat currently goes to an ambient
  reservoir; endurance will need the finite caliper-body thermal owner.
- A temperature-passing candidate still needs actual ratings, full-cycle
  release/application, finite-bus operation, faults and endurance checks.
- The uncommitted initial-only wall-service receipt predates the helper's
  release-probe/report changes. It is not used as current numerical evidence.

No user-only dependency is asserted: bounded design/integration work remains.

## Public rating follow-up, 30 September 2026

The [manufacturer FAQ](https://blog.wcbranham.com/pneumatic-spring-applied-brakes-faq-fail-safe-stopping-and-holding)
was opened live, not just searched. It identifies standard Buna-N seals and
optional Viton for higher-temperature environments, but supplies no numerical
gas/seal temperature limit. A material name or optional seal must not become
an invented assembly rating. It reiterates intermittent emergency-stop/holding
use, not continuous or cyclic braking. The proposed normal motor stop followed
by stationary holding stays distinct from friction-service braking; allowable
actuation frequency and actual emergency duty remain unresolved. No supplier
message, order or physical operation was requested or performed.

## First longer common mission: runtime ceiling, not a retrieval pass

`work/n10-armed-service-normal-v1` retains the complete accepted prefix of the
3 s charge / 10 s release-wait candidate with the original one-way inlet,
10 ms intervals and fixed-bank Jacobians. It reaches **11.946420 s** before
the 1800 s cycle review ceiling (1806.949 s measured including final reporting).
The scheduled motion authorization is at 13 s, so no commanded retrieval,
motor stop, transfer or hold is credited. The `passed` field remains false.
Preload, complete accepted samples, energy, current and unchanged-source
checks pass. The actual load is not perfectly immobile during arming; small
pre-motion creep is retained in the trace rather than zeroed.

Sampled gas maxima are 369.790 K manifold and 344.127 K active chambers.
Both the conservative all-gas upper screen and the separate vessel-gas
263.15-373.15 K screen pass for this **prefix only**. Seal/assembly ratings,
the incomplete moving inventory and the ideal clutch remain unresolved.

The next fresh experiment will parameterize the bidirectional supply candidate
from `n10-inlet-topology-decision.md`. It will retain every existing numerical
and service gate and add an explicit 10 ms pressure/clearance/open-mode screen
throughout motion and settling. The initial release guard alone is insufficient
evidence of maintained catalogue release pressure.

Runtime review: the maximum planned physical duration grows from 5.8 s to
17.6 s including the unchanged transfer allowance. A duration-scaled ceiling
is 1800*(17.6/5.8), rounded up to 5500 s. Choose **5400 s** for the next fresh
case, retain the 120 s per-interval budget, and record setup separately. Old
and unextended missions retain their 1800 s ceiling. This is a declared
accounting change, not an accuracy relaxation or a completed-parent waiver.
The failed prefix will not be silently resumed as a completed service cycle.

## Reporting-schema defect caught during the fresh campaign

The added pressure-window checker assumed `capacity_Nm` was a two-element
port pair. Actual `run_n10_service.observe` records the scalar **brake** capacity.
Its synthetic unit fixtures used the wrong schema. Replaying the checker on
the committed earlier bank-service observations reproduces `TypeError`; the
physics integrator and its saved capacity are not wrong.

Do not alter the producing sources mid-campaign or discard the useful physical
trace. The frozen wrapper will fail its final reporting step if it reaches an
authorized motion window. Its inner cycle saves an original physical receipt
first. `work/n10_wall_service_review.py` separately reviews that unchanged
receipt using `scripts/n10_scalar_release_window.py`, records input/source
hashes, and writes a fresh review directory. It never overwrites history or
turns failed integration/completion into a pass. Both normal and refined runs
must receive this same review; the original pressure, clearance, capacity,
mode, sample-clock and maximum-pressure thresholds are unchanged.

The review also makes the previously merely reported vessel-temperature and
conservative all-gas-temperature screens explicit acceptance checks. No known
caliper temperature rating is invented. Five checks on actual historical
observation records pass, including all interior failure mutations, malformed
capacities, exact thermal reconstruction and preservation of the failed prefix:
`work/n10-scalar-release-window-tests-v1` (1.604 s, unchanged sources).

The current physical campaign is still in progress. No completed mission,
temporal comparison or final reporting success is credited here.

Replay preparation also found that the old isolated-tail helper silently
used finite Jacobians rather than the saved fixed-bank setting, and the motion
replayer rejected the source-bound wrapper's extra dependencies. The helpers
now preserve saved settings and require every core/controller dependency plus
exact hashes for all wrapper extras; no changed physical source is accepted.
Eight focused contract/legacy tests pass in 0.988 s, including missing, changed,
duplicate and outside-repository source rejection. Receipt:
`work/n10-replay-contract-tests-v1`. Actual mission replay remains to be run.
