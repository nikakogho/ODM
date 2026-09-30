# Independent calipers in the common runtime

Status: integration in progress, not N10 completion or hardware qualification.

Checkpoint evidence: `work/n10-bank-runtime-tests-v1` passes 52 selected new/
legacy tests (210.959 s). After the service join and custom-pressure restart
repair, `work/n10-bank-service-tests-v1` passes 44 selected runtime, command,
guard, schedule and PI tests (143.274 s). Both receipts have unchanged sources
within their runs; they are different source snapshots, not a combined suite.
The standalone 17-test service/runtime/legacy-guard check also passes. The
first full service campaign, its tighter pair and isolated-tail replay now pass;
they are separate trajectory evidence, not inferred from these tests.

## First complete supported service result

`work/n10-bank-service-normal-v1` passes all declared gates at 1e-7 tolerance
with unchanged sources (1011.612 s wall time). Actual motion is 0.400605 m.
Unloading is authorized at 4.02 s, isolation at 4.32 s and completion at
5.02 s, preserving the full 0.7 s hold. Peak current is 42.168 A, maximum
recorded energy error 4.78e-9 J and maximum interval air-mass imbalance
2.78e-17 kg. Final payload speed is 0.000953 m/s; final active-disc capacity
is 251.956 Nm. These are outputs of the assumed supported plant, not ratings.

The 1e-8 case also passes in 1124.959 s. The source-bound temporal comparison
(`work/n10-bank-service-pair-v1`) passes all 25 checks across 503 common samples,
including all 50 bank channels, actual phase clocks and controller memory.
Maximum pressure difference is 0.003359 Pa, paid-length difference 1.33e-11 m
and mechanical event-time difference 3.22e-10 s. This qualifies this supported
cycle's temporal agreement, not its missing physical assumptions.
The fresh-process isolated-tail replay passes in 163.464 s across
70 intervals with an **exact all-state final match** and unchanged sources
(`work/n10-bank-service-restart-v1`). It is not yet every-phase replay.
The extended
comparison retains every independent bank state and both tank/manifold plus
all chamber pressures; 11 comparison/legacy tests pass in 0.414 s, including
deliberate stowed-side-state and pressure corruptions. Limits were declared
before the tight run; pressure comparison remains 50 Pa and valve fractions
1e-5, with mass 1e-8 kg, gas/export energy 0.001 J, piston position 1e-6 m
and piston speed 1e-4 m/s for the full-state bank comparison.

The bidirectional pair continues the actual normal final checkpoint at
5.02 s through a -0.4 m return. Both tolerances share that exact parent;
neither refills the tank, resets temperatures, clears controller history nor
starts from a new equilibrium. Each retains the predeclared 1800 s budget and
all original service/pressure/energy gates. Both return runs pass in 549.805 s
and 880.345 s (`work/n10-bank-return-normal-v1`, `...tight-v1`). Actual return
is -0.400294 m, completion at 10.05 s, with isolation at 9.35 s and the full
0.7 s hold. Their 25-check comparison passes across 504 samples, including
all bank states and controller memory; maximum chamber pressure difference is
7.90e-5 Pa and mechanical event-time difference 1.86e-9 s.

The return's fresh-process hold replay (`work/n10-bank-return-restart-v1`)
passes with an exact all-state endpoint in 180.223 s across 70 intervals.
There is now a numerically checked out-and-back supported pair without
refilling/resetting between directions, not endurance or a complete wearable
mission. Each tolerance of the return shares the same normal parent, rather
than independently reproducing its earlier prefix.

## Common-runtime unprotected inlet fault

`work/n10-bank-inlet-fault-v1` starts from the actual charged 1.2 s checkpoint,
retains all mechanical/electrical/gas stores and the instantaneous motor
request, and changes only the regulator fault. Both time tolerances stop at
`bank_manifold_overpressure` at 1.203686856 s, agreeing within 1.92e-12 s.
The active chambers are still about 54.05 kPa below their pressure limit;
chamber-only protection would miss this failure. Energy error is below
3.15e-9 J, accounted air-mass change is zero and sources are unchanged.
The paired diagnostic takes 77.802 s. The injected fault does not reset state.

This is a verified **rejected device outcome** and a 20 ms requested,
constant-motor-request probe, not a full service-controller or safe-stop
mission. Its purpose is to retain the common-runtime counterexample before
joining physical relief, not to terminate a failed trajectory and call the
device protected.

The source-bound four-panel figure in `work/n10-bank-service-figure-v3` was
rendered and visually inspected. It shows actual saved motion, each caliper's
pressure plus manifold/inlet pressure, active-disc capacity and motor current, with explicit fixed-housing
and unqualified-hardware labels. It is not a simulated free wearer animation.
Its comparison claim is bound to the displayed trajectory's hash, and all
labels/legends were visually checked after the inlet channel was added.

## Ownership and domain

### Fresh held-load fault: nominal relief rejected

`work/n10-common-relief-fault-v1` retains a new source-bound 0.2 s healthy
charging prefix with all four caliper supply valves closed and the actual
brake holding the supported 120 kg point payload. Only the regulator-fail-
open flag changes at 0.2 s. Both unprotected and nominal-relief cases fail at
the manifold pressure root. Paired root times agree within 9e-10 s, energy
and mass gates pass, and source hashes remain unchanged (296.765 s total).
Unprotected failure is at 0.201258143 s; 16 mm2 / 5 ms relief failure is at
0.204132918 s. This differs from the earlier released-caliper reference:
closed valves remove its downstream flow sink. The nominal relief is therefore
not a general protected design. A larger manifold is being screened as an
explicit physical design change, with no faster valve response assumed.

The optional finite relief port now joins the same common-runtime manifold.
It adds opening, exported mass and exported enthalpy only; no duplicate tank,
gas store or electrical supply. Healthy, stuck-open and stuck-closed states
are explicit restart/command fields. Disabled relief preserves the prior
bank law exactly. The selected 31-test integration regression passes in
86.184 s with unchanged sources (`work/n10-common-relief-tests-v1`). Tests
cover shared RHS/energy/mass, ledger indices, actual restart, fault ownership
and a short refined common-runtime interval. This is not yet a protected
regulator-failure mission. The next fresh-state campaign tests that outcome
with every inlet/chamber pressure root active, without rewriting old states.

The supported bank replaces the old aggregate piston and valve. It contains
one finite tank, one manifold, regulator opening, four independent gas/piston
records and four finite valves. There is **no battery in the bank**: pilot
power draws from the common electrical bus. Only the active disc's two
calipers contribute braking capacity; the stowed side still owns its air,
power and heat when commanded.

Housing position and orientation must be fixed for this finite-flow join.
The sealed moving single-piston join remains separately tested. Neither
permits omission of gas momentum in a free-body finite-flow mission.

Pressure guards stop at the configured caliper inlet/manifold or individual
chamber maximum (default 100 psi gauge from the PFS47 drawing). The separately
rated high-pressure tank is not compared with the caliper limit. A stop is
not a relief mechanism, burst prediction or safe outcome. Checking chambers
alone misses an excessive inlet while valves are shut.

## Next common service campaign: prospective contract

Reuse the existing supported 120 kg point-payload bench, compliant cable,
physical circuit/loss/thermal state, sampled-integral reference controller,
stiff solver and friction-event joins. No second solver or new exact-state
controller. The housing support and one-cell cable reduction stay explicit.
This is not a 120 kg wearer plus the complete moving equipment.

1. Bind four individual PFS47-derived caliper laws; retain the former 0.35
   friction assumption rather than gain extra torque from the bank's default.
2. Preload before release. Require each active caliper's clearance and at least
   85 psi chamber pressure, zero actual capacity and the open brake mode.
   Reserve a declared one-second release interval for finite filling; do not
   precharge chambers or erase the regulator transient to meet old timing.
3. Run the unchanged 0.4 m / 1.5 s motion, 0.9 s settling, actual holding-margin
   and isolation guards, and full 0.7 s isolated hold. Retain the transfer
   allowance and actual clocks. The clutch is still ideal and separately open.
4. Stop at inlet/chamber overpressure or bus overvoltage; failed release
   inhibits movement. Do not retry a retained physical limit as nominal.
5. Preserve global physical energy (1e-5 J), gas mass (1e-10 kg), 100 A current,
   5 mm final position, 0.01 m/s final payload speed and 1 mm hold-drift gates.
   Require the existing 10 ms stop-window and a complete output time grid.
6. Qualify normal and tight time runs (1e-7 and 1e-8), mechanical event brackets
   (1e-8 and 5e-9 s), and a saved-state/controller-memory replay. Numerical
   agreement and successful service remain separate verdicts.

First run a single nominal direction before duplicating long campaigns.
Use the existing 1800 s case review ceiling; a failure prompts diagnosis, not
automatic repeated runs. Carry the actual final state into retrieval/reuse
only after the first pair and restart pass. Then test independent blocked
exhaust, unequal calipers, shared-bus loss, depleted supply and protection.

The complete package inventory, finite clutch, moving bank/flow, relief join,
wear/endurance and final coupled missions remain open. Historical passes are
not retroactively evidence for the new bank.
