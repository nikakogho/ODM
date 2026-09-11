# Articulated dual scenario-file checkpoint

The runner `scripts/run_twin_articulated_scenario.py` accepts complete explicit
SI/radian inputs: cable geometry, two outlet positions, material and rotating
storage properties, body segment masses/inertias/joints, strap/contact/routing
and soft cone parameters, line/common environments, two drives, receivers,
complete initial state, timed commands, timestep, horizon and section provenance.
It rejects duplicated person mass in the cable model, mismatched environment
models, unknown fields, missing sections and attempted loss of hybrid history.
Continuation uses the separate complete source-bound restart.

This is an experimental contract, not final R30 closure or measured hardware
data. Version 2 now permits complete, independent line models: different cable
meshes, stiffness, density, length, diameter, drum width/radius/offset/axis and
hook mass. Shared body mass, inertia and gravity must match exactly; those
contributions are assembled once. Version 1 inputs remain readable as the
explicit equal-line case. Old source-bound restarts still require their old
sources; input compatibility does not override restart integrity.
The scenario horizon is deliberately bounded to 1 s until longer duty is tested.

## Continuous verification

`work/r26-articulated-eight-v1` contains eight 40 ms runs: capture, second-line
miss, second-line weak receiver and isolation, each at dt=1e-4 and 5e-5 s.
All complete with unchanged sources and retained restart packets. The fixed
checker verifies matched physical inputs, final topology, event time, complete
coordinate/rate/circuit differences and physical/numerical energy ledgers.
Its strengthened `assessment-v2.json` passes all four pairs. Worst rate
difference is 1.704e-7; largest run energy discrepancy is 6.569e-7 J.

The 120 kg articulated body is present, but these launch cases use zero gravity
and EA100 N. They do not demonstrate useful-range retrieval or full-weight lift.
Weak-receiver and miss trajectories coincide after immediate weak attachment
failure, as expected in this ideal law. The stored elastic release is then zero;
this is not evidence for a nonzero-energy fracture event.

The full experimental regression in
`work/r26-articulated-duty-enabling-regression-v1` passes **275 tests** without
failures, errors, skips or source changes. Earlier 267-test and 261-test reports
are retained separately. No counts are combined with production regression.

## Additional full-weight limit

An independent vertical equilibrium has 120 kg articulated person, 40 kg carried
mass, two EA2.5 MN cables and assumed symmetric straps/receivers. Analytic
receiver force is 792.893 N per line; each strap carries 588.6 N. The actual
coupled brake reaction is 44.2163 N m per line. One/two/four-cell tests hold with
50 N m numerical capacities and reject 10 N m. This is a static reaction test,
not a selected brake rating or dynamic safety factor.

![Static fixture](../work/r13-supported-articulated-dual-v2/equilibrium.png)

The drawing shows model points and attachment offsets, not manufactured shapes.
No anatomical fit, pressure, fall arrest or real attachment strength follows.

## Unequal-line checkpoint

Three tests check unequal line indexing, shared mass ownership, geometry,
current/hybrid refinement, full input roundtrip, restart and v1 input reading.
The full regression in `work/r30-unequal-lines-regression-v1` passes **278 tests**.
Component construction is cached for immutable model inputs; no equations or
loads are altered by that cache.

The continuous 40 ms unequal case has one cell on line 1 and three on line 2,
different material/storage parameters, and different rotor axes. Its first
1e-4 versus 5e-5 s comparison **fails** the unchanged 1e-5 rate bound:
observed 1.530e-5. The next 5e-5 versus 2.5e-5 s pair **passes**, with 7.609e-6
rate difference. Both reports are retained under `work/r26-unequal-launch-v1`.
This is a finite timestep comparison, not spatial convergence or a declaration
that the coarse case was acceptable. The independent pair-checker has one
additional focused negative test, not yet included in the 278 count.
