# Variational runtime: verified acceleration path

The readable variational reference forms all mass derivatives. This is useful
as an independent oracle but not an acceptable long-run implementation.

The opt-in compiled path uses the same mass/geometry formulas. It computes
free-node kinetic and elastic gradients locally; only body rotations and
material length require complex-step differentiation. A single directional
mass derivative supplies the mass-rate term. It does not drop rotor inertia,
change cable stiffness, or add numerical damping.

Static clutch/brake modes use a constrained projection of the full mass
response. This is checked against the independently reduced-coordinate
variational equations, including required reaction torques. The electrical
step no longer evaluates those expensive equations redundantly.

Imported-formula wrapper caching is disabled: an on-disk compiled wrapper must
not silently retain an older imported mechanical formula. Cold compilation
cost is reported separately from warm execution.

`work/r13-variational-tests-v4` and `v5` each pass **28/28 tests**, zero failures,
errors or skips with unchanged sources. Checks include seeded force/matrix
equivalence, all static-port modes and complete electrical/mechanical trajectory
comparison. v5 covers the additional local-gradient optimization.

The first matched acceleration/matrix benchmark is in
`work/r12-variational-runtime-v1`: 27.5x, 25.2x and 54.3x warm speedups at 2, 8
and 32 elements; first compilation took about 35 s. This is **not** a whole-run
speedup claim, and does not qualify a full-duty timestep or mesh.

The local-gradient version is retained in
`work/r12-variational-runtime-v2`: matched warm speedups are 32.3x, 71.8x and
83.4x for 2, 8 and 32 elements. Absolute compiled acceleration/matrix times
were approximately 0.143, 0.244 and 3.654 ms. Cold compilation was 33.85 s.
Larger meshes still have meaningful matrix assembly/solve cost.

The actual-current/articulated join now has an opt-in implicit midpoint mode.
It solves state **increments**, retaining all physical ledgers and checking
both solver status and residual. A short 2.5 MN cable test compares body/cable
coordinates, generalized velocities, circuit state, energy and both momenta
against resolved explicit integration. This does not license an arbitrary
large timestep: force-peak/time convergence and practical full-duty runtime
remain separate gates.

The final source-frozen suite at this checkpoint is **29/29 tests** in
`work/r13-variational-tests-v6`, zero failures/errors/skips. Earlier v4/v5
28-test manifests and both benchmark revisions remain retained.

Still required: longer rotating/stiff transients, convergence of relevant force
peaks, full implicit/shared-state integration and the complete lifecycle. No
parent R12/R13 gate is closed by this acceleration benchmark.
