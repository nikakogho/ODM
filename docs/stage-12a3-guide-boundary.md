# Stage 12A-3: stationary guide constraint and required contact work

## What changed physically

Previously, the interface between the finite taut spans was free to move in
space. The new boundary holds both span endpoints at a fixed guide location
without overwriting their reconstructed positions. Incoming elastic-wave
characteristics are solved so the physical cut velocity is zero:

```text
material velocity v + material cut rate w * stretch lambda = 0
```

Two straight spans may now have different fixed world directions, including
a 90-degree turn. Their geometry is still axial 1D on each side; a vector
reaction is calculated at their junction. This is not a 3D flexible bend or
contact patch. The outer physical ends are fixed in these benchmarks.

For normal `n = +1` on the feed span's right boundary and `n = -1` on the
active span's left boundary, the outgoing characteristic is
`z = v - n*c*(lambda-1)`. The constrained state is:

```text
lambda_guide = (c - n*z) / (c + n*w)
v_guide = -w*lambda_guide
```

Only the incoming wave is adjusted. The outgoing wave from the evolving
cable is preserved. Slack states and near/supercritical reference feed
`|w| >= 0.9*c` are rejected as outside this solver's declared regime.

## Reaction and power, without a free actuator

The reaction includes both cable tension and momentum transported around
the turn. The implementation audits the vector momentum of both spans
against outer-end forces plus guide force. The force on the guide is the
opposite of its contact force on the cable.

A static 90-degree toy turn at 3 N tension gives `(3,-3,0) N` contact force
on the cable. With uniform material transport, the inertial correction is
nonzero. The test at reference speed 0.2 m/s, stretch 1.03 and reference
density 0.2 kg/m gives a 0.00824 N correction per affected component.

A stationary guide point does **not** mean all contact power is zero:
cable material moves through it. For prescribed feed, unequal boundary
states can require positive supplied power or energy absorption. The model
reports required contact power from tension work and kinetic/strain-energy
transport. It does not declare an unspecified passive guide or motor able
to supply that power. Actuator/friction feasibility stays false.

## Two separate campaigns

### Prescribed feed: driven-guide requirement

Both initially uniform spans evolve while their material cut follows a
0.2 mm-amplitude cycle over 0.04 s. The reference inventory is 1 m, total
mass 0.2 kg, EA=100 N and initial strain 3%. These are toy values, not a
rope selection. Spatial refinements use 16/32/64/128/256 cells per span.

All eight campaign gates pass. Between the finest two resolutions, peak
reaction changes by 0.01627%, and the mean absolute power-waveform difference
is 0.2132% of the finest peak absolute power. Position/speed constraint,
momentum and energy-audit residuals remain below 1e-10 in their corresponding
SI units. Numerical energy loss is reported separately and decreases with
refinement; it is not physical damping.

An additional 5,000 seeded boundary states check characteristic preservation
and the stationary-guide condition, with maximum residual below 7.78e-15.

### Ideal frictionless guide: solved feed

A separate experiment removes the feed prescription. For a massless ideal
frictionless point guide with the same material law on both sides, equal
stretch/tension and zero physical guide velocity select:

```text
w = -v_common / lambda_common
```

The common state comes from the outgoing waves of both spans. Thus material
feed responds to the evolving cable, rather than an imposed schedule. The
interior-wave coupling is unchanged, while the local material cut advances
to keep the guide fixed in space.

This benchmark starts a 1 mm standing displacement wave and compares the
solved material cut to the root of the independent exact standing-wave
position equation at the fixed guide location. All seven gates pass. At
128 cells per span, cut error is 14.60 micrometres and maximum position error
is 15.04 micrometres. Maximum required guide power is 2.84e-12 W, consistent
with zero at rounding scale. Position and cut errors decrease with refinement.

Continuing the finest run to 0.12 s produces two autonomous feed reversals
without prescribing their timing. Final position error is 25.67 micrometres,
below the frozen 100 micrometre long-cycle bound, while required guide power
remains below 2.84e-12 W. No reversal command or state reset is inserted.

The driven and passive cases have different inputs and initial conditions;
their plots are not a controlled actuator comparison.

![Guide power and solved feed](../simulation/results/stage_12a3/guide/guide-boundary.png)

## Scope and next work

Seven focused tests cover characteristic preservation, static and moving
corner loads, stationary geometry, vector momentum/energy, nonzero required
work, straight-path reduction and rejected slack/supercritical/invalid states.

The passive closure currently lives in its explicit experiment driver. It
still needs promotion into the restartable world and source-bound snapshot
contract. This checkpoint does not claim the previous restart tests cover
new guide dynamics automatically.

The guide remains a zero-size massless idealization with fixed directions.
Finite bend radius, wrap/friction, contact compliance, wear/heat, guide
strength, wound storage, rotor inertia, motor/brake dynamics and body motion
are not represented. A frictionless limit establishes an equation check,
not that a real roller or eyelet has zero loss. No person timeline is enabled
and no hardware prediction is validated.

Next: restartable passive-guide integration, then finite-radius/friction or
drive boundary dynamics with explicit power constraints. Slack/3D and the
real-data validation track remain open.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_guide_boundary -v
python simulation/scripts/run_stage12a3_guide.py
python simulation/scripts/check_stage12a3_passive_guide.py
.venv-reports/Scripts/python.exe simulation/scripts/render_stage12a3_guide.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/guide_verification --workers 4
```

Results: `simulation/results/stage_12a3/guide/summary.json` and
`passive-guide.json`; each records source hashes and explicit scope flags.

Full repository regression: **763 tests passed** in 431.1 seconds, with
zero failures/errors/skips, exact test-ID coverage and unchanged source files
during execution. Logs and manifest are under
`simulation/results/stage_12a3/guide_verification/`. The saved figure was
visually checked and all campaign/figure source hashes were verified.
