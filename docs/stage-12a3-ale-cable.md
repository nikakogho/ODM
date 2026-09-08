# Stage 12A-3: coupled taut elastic cable on a changing material domain

## Actual advance

The new isolated solver advances **strain, tension, material velocity and
geometry together while the active reference length changes**. This is no
longer merely transporting a pre-existing strain-energy inventory. Tension
gradients change momentum; velocity gradients change stretch; material-grid
motion transports both. Elastic energy is recomputed from that evolved
stretch, never supplied as an independent adjustable ledger.

It is still a **1D taut, undamped, linear-elastic benchmark**. There is no
slack branch, bending, physical reel, motor, termination, gravity or person.
The active material cuts are prescribed benchmark inputs, not an actuator
that has been shown to deliver the required motion. Nothing is enabled in
the supported person/drive timeline.

## Equations and geometric compatibility

Let `s` be unstretched material coordinate, `lambda = dx/ds` stretch,
`v = dx/dt` material velocity, `rho` mass per reference metre and
`T = EA * (lambda - 1)` in the taut regime. Then:

```text
lambda_t = v_s
rho * v_t = T_s
E = rho*v²/2 + EA*(lambda-1)²/2  (energy per reference metre)
```

Each finite-volume cell spans material length `h`. Its evolved quantities
are `h*lambda` (physical segment length) and `h*rho*v` (momentum). At a
material face moving at rate `w = ds/dt`, the fluxes are:

```text
stretch flux = -v - w*lambda
momentum flux = -T - w*rho*v
energy flux = -T*v - w*E
```

Cell mass is `rho*h`. Face motion updates `h`, and the same moving-face
flux updates both integrated stretch and momentum. Positions are recovered
by summing physical segment lengths; the left position evolves using that
same face's physical velocity `v + w*lambda`. Uniform states therefore stay
uniform on expanding, shrinking or translating material grids.

The face state is obtained by exact characteristic upwinding for this linear
system: `v+c*(lambda-1)` travels at `-c-w`, and
`v-c*(lambda-1)` at `c-w`, where `c=sqrt(EA/rho)`. Only the incoming
characteristic uses exterior boundary data. Background on interface Riemann
solvers: [Clawpack documentation](https://www.clawpack.org/v5.8.x/riemann.html).
This implementation is our own cable-coordinate specialization, not a claim
of validation by Clawpack.

The explicit conservative update is first order. Steps exceeding the 0.8
CFL screen, collapsed domains and slack cell/interface states are rejected.
No force or geometry clamp conceals leaving the supported regime.

## Independent reference and campaign

Toy properties are EA=100 N, rho=0.2 kg/reference-m, initial active reference
length 1 m, mean strain 3% and sinusoidal strain amplitude 0.3%. They are not
measured rope properties. The exact right-travelling solution is:

```text
lambda = 1.03 + 0.003*sin(2*pi*(s-c*t))
v = -c*0.003*sin(2*pi*(s-c*t))
x = 1.03*s - 0.003/(2*pi)*cos(2*pi*(s-c*t))
```

Initial and reference cell states use exact cell averages, not merely centre
samples. Analytic exterior states supply incoming waves. Interior positions,
velocities and strains are solved, not overwritten by this solution.

The campaign runs 32, 64, 128, 256 and 512 cells with reference payout rates
-2, 0 and +2 m/s for 0.04 s. Active length changes by -8%, 0 or +8%.
Additional 512-cell timestep refinements and 5,000 random expanding/shrinking/
translating grid steps test time sensitivity and uniform-state preservation.

All nine numerical campaign gates passed. These include mass/momentum
residuals below 1e-10 in their SI units, decreasing mesh errors, finest strain
error below 2% of the perturbation amplitude, finest position error below
20 micrometres, and finest numerical energy loss below 8% of initial
perturbation energy. Random grid motion preserved the uniform state to
3.92e-14 in the corresponding state units.

## Numerical energy loss is not physical damping

The solver records `initial energy + boundary input - current energy`.
It does not subtract a fabricated damping term to make this quantity zero.
The per-step numerical defect is also recorded without modifying state.
All tested step defects are nonnegative to rounding tolerance, and cumulative
loss decreases with mesh refinement. That qualifies the stated tolerance,
not exact energy conservation.

At fixed mesh, reducing the timestep can increase first-order upwind smearing
as it approaches the spatially discretized limit. The timestep gate checks
shrinking differences between consecutive refinements, not the false rule
that every smaller timestep must improve every error against the continuum.
Mesh refinement remains essential; this method may need upgrading for sharp
pickup loads or cost-effective realistic stiffness.

![Coupled wave and numerical loss](../simulation/results/stage_12a3/ale/ale-coupling.png)

## Tests and limitations

Twelve focused tests cover force-driven motion, uniform-grid conservation,
material throughflow, analytic waves, mass/momentum and position checks,
mesh refinement, visible energy defect, zero-payout analytic limit, velocity
boosts, known face fluxes and invalid/slack/CFL rejection.

An initial rejection test used separating endpoint velocities, which create
tension rather than compression. Correcting the test's velocity signs made
it exercise the intended out-of-scope slack state; the force law was not
modified to satisfy that erroneous expectation.

Zero payout is checked against the exact continuum wave and, separately,
against the earlier nodal RK4 standing-mode benchmark. With reflecting
fixed-end boundaries, differences reduce from 44.70 to 20.72 to 9.95
micrometres as ALE cells increase 128/256/512 and nodal segments 16/32/64.
All five cross-solver gates pass, including the frozen finest-difference
bound of 30 micrometres. Fixed endpoint position remains correct to rounding.
This is converged agreement for one taut undamped mode, **not bitwise
equivalence**, slack equivalence or broad dynamic integration validation.

Next: restart support, compatible finite
storage and end-boundary conditions, then slack-capable nonlinear/3D evolution
and guide/termination/drive feedback. The existing finite-storage ledger is
not secretly treated as mechanically coupled by its mere presence in the repo.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_ale_cable -v
python simulation/scripts/run_stage12a3_ale.py
python simulation/scripts/check_stage12a3_cross_solver.py
.venv-reports/Scripts/python.exe simulation/scripts/render_stage12a3_ale.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/ale_verification --workers 4
```

Campaign evidence: `simulation/results/stage_12a3/ale/summary.json`.

Full regression: **747 tests passed** in 348.1 seconds, with zero failures,
errors or skips, exact test-ID coverage and unchanged source files during
the run. Evidence: `simulation/results/stage_12a3/ale_verification/`.
The saved figure was rendered from campaign results and visually checked.
