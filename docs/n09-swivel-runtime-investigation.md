# Supported yaw runtime investigation

The first 20 ms impulse fails the 120 s budget; numerical progress is not an
accepted trajectory. A 30 s per-case diagnostic records actual SciPy error
components and Newton outcomes without changing solver formulas.

`work/n09-swivel-solver-forensics-v1` finds 7,669 of 8,171 evaluations in the
uniform case spent on Jacobian construction (93.9%). Its largest embedded
errors are short-cell cable velocities, not guide spin. The analogous held-
guide velocity allocation also times out; it is not adopted as a solution.
Neither raw diagnostic includes capacity-event or independent heat acceptance.

## Force-only Newton candidate

`work/n09_swivel_held_jacobian.py` supplies the same supported brake-held
equations with force-only derivative assembly and the actual variable yaw
metric. The physical RHS is unchanged. The yaw cross-mass first and second
derivatives are included, not frozen away. The candidate is a reversible
diagnostic hook, not the common default.

`work/n09-swivel-jacobian-probe-v1/verification.json` checks four finite-yaw/
velocity states. Full acceleration agreement is within 2.33e-10, mass derivative
agreement within 3.47e-18, second derivative within 1.74e-13, and 12 independent
directional RHS checks within 1.41e-9 relative. Eight focused tests in
`work/n09-swivel-newton-tests-v1` cover conservative force versus independently
differentiated potential, restrictive scope, hook cleanup, initialization and
external-wrench limiting cases.

It still does **not** complete the original impulse: 120 s, 23,600 full RHS
calls, 50 Jacobians / 18,050 cheap force evaluations, internal trial time
2.41423 ms. No accepted interval or heat audit exists. It is roughly twice
the internal progress of the first probe, not a qualified full-mission speedup.
The next bounded question is whether evaluating the constrained supported
response directly can avoid computing discarded free-body accelerations while
retaining exact yaw inertia and the full material/brake reaction.

That direct response is now checked in
`work/n09-swivel-jacobian-probe-v2/verification.json`: full acceleration differs
by at most 2.33e-10 and brake reaction by at most 2.85e-14 N m in four states.
The variable mass is solved anew; the reaction retains kinetic, potential and
mass-rate material derivatives. Eleven focused checks pass in
`work/n09-swivel-newton-tests-v2`, including nested-hook rejection/cleanup and
segment-clipped bore checks. The static shaft's smallest sampled centreline/
rope-radius clearance is 2.275 mm, not a slack clearance guarantee.

The original uniform-error impulse still fails: 120 s, 34,952 mechanics calls,
51 Newton matrices / 18,411 force-only calls, internal trial time 3.75406 ms.
Again there is no accepted interval or heat audit. This optimization is not
an accepted motion result. The numerical test uses 1e-9 absolute local velocity
error for metre/second and radian/second entries alike. The earlier forensic
result identifies short-cell velocity errors, while the existing yawless
held-guide allocation uses separate state units. A distinct prospective
allocation comparison may test that difference, but must retain the original
failure and all end-to-end position/rate/force/energy gates.

## Whole-machine and rope-path checks

`work/n09-swivel-external-balance-v2` finds the supported upright pose needs
805.452 N m of external moment. Direct summation/material quadrature independently
reproduces the COM from gravity differentiation to 2.69e-14 m. This pose is not
a freely suspended equilibrium. Harness/pose/dual-line work remains material;
internal swivel or brake torque cannot cancel total-system external torque.

`work/n09-swivel-rope-clearance-v1` checks the fresh static polyline against
the added hardware: it fits the hollow pivot and avoids inflated yoke/brace
boxes. This is one saved state, not continuous clearance, keeper qualification,
shaft-contact dynamics or the existing slack counterexample. Missing keeper
and joint details remain open even if the numerical impulse is later solved.
