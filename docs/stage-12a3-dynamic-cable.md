# Stage 12A-3: fixed-material dynamic cable benchmark

This is an isolated numerical benchmark, **not the completed Stage 12A-3 or an
enabled replacement for the supported person/drive simulation**. The overall
remaining effort is assessed in [overall-work-left.md](overall-work-left.md).

## What is now implemented

Internal cable nodes have mass, 3D positions and velocities and evolve under
the selected axial cable force law and gravity. Both endpoint positions,
velocities and accelerations are supplied by an explicit test driver. These
prescribed boundary motions are legitimate benchmark inputs, not a shortcut
that prescribes a person's motion in the final simulator.

The benchmark includes endpoint half-node masses. Dropping them would make
the cable's total mass change with mesh density. For a uniform rest segment
length `ds`, internal masses are `rho * ds` and endpoint masses are half that.
The boundary actuator reaction is:

```text
F_boundary = m_endpoint * (a_endpoint - gravity) - F_cable_at_endpoint
P_boundary = F_boundary dot v_endpoint
```

Energy includes all node kinetic energy, gravitational potential and cable
strain energy. Boundary work and damping are integrated alongside the state
with the same RK4 stages. Linear and angular momentum are checked against
integrated external forces and moments. This is fixed-material mechanics: no
mass or strain energy enters/leaves through payout yet.

Both legacy and candidate slack laws remain explicit options. The benchmark
default is the **candidate**, not a silent change to the old force kernel or
main timeline. The earlier endpoint wrapper still defaults to legacy behavior.

## Damping and numerical resolution

The input `axial_viscosity_n_s` represents an axial material-viscosity product;
the per-segment dashpot is `etaA / ds`. Holding a dashpot coefficient fixed
per segment while changing mesh density would change the physical model.
The series-equivalent dashpot is tested to be mesh independent here.

This does **not** establish that the existing reduced cable damping can be
interpreted as distributed material viscosity. The actual rope's damping,
termination losses, slip and hysteresis require separate evidence.

A conservative explicit timestep screen uses both axial-wave and viscous
timescales. It rejects oversized steps; it is not a guarantee of transient
accuracy. The important distinction is between:

- timestep convergence at a fixed mesh;
- spatial mesh convergence at suitably small timesteps;
- physical validity of the constitutive model and inputs.

Passing one does not establish the others.

## Benchmark cases

All current parameters are toy quantities: 1 m rest length, EA = 100 N,
density = 0.2 kg/m, and viscosity product = 0.01 N s unless disabled. They are
not a selected rope or a 120 kg lifting prediction.

1. **Small axial oscillation:** 2% pre-extension, 1 mm sine-mode perturbation,
   fixed endpoints and no damping. Numerical motion is checked against the
   independent discrete chain solution; its mode frequency must approach the
   continuum result as the mesh is refined.
2. **Freefall:** slack cable and both endpoints follow constant gravitational
   acceleration. All masses must fall together, with zero boundary work and
   conserved mechanical energy.
3. **Curved 3D cable:** moving endpoints and gravity check energy, linear
   momentum and angular momentum beyond a collinear special case.
4. **Slack pickup:** separation increases smoothly from 0.95 to 1.05 m over
   0.1 s, then holds to 0.15 s. Both force laws are compared; timestep and mesh
   sensitivity of peak tension are recorded separately.

The pickup motion uses a quintic ramp with continuous position, velocity and
acceleration. An initial half-cosine ramp had an acceleration jump at its
endpoint, contaminating the endpoint-mass impulse balance. Correcting that
benchmark input reduced the momentum discrepancy to floating-point scale;
no cable-force adjustment was used to conceal it.

## Verified numerical results

At 8 segments, decreasing timestep from 0.2 to 0.1 to 0.05 ms gives peak
tensions approximately 19.606, 19.609 and 19.610 N. The energy discrepancy
falls from about 7.5 microjoules to below 1 microjoule. That is good timestep
behavior for this toy case.

But mesh refinement is much more consequential: peak tension changes from
about 19.61 N at 8 segments to 20.29 at 16, 18.45 at 32, 15.96 at 64 and
14.83 at 128. Therefore the coarse timestep-converged answer is **not** a
mesh-converged peak. At 256 segments the peak is 14.83317 N; halving the
timestep gives 14.83326 N. The finest mesh peak difference is 0.002326%, and
the finest timestep peak difference is 0.000626%. All seven campaign gates
pass, including unchanged source hashes. Independent exploratory repeats
of both 256-segment runs reproduced these values.

![Saved-state mesh and timestep comparison](../simulation/results/stage_12a3/dynamic_benchmark/dynamic-cable-convergence.png)

The two finest peak values are close, but this is a scalar peak criterion,
not a guarantee that every waveform, dissipated energy or other scenario has
converged. For example, the 128- and 256-segment traces still differ before
the largest peak. Material-law validity remains a separate unpassed question.

The frozen numerical gates are an analytic mode position error below 1 nm,
energy error below 0.0001 J, momentum error below 1e-10 N s, nonnegative
dissipation, below 0.5% finest-mesh timestep difference in peak tension, and
below 5% difference between the finest two meshes. These are development
tolerances for this benchmark, not hardware safety criteria. A 5% adjacent
mesh difference is not a rigorous bound on error relative to the continuum.

## Evidence and scope

The campaign saves all results and failed gates in
`simulation/results/stage_12a3/dynamic_benchmark/summary.json` and recorded
node histories in `time_histories.json`. Its status is qualified only if all
declared gates pass; `timeline_enabled` and `stage12a3_complete` remain false.

Tests cover mass accounting, damping scaling, analytic motion, mode-frequency
convergence, slack pickup, freefall, 3D moments/work, endpoint inertial
reaction, timestep/configuration rejection, and sampling independence. The
current full regression is saved separately under
`simulation/results/stage_12a3/dynamic_verification/`: **706 tests passed**,
including 14 new dynamic-cable tests, with zero failures, errors or skips,
exact test-ID coverage and no source changes during the run. The figure was
rendered from saved histories and visually checked; it does not rerun physics.

## What is still not done

There is no payout, remeshing, moving material boundary, capstan/guide feedback,
dynamic termination, bending stiffness, torsional cable state, self-contact,
body coupling, attachment evolution or empirical calibration in this module.
The driver supplies consistent endpoint kinematics; an arbitrary callback
with inconsistent position/velocity/acceleration is not automatically repaired.

After the fixed-material numerical gate, the next implementation is material
transport with mass, momentum and strain-energy flux, then drive/guide/
termination coupling. If full cable resolution is too expensive at realistic
stiffness, subcycling/implicit integration or a validated reduced model must
be assessed explicitly. The standalone benchmark does not settle that choice.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_dynamic_cable -v
python simulation/scripts/run_stage12a3_dynamic_benchmark.py
.venv-reports/Scripts/python.exe simulation/scripts/render_stage12a3_dynamic_benchmark.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/dynamic_verification --workers 4
```
