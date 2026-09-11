# R13 full-weight static reference — not an integration seal

An independently constructed vertical equilibrium now exercises the actual
variable-material cable/chassis/person model at EA = 2.5 MN and normal gravity.
The configured person is 120 kg and carried dry mass is 40 kg. Stored/deployed
cable and hook mass are included. A central elastic strap supports the person;
the ideal receiver supports the complete assembly. The brake constrains payout.

For the current provisional drum geometry at 2 m payout:

- Strap force: **1177.2 N**.
- Receiver force: **1577.69325 N**.
- Effective drum radius: **56.09005 mm**.
- Assembled static brake reaction magnitude: **88.25653 N m**.

Thus the old 10 N m setting used in the zero-gravity 100 N investigation is
insufficient for this fixture. A 100 N m numerical capacity permits the static
step; this is not a hardware selection, safety factor, dynamic stopping rating,
thermal rating or evidence that such a component fits the wearable design.

Analytic cell tensions include half-cell nodal weights and match the discrete
model. Across 1, 2, 4 and 8 cells, maximum assembled force residual is 6.38e-9 N;
the brake torque agrees to sub-nanonewton-metre numerical differences. Evidence:
`work/r13-supported-weight-equilibrium-v1/summary.json`.

The first test used a uniform 2e-7 m/s2 acceleration threshold and failed at
four cells (7.03e-7 m/s2). The corresponding imbalance is only 2.79e-9 N:
gram-scale nodal inertia amplifies double-precision coordinate/strain
cancellation. The revised equilibrium test explicitly checks a 2e-8 N force
residual and its inverse-mass acceleration bound, rather than relabeling the
original acceleration threshold as passed. Eight-cell acceleration residual is
3.02e-6 m/s2 and remains reported. No solver or material parameter was changed.

Tests also check short actual-current static holding, under-capacity rejection,
energy, and independently editable person/carried mass and axial stiffness.
This axis-aligned central-strap fixture does not establish rotational stability,
harness fit, dynamic launch, braking after a fall, retrieval or full travel.
Those remain separate open integration tasks.

## Short full-stiffness release/hold integration

With EA = 2.5 MN, the implicit candidate now advances this equilibrium for
20 ms. A 100 N m capacity retains it (maximum coordinate change 8.88e-16 and
rate 1.65e-11). A 10 N m capacity releases into slip, paying out about 49.50 mm
and dissipating 8.82766 J at the brake before a zero-slip transition near
17.79 ms. The chassis initially responds to the loaded strap and the receiver
spring recoils; payout is not equal to person descent. This is not a fall-arrest
or a useful retrieval result.

The under-capacity run and half-step repeat pass fixed state, heat, energy and
event checks: maximum rate difference 1.01e-6, brake heat difference 3.72e-9 J,
energy discrepancy 3.50e-10 J. Evidence:
`work/r13-supported-release-assessment-v1/summary.json`. The source-frozen suite
including the checker and twin restart now passes 230 tests, no failures/errors/
skips, in 108.80 s (`work/r26-restart-weight-regression-v1`).
