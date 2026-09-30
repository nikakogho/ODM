# Finite vessel-wall heat and charging restriction

Question: can the candidate air system stay below the catalogue 373.15 K
medium-temperature limit without assuming instant cooling, and still release
its four calipers? The old adiabatic charging transient fails that limit.

The optional bank wall model owns two wall energies (tank and manifold) and
one signed ambient export. Gas remains in the existing bank. For each vessel,
`Q_to_gas = G_gas * (T_wall - T_gas)` and
`dE_wall/dt = -Q_to_gas - G_ambient * (T_wall - T_ambient)`.
Wall temperature comes from finite stored energy/capacity, not a reset.
The old tank/manifold ambient paths are rejected when finite walls are enabled.
Chamber heat paths are unchanged and separately owned. No cooling term is
also added to the old gas heat-export ledger.

This is already joined to common bank RHS, energy, signed-ledger quadrature,
input construction and strict restart. Relief indices no longer depend on
being the last three states. Twenty focused tests pass in 57.474 s with
unchanged sources (`work/n10-gas-wall-tests-v1`), including analytic two-body
thermal relaxation, passive signed exchange, disabled-path exact parity,
actual shared-RHS energy/mass, relief ledger/scales, bank inputs and restart.
Old source-bound traces are still old traces. Old parameter records lacking
the explicit optional `walls` field are not silently migrated or replayed.

## Prospective screen

`python -m work.n10_wall_charging_screen --output FRESH_DIRECTORY`

Seven candidates compare the original maximum regulator area with a tenfold
smaller **permanent** restriction, and 0 / 0.05 / 0.5 / 5 W/K wall conductance.
The restriction bounds healthy and failed-open flow alike; no fault-only
software action is assumed. Effective wall capacity uses 10% or 100% of the
known dry vessel masses times an assumed 400 J/kg/K. Those conductances,
participating fractions and heat capacity are hypotheses, not identified
part properties. Wall-to-ambient cooling is zero for this short screen.

One continuous supported-bank trace charges for 1 s, commands release until
2.5 s, applies until 3.5 s, then applies regulator fail-open for 0.1 s with
all caliper supplies closed. No reservoir, wall or export state is reset.
Four independent finite valves use a declared external 50 V source; their
actual pilot work is subtracted in the total-energy audit. No battery or
mechanical wearer is represented by this screen.

Two tolerances (1e-7/1e-8) also halve maximum step (10/5 ms). Gates include
1e-5 J energy, 1e-10 kg mass, separate per-unit state checks, 1e-5 s terminal
clock difference and 0.05 K sampled-peak agreement. Inlet and each chamber
retain physical pressure stop events. Temperature maxima are sampled at
accepted knots and 5 ms observations, not claimed analytic extrema. All gas
temperature channels, including chambers, are conservatively compared here.
Release pressure must exceed 85 psi gauge throughout the sampled final 0.5 s
of release. A numerical pass alone is not a design pass.

Each run has a 90 s ceiling; the campaign has 900 s. Failure to complete is
retained and triggers a cost review. This screen selects or rejects thermal/
flow hypotheses; it cannot certify a vessel or identify its heat transfer.

V1 baseline hits its 90 s ceiling before producing a completed run. The
pending tighter repeat was interrupted, not credited; no other case was run.
Its default numerical Jacobian did not reuse the physically scaled central
derivative already used by the successful supported-bank campaigns. The next
bounded method comparison restores that existing derivative, with unchanged
physical parameters and acceptance limits, and adds fail-fast reporting.
This failure is retained in `work/n10-wall-charging-screen-v1/aborted.json`.

V2 uses that existing central derivative, retaining the scalar absolute
tolerance and all physical gates. The adiabatic pair completes and passes
every declared numerical comparison; release and pressure survive, but gas
temperature fails. The first weak-cooling run also completes; its tighter
repeat hits the 90 s budget. The campaign correctly stops rather than running
the remaining unqualified cases. Total 293.851 s; sources unchanged.
Three screen-tool checks pass in 1.074 s. Their first version wrongly assumed
flow was exactly proportional to orifice area; the retained failure exposed
the existing viscous-radius effect. The corrected check verifies monotonic
restriction and identical healthy/fault area use, without changing physics.

Next bounded cost question: all four actuators in this screen have identical
initial states, controls, gravity and constitutive parameters. Exact symmetry
can eliminate three duplicate chamber/valve state blocks while reconstructing
the same full bank for every RHS evaluation. It must reject asymmetric data
and agree with full-state rates/energy before use; it is not an approximation
or a license to apply this reduction to one-sided faults or moving mounts.

The exact symmetry algebra passes five focused new/legacy checks in 1.179 s,
including 1/2/4-caliper rate/energy equality and rejection of every asymmetric
chamber/valve field. Its first energy-derivative test used an unresolved 1e-8
finite difference; two resolvable steps (1e-6 and 1e-7) pass the unchanged
power gate. Both test receipts are retained. Nevertheless the symmetric
full-cycle run also hits the 90 s ceiling during application, so it is not
adopted as a proven speedup or a qualified trajectory.

Do not continue method tuning for the thermal design question. The next
screen separates **closed-caliper charging plus regulator fault** from release/
application. It can reject hot charging quickly but cannot credit release
performance. A surviving thermal candidate still needs the full common
runtime cycle. This is a smaller falsifiable scenario, not a waiver of the
failed full-cycle or a claim that cooling has repaired brake dynamics.

## Closed-inlet charging results

The first narrowed full-state reference still times out in the tighter healthy
charge (`work/n10-wall-closed-charging-v1`). Its exact original driver is
archived there and matches its protocol SHA-256. The next calculation removes
only the analytically stationary chamber/piston/valve coordinates. It evaluates
the same full bank law at every call and checks omitted rates against roundoff;
it cannot accept release, leakage, changed chamber state or nonzero gravity.
Two focused tests pass in 0.844 s, including 30 reservoir states checked
against independent tank/manifold mass and enthalpy equations.

`work/n10-wall-closed-charging-v2` completes three full paired charge/fault
cases in the original thermal/pressure/numerical gates. Their sampled manifold
peaks are 394.14 K (adiabatic), 393.27 K (0.05 W/K), and 390.43 K (0.5 W/K).
All fail the 373.15 K temperature screen despite surviving pressure. Calipers
remain at ambient and brake release is **not exercised**.

The 5 W/K fast-flow baseline reaches 369.534 K and survives its fault, but
its tighter repeat times out during the fault phase. That promising result is
not a paired pass. The campaign stops at 307.951 s with unchanged sources.
The already declared tenfold-restricted candidates are the next distinct
design question; no tolerance or acceptance limit is relaxed to qualify the
failed fast-flow pair.

The common-runtime comparison tools have also been extended for wall stores:
relief mass/opening indices must remain at their owned location rather than
being mistaken for the last wall-energy states. Nine selected fault/service
comparison tests pass in 2.843 s. Their retained initial test failure was an
opening test accidentally applied to a newly appended wall slot, not a physical
simulation failure. Changed model parameters cannot be paired as one experiment.

## Restricted-flow charging candidate

All three separately declared restricted-flow pairs complete in **26.988 s**
with unchanged sources (`work/n10-wall-restricted-charging-v1`). Every energy,
mass, phase-clock, per-state and sampled-temperature refinement check passes.
The 0.05 W/K case still fails temperature. The 0.5 and 5 W/K cases pass the
373.15 K sampled gas screen and survive the 0.1 s failed-regulator interval.
This uses a permanent tenfold reduction in maximum flow area, not a magical
controller acting after the regulator fails. Effective wall capacity remains
only 10% of dry mass times the explicit assumed heat capacity.

These are conditional **charging candidates**. They have not demonstrated
release speed, full cycles, an actual restriction coefficient/thermal response,
free-body gas mechanics, endurance or hardware suitability. The next test
must restore finite caliper release/application, with no reset of gas or wall
states; inadequate release pressure is a design rejection, not a numerical bug.
