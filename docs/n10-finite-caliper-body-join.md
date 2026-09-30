# Finite caliper-body heat: common-runtime cycle checkpoint sealed

## 30 September complete-cycle seal

Main-checkout promotion: runtime `61487efd`, sealed evidence `ee472e98`.
The originating source-frozen receipts below keep their original worktree
paths and hashes. Promotion occurred only after the current reduced-package
mission/refinement/replays were sealed at `4dfd13d8`. It does not retroactively
turn either set of trajectories into a new combined free-body pneumatic run.

The named finite-body candidate completes the full 16.84 s charge/release,
+0.400615 m lowering, motor stop, brake takeover, isolation and 0.7 s hold at
both 1e-7 and 1e-8 tolerance. Normal and tighter solve times are 2504.300 s and
3473.518 s, excluding measured setup; concurrent jobs affect these timings,
so they are not a controlled performance comparison.

`work/n10-finite-body-time-comparison-v1` passes all 24 comparison checks,
including the complete 60-entry bank state and controller memory over 1685
common observations. Maximum paid-position disagreement is 1.35e-11 m,
paid-speed disagreement 1.34e-8 m/s, chamber-pressure disagreement 8.22e-5 Pa,
and event-time disagreement 6.20e-9 s. No threshold is relaxed.

Actual saved-state motion (13.0–15.4 s) and isolated-hold (16.14–16.84 s)
replays both reproduce physical state exactly; the motion replay also checks
controller memory. Receipts are `work/n10-finite-body-motion-replay-v1` and
`work/n10-finite-body-hold-replay-v1`. The source-frozen runtime is `8877c1c1`
with the absolute-clock replay tools at `57f9f6f6` in this isolated checkout.

The assumed 99.6 J/K body stores remain approximately 25–26.042 C while chamber
gas reaches about -51.724 C. These are different physical temperatures; this
does not establish local seal temperature or a permitted assembly rating.
The fixed-housing, 120 kg point-load and ideal-clutch scope remains. No repeated
duty, hardware approval or moving-person service mission is credited. Further
thermal polishing is parked; the next decision is whole-package operation.

The chronological development notes below retain their original scope.

The current long service campaign still uses ambient chamber cooling. It is
not changed while running. Before repeated-duty qualification, each physical
caliper needs a finite thermal store: the active and stowed calipers cannot
silently share an infinite bath or instantly equalize with one another.

`scripts/n10_caliper_body_heat.py` is an adapter around the existing bank law,
not a new pneumatic solver. It retains all gas, valve, pressure, piston and
export states, and appends one excess-energy store per caliper plus a signed
ambient export. Capacities and ambient conductances must be supplied explicitly.

For caliper i, with body energy E, heat capacity C and ambient temperature Ta:

    Tb = Ta + E/C
    Qgas = Ggas * (Tb - Tg)
    Qambient = Gambient * (Tb - Ta)
    dE/dt = -Qgas + piston_dissipation - Qambient

The original chamber-to-ambient exchange is replaced by Qgas. The old export
ledger no longer receives that exchange or piston damper/stop/pad dissipation;
the latter heats this body exactly once. Accumulated historical exports are
not reset. All other bank rates are unchanged. Adding the body and ambient
rates to the corrected gas/export rates gives exactly the original energy
balance, including externally supplied valve-pilot power.

Disc-friction heat remains with the existing separate brake thermal owner.
No disc-to-caliper conductance, instantaneous thermal contact or measured
seal temperature is assumed. This missing path must be explicitly chosen and
bounded before treating the model as a detailed brake assembly. The nominal
motor-stop/static-hold scenario has negligible disc friction, but fault stops
and repeated duty cannot inherit that simplification without checking it.

## Verification and retained failure

`work/n10-caliper-body-heat-tests-v2`: **11 selected tests pass**, 0.662 s,
unchanged sources. New checks cover closed-form two-capacity relaxation,
hot/cold signed exchange, separate body responses, unchanged mass/mechanical
rates, actual bank energy derivatives at two perturbations, and exact transfer
of damping heat without duplication. Invalid capacities, missing owners,
negative dissipation and nonphysical temperatures reject.

V1 remains failed: its test incorrectly expected zero bank energy derivative
while the external source supplied 8.88889 W of valve-pilot power. The corrected
test subtracts that existing source; no physical equation or error tolerance
was changed to repair the assertion.

## Next join

After the current frozen mission/refinement/replay checkpoint:

1. Add an opt-in bank parameter and explicit state layout, strict restart,
   derivative scales and signed-ledger handling to the common runtime.
2. Initialize all bodies from explicit temperatures; do not refill gas or
   reset them when reversing motion or repeating cycles.
3. Keep the ordinary bank path bit-for-bit unchanged when disabled. Require
   actual shared-RHS power closure, passive exchange and strict full-state replay.
4. Rerun the release/move/stop/hold case and its refinement with finite bodies.
   Then run reversal, application faults and repeated duty with carried stores.
5. Bound heat capacity/conductance and disc-body heat paths using the same
   part inventory; mark assumed fractions and public-data gaps explicitly.

This prepared port is not common-runtime integration, a completed cycle,
endurance evidence, a calibrated temperature prediction or hardware approval.

## Subsequent common-runtime integration

The opt-in `caliper_bank.bodies` parameter now selects this exchange in the
same bank RHS used by shared circuit/mechanical integration. The state gains
N body stores and one signed ambient export. Vessel-wall and relief slices
remain at their declared positions; neither may accidentally read body stores.
Mass, piston coordinates and mechanical heat capacities are not added again.
The existing separate friction-brake thermal capacity remains a provisional
friction owner; its relation to an actual disc/hub and the required disc/body
heat path is still uncalibrated, not resolved by this addition.

Strict restart, full-state source manifests, N04 parameter input, initialization,
signed heat quadrature and per-state temporal comparisons now include the new
fields. Initialization explicitly starts the bodies at the configured ambient
temperature. Warm continuation preserves saved energies; it does not call that
initializer. Invalid body counts, capacities and absolute temperatures reject.

`work/n10-caliper-body-runtime-tests-v2` passes **36 selected checks in 27.799 s**.
Besides derivative identities, it includes two 0.2 ms actual common-runtime
trajectories at 1e-7/1e-8 with halved maximum step and exact midpoint restart.
These short tests exercise the coupled heat state; they are not duty evidence.

`work/n10-caliper-body-service-tests-v3` passes **25 selected checks in 46.414 s**,
including real scalar-capacity observations, temperature-failure reporting,
all body-state comparison channels and named N04 inputs/restart. The earlier
v2 suite invocation fails because it named nonexistent `test_n10_bank_inputs`;
v3 uses the discovered `test_n04_bank_inputs`. No physical gate changed.
The historical reporting bug is repaired here by using one canonical scalar
checker and listing both its facade and implementation in wrapper provenance.

## Prospective complete service experiment

The isolated checkout keeps the main baseline/refinement sources frozen.
Run the identical 3 s charge / 10 s release / +0.4 m lowering sequence, with
bidirectional inlets, 1e-7 m2 inlet area and fixed-bank numerical Jacobians.
Add **99.6 J/K per caliper**, corresponding to a deliberately assumed 10%
participating fraction of 2.49 kg at an assumed 400 J/kg/K. Body-to-ambient
conductance is zero for this short candidate. Neither assumption is a measured
caliper property. Chamber-to-body conductance retains the existing 0.3 W/K.

Keep the 5400 s case budget, 120 s interval budget and all existing physical,
pressure and numerical gates. Body temperature must stay in the separately
declared conservative 263.15–373.15 K screen; no catalogue seal rating is implied.
The gas lower-temperature result is explicitly reported and remains an open
assembly issue, even if this body-temperature screen passes. No geometry,
thermal store or supply is reset between phases. Require a fresh 1e-8 repeat,
per-state comparison and saved-state replay before crediting the full cycle.

This join is implemented in the existing runtime but not yet promoted to the
main checkout or credited as a complete thermal service/endurance result.
