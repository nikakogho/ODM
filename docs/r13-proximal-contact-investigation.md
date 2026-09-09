# R13 stiff-friction temporal qualification remains open

The retained `r13-six-turn-time-finer` campaign does not qualify the regularized
midpoint method. The 15.625 us case finishes with final spin about 0.7494 rad/s;
the 7.8125 us case exceeds its 600-second budget before completing. Its partial
state must not be compared as a final-duration solution.

A scalar check confirms midpoint's known lack of stiff dissipative decay:
for `v'=-c v/m`, its amplification tends to -1 as `c dt/m` grows. This is a
plausible mechanism for trouble in the very steep regularized sticking law,
not a demonstrated complete diagnosis of the multi-turn failure.

The new disabled experimental split uses passive Coulomb impulses around an
implicit conservative step. Fixed nodes have zero inverse mobility, not added
physical inertia. Each impulse is certified on its final shared rope/rotor
state, and kinetic energy loss is reported as heat. Four first unit checks
pass; these do not establish mesh/time convergence or production suitability.

## Evidence bookkeeping defect found during inspection

The previous six-turn runner reused `before` for a shaft angle after initially
assigning the source manifest to that name. Consequently its old final
`source_manifest` field is a scalar and `sources_unchanged` is false. Those
reports are preserved unchanged. They do not provide valid source-freeze
certification, even though the work was intentionally run with frozen sources.
The runner now uses `source_before` independently. New runs must establish the
correct guard; old reports must not be described as source-certified.

## Planned sparse independent contact solve

For frozen contact geometry, write tangential impulse components as `j`, rope
contact Jacobian as `J`, diagonal free-node inverse mass as `M_inv`, and signed
shaft arms as `u`. The exact convex kinetic-energy objective, up to its constant,
is `0.5*j.T*J*M_inv*J.T*j + (J*v - omega*u).T*j + z*z/(2*I)` with
`z = u.T*j`. Each contact imposes `norm(j_i) <= mu*N_i*dt`.
Introducing the scalar `z` avoids materializing the dense rotor rank-one term.
An independent conic solve can seed the projected iteration, but its status
alone is insufficient: cone feasibility, final shared-state projected residual,
and actual kinetic-energy passivity must still be checked. This is an intended
next experiment, not yet a passed campaign.

## Initial results

`r13-six-turn-proximal` rejects three cases at the final impulse certificate
and exceeds the forward-time budget in the fourth. Its corrected source guard
passes. `r13-six-turn-conic-proximal` then completes all four 32/64-mesh cases at
125/62.5 us with exact restarts. The sparse optimizer only supplies a feasible
seed; the same projected residual threshold remains enforced afterwards.
Nevertheless, final spin changes from 8.879 to 5.480 rad/s on mesh 32 when the
timestep halves. This is not temporally qualified and not an R13 closure.

The optional solver stays in the separate friction-oracle environment. Eight
single-contact checks recover exact stopping/sliding limits, passivity and
final residuals. Five ordinary unit tests additionally check rotor forcing,
restart and rejection/projection of invalid warm guesses. Full regression for
the new contact code is still pending; the latest complete 1,096-test run is
the preceding clutch substep.

Follow-up `r13-six-turn-conic-finer` rejects all four 31.25/15.625 us cases at
the final contact certificate. Source guards pass; none is a completed motion
case. Full regression `r13-proximal-full` passes **1,101 tests**, exact IDs,
unchanged inputs, 416.0 seconds. Regression compatibility does not override
the failed dynamic qualification.

The semismooth refinement subsequently completes some finer cases, but their
conservative quadrature error is catastrophic: the 32-mesh 31.25 us case has
about 32.6 J error against only 0.089 J shaft work. It is invalid despite exact
restart. Other cases hit singular Newton tangents; failed contact witnesses
are retained for independent replay. See `r13-discrete-gradient-contact.md`
for the conservative repair and its still-open timestep qualification.
