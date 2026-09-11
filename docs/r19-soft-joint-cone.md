# R19 explicit soft swing cone

`body_joint_cone.Cone` adds an editable passive angular restriction between a
child segment and its parent. Unit axes are specified in each segment's local
frame. With their world-frame dot product `c` and cone angle `a`, the positive
penetration measure is `x = max(0, cos(a) - c)` and stored energy is `k*x*x/2`.
The damper acts on `dx/dt`, is clamped to avoid attractive contact, and records
its dissipated energy. Coefficients have units J and J s because `x` is
dimensionless; these are not directly stiffness per radian values.

The generalized gradient gives reciprocal parent/child moments. The law enters
the joined cable/body/current runtime through the existing environmental force,
potential and heat port. It is backend-independent. Antipodal active geometry
is explicitly rejected because this axis-only model cannot choose a restoring
direction there.

Four new tests check an independent finite-difference energy gradient, passivity
and internal momenta, inactive and invalid/antipodal cases, actual-current joined
energy and timestep refinement, and the editable JSON contract. Eleven focused
joint/input/scenario/restart tests pass. The complete source-frozen experimental
suite passes **219 tests**, with no failures, errors, skips or expected failures
in 104.83 s (`work/r19-joint-cone-regression-v1`).

New model documents use `articulated-model-v2` with an explicit `joint_cones`
collection and provenance. Version 1 retains its defined no-cone meaning;
version 2 rejects a missing collection. Source-bound restart files still require
exact model and source identity; this input compatibility is not restart migration.

This is a **soft swing cone**, not a hard joint stop, a twist constraint, an
anatomically validated range, muscle activation or tissue mechanics. It does not
by itself close R19. Full body/harness campaigns and parameter evidence remain
necessary.
