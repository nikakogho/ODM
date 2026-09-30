# Finite release-air design review

The three successful PI-controlled cycles are conditional numerical results,
not evidence that the catalogue calipers fully release. The actual sampled
chamber gauge-pressure minima are 535.47, 496.68 and 466.49 kPa; all 241
motion/settling samples in each cycle are below the stated 586.05 kPa release
pressure. The assumed spring model predicts clearance, which does not replace
the manufacturer's condition. The audit is in
`work/n10-release-pressure-audit-v1`; no historical numerical pass is erased.

## Public component evidence and ambiguity

The [PFS47 drawing](https://cdn.wcbranham.com/files/PFS47_Series_DimPrint021709.pdf)
was rendered and visually reviewed. It states 85 psi release, 100 psi maximum,
and 10 cubic inches of air to retract. The latter's reference pressure is not
specified. It also restricts the caliper to emergency stopping and holding.
No routine friction-descent duty or arbitrary higher chamber pressure is allowed.

A [Festo LR-1/4-D-MINI regulator](https://ftp.festo.com/public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_GB/159625.pdf)
is a plausible public comparator: 16 bar maximum input, 0.5--12 bar regulated
range, 0.2 bar maximum hysteresis and 350 g mass. The downloaded first page was
visually checked. Its nominal flow listing is not a guaranteed transient
response, droop or fault-protection specification. It is not selected/purchased.

The [CRVZS reservoir family](https://www.festo.com/media/catalog/202729_documentation.pdf)
lists 16 bar operation and discrete reservoir sizes/masses. Primary web PDF
text was available; direct downloads were denied. This source limitation is
retained in `simulation/configs/n10-air-supply-source-contract.json`; no local
family PDF or visual table verification is claimed.

## Reproducible bounded sizing

Command: `python -m scripts.n10_air_supply_sizing --output <fresh-folder>`.
Five independent/limiting tests pass in `work/n10-air-supply-sizing-tests-v1`.
The calculation uses 14 bar initial gauge, 7.35 bar minimum upstream gauge,
20% low reservoir volume, both isothermal and adiabatic rigid-tank blowdown,
and both free-air and pressurized-volume interpretations of the drawing.
These are screening assumptions, not a supplied design or charging procedure.

Source correction after visual review: the 5 L catalogue tolerance is +/-10%,
not +/-20%. The uniform 20% reduction in this historical calculation is an
extra conservative engineering allowance for 5/10/20 L. The 4 L simulated
case is retained unchanged; it is not relabelled as the nominal 5 L geometry
or a manufacturer tolerance. Archived 2017/05 pages give 2 L +/-10%, whereas
the 2026 family footnote groups its G1/2 connection with +/-20%; retain the
larger reduction for that comparator until the revision is resolved.

For four calipers, the larger consumption interpretation plus a 25% allowance
requires 6.278 litres of ambient-equivalent air per complete release:

| Reservoir | Tank + regulator + nominal air only | Adiabatic complete releases | Isothermal complete releases |
| --- | ---: | ---: | ---: |
| 2 L | 2.067 kg | 1 | 1 |
| 5 L | 4.020 kg | 3 | 4 |
| 10 L | 6.987 kg | 6 | 8 |

Valves, relief protection, sensor, lines and mounting remain additional.
The existing 1 kg supply allocation is therefore not established for repeated
dual-drive use. A 25% allowance does not certify leakage or replace explicit
hose consumption. Two-caliper one-line cases and the smaller interpretation
are also retained in the 28-row report `work/n10-air-supply-sizing-v1`.

An assumed 6.35 bar setpoint, 0.2 bar hysteresis and a further 0.2 bar
droop/creep allocation gives 5.95--6.75 bar gauge: inside the stated release
and maximum bounds. Only hysteresis is catalogue-supported. Regulator
fail-open can exceed the caliper maximum; ordinary regulation is not relief
protection. The pressure margins, dynamics and shared consumption must be
tested before replacing the old supply in a physical mission.

## Decision and next bounded work

Do not extend the old supply into a hardware-meaningful endurance claim.
Finish the controller's declared loss/direction checks as numerical checks.
Compare finite regulated supply against an electrically released holding-brake
alternative before committing to a heavy air package. Do not silently swap
actuators into old passing histories. No cheapness or manufactured-BOM pass.
For the regulated candidate, own one upstream reservoir, one downstream
manifold, independent chambers and finite regulator/valve response; retain
mass/enthalpy and fail-open/exhaust-blocked/low-supply outcomes. The moving
housing proof is separate from this supported supply reference.

## Finite regulated reference checkpoint

`python -m scripts.run_n10_regulated_supply --output <fresh-folder>` now
advances one finite high-pressure reservoir, one manifold and four independently
moving caliper chambers. The candidate uses 4 L actual volume (the 5 L size at
the conservative -20% volume assumption), 14 bar initial gauge and a 6.35 bar
regulated target. The regulator's 2 ms area response and flow coefficients are
explicit modelling assumptions, **not measured Festo performance**. Branch
valves remain ideal commanded switches in this particular reference.

`work/n10-regulated-supply-reference-v2` completes six trajectories in 269.74 s:
healthy, one blocked exhaust, and regulator fail-open, each at 1e-7 and 1e-8.
All paired numerical checks pass with unchanged sources: energy error below
9.47e-8 J (gate 1e-5 J), mass error below 4.31e-16 kg (gate 1e-10 kg), paired
state and event gates. The earlier v1 serialization failure is retained.

- Healthy: three 1.5 s release / 1.5 s apply cycles; release-window minimum
  gauge pressures 632.864, 633.351 and 632.927 kPa exceed the 586.054 kPa
  catalogue release condition. Final pad force is 4557.88 N per caliper.
- Blocked exhaust: that caliper ends with **zero pad force**; the other three
  apply. Passing release-pressure and numerical checks does not make this a
  fault-safe brake assembly. The fault is not repaired by the regulator.
- Regulator fail-open: the trajectory terminates at the caliper's 100 psi
  maximum. It is a failed design case, not a simulated protected continuation.

These are supported actuator-only traces, not a moving person/disc, repeated
mission endurance, calibrated regulator or joined finite-bus valve result.
Relief capacity/response, independent exhaust/load-path redundancy, valve lag,
actual usable reservoir endurance and updated mass/packaging remain open.

## Internal-mass integration preparation

The owned piston port replaces the piston's frozen point contribution in the
existing inventory instead of adding its mass twice. Six new condensation
checks and nine existing piston/supply checks pass in
`work/n10-internal-condensation-tests-v1` (15 tests, 0.43 s). Independent full
mass-matrix/saddle solves check acceleration, constrained acceleration and
impulse recovery. Internal piston velocity must change during a housing
impulse; projecting only the outer velocity violates internal momentum.
Nonzero-target impulse work is signed work, not automatically dissipated heat.
This port is preparation for the common runtime, not an already-completed join.

The numerical pressure-limit root for the fail-open case is 0.409104 s.
The saved-state figure is `work/n10-regulated-supply-figure-v2/regulated-supply.png`;
it distinguishes trapped pressure from pad application and does not draw a
trajectory after that root.

Public relief-valve research found the
[Parker P3RA102BP catalogue](https://www.parker.com/content/dam/Parker-com/Literature/Literature-Files/pneumatic/Literature/FRL/0700P-E_E-Precision-Regulators.pdf),
pages E22--E23: a pressure-operated vent with a nominal 40 SCFM rating at
100 psig and a published pressure/flow curve. That nominal point does not
establish protection below the caliper maximum or against the regulator's
worst failed-open flow. Direct download was denied and the web screenshot
timed out, so the curve was not visually qualified or digitized. No particular
relief model, pressure setting or response time is selected on that basis.
The catalogue also prohibits a bottled-gas connection; applicability to the
proposed compressed-air reservoir arrangement must not be presumed.

## Conditional relief sizing result

`work/n10-relief-sensitivity-v1` retains the charged healthy state at 1 s,
then applies regulator fail-open while commanding release for another second.
The relief has explicit finite opening response, flow area and separate mass/
enthalpy exports. Five cases at two time tolerances pass numerical comparison,
energy/mass gates and event localization in 19.79 s. Ten focused tool checks
pass with unchanged sources (`work/n10-relief-tool-tests-v1`).

**Correction: the historical pressure event checked chambers, not the inlet.**
The original receipts are retained, but their chamber-only envelope must not
be used as complete caliper protection evidence. The source-bound retrospective
audit `work/n10-relief-inlet-audit-v1` reconstructs pressure independently from
the saved gas states and checks the saved display values at both tolerances.
Three focused tests cover missed inlet failure, invalid data and the distinction
between clear samples and a continuously qualified envelope.

At the provisional 650 kPa crack pressure / 30 kPa full-opening band:

| Conditional relief | Peak chamber gauge kPa | Peak saved inlet gauge kPa | Corrected finding |
|---|---:|---:|---|
| 16 mm2 / 5 ms | 662.290 | 677.810 | Below 689.476 kPa in saved samples only |
| 16 mm2 / 20 ms | 662.348 | 714.524 | Rejected: inlet overpressure |
| 8 mm2 / 5 ms | 674.159 | 695.021 | Rejected: inlet overpressure |
| 1 mm2 / 5 ms | 689.476 | 915.615 | Rejected; old chamber stop occurs too late |
| Stuck closed | 689.476 | 985.573 | Rejected; old chamber stop occurs too late |

The first observed inlet exceedance is at 1.005 s for slow/undersized/closed
and 1.006 s for small. These are 1 ms observation times, not refined crossings.
Post-limit portions remain diagnostic failed trajectories, not allowable use.
The next protection campaign must root-find inlet and every chamber boundary,
including when finite supply valves are shut. The current common bank already
has those stops; stops are not physical pressure relief.

This leaves only the nominal sampled candidate to investigate, not a qualified
Parker/Festo product fit, actual drilled area, measured transient guarantee,
all fault timings, full endurance, or complete protection architecture. The
regulator's assumed maximum area is still a key uncertainty: a relief that
handles this model's inlet can fail against a higher real failed-open flow.
The relief must also join finite valves, battery, hardware inventory and free-
body exhaust mechanics; none of those is inferred from this supported screen.

### Corrected pressure-event replay

`work/n10-relief-all-pressure-events-v1` reruns the same five paired cases with
separate terminal roots for the inlet and each chamber. All numerical pairs,
energy and mass checks pass with unchanged sources in 4.580 s; eight focused
tests pass (`work/n10-relief-pressure-tests-v1`). There is no pressure clamp.
The physical outcomes differ: only nominal completes. Its peak accepted-knot/
saved inlet pressure is 678.012 kPa, higher than the 677.810 kPa at the old
1 ms samples. Slow/small/undersized/closed terminate at the inlet limit at
1.004593874 / 1.005114729 / 1.004356565 / 1.004304614 s, respectively. Paired
event times agree within 1.49e-10 s. The nominal scenario is evidence for this
specified supported relief law only, not unknown hardware or all fault timings.
The old receipts and source versions remain unchanged in git history.

## Finite valves and finite electrical supply

`work/n10-actuated-supply-reference-v1` completes healthy, one blocked exhaust
and actual battery-disconnection pairs in 850.42 s. Each owns one finite bus,
one battery, four valve-area states/pilot-heat records and the independent gas
bank. Thirteen focused tests pass (`work/n10-actuated-supply-tests-v1`). The
largest energy residual is 1.79e-7 J against 1e-5; all mass and paired state
gates pass with unchanged sources. This is still a supported actuator reference,
not yet a person/disc mission or a relief-integrated test.

Healthy release-window minima are 632.842, 633.255 and 632.778 kPa gauge; all
exceed 586.054 kPa. A blocked exhaust still leaves its pad force at zero while
the other three apply. Numerical agreement has not repaired that fault.

With release still commanded, battery disconnection at 1.0 s does **not** erase
the 0.01 F bus's energy. The first 10 ms-grid sample below 24 V is 2.09 s;
all four pads first exceed the diagnostic 1 kN level at 2.59 s. Final bus
voltage approaches the assumed 20 V pilot dropout. Both time tolerances agree
on those sampled observations. They are not precisely localized switching
times or proof of adequate stopping torque. Loss of battery connection, loss
of control power, and an explicit brake-apply command must remain distinct.
The holding/load-transfer controller cannot rely on instantaneous application.

The common-runtime bank join must consume that runtime's actual bus power,
not bring this reference's separate battery along. Only the active disc's
calipers contribute braking torque. The remaining joins are specified in
[next actuator joins](n10-next-actuator-joins.md).
