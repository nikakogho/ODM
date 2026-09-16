# Ideal anchor and full-stiffness rotating support

Status: anchor accounting/geometry/serialization tests pass. The first stiff
trajectory campaign failed its computation budget before completing a case;
`work/r13-ideal-supported-inventory-v1` is retained, not marked passed.

Latest v3 result: all six full-stiffness trajectories now complete. Energy,
closure, mesh, independent solver, current, rotation, support-reaction, fifteen
tests and source-integrity checks pass. **The overall campaign still fails its
powered-rise gate**: at 1 ms the extra rise is only 1.12e-12 m, below its declared
1e-10 m requirement. This is neither useful travel nor a passed movement test.
The next movement campaign must run longer; the failed gate is not loosened.

Receipt: `work/r13-ideal-supported-inventory-v3/summary.json`. Complete-state
Radau/RK45 difference is 2.45e-12; endpoint mesh difference is 5.014e-6 in mixed
coordinates/rates. Maximum energy error is 4.66e-10 J. The numerical fixes cut
the previously exhausted first Radau interval to about 6.4 s at eight cells
and 14.2 s at sixteen cells, excluding compilation. Longer useful motion still
needs practical integration and its own performance gates.

The cable model now has an optional explicit fixed world-anchor coordinate.
It reports the support reaction needed to cancel terminal acceleration, with
exactly zero terminal velocity and support work. Energy, linear momentum,
angular momentum and cable closure tests include that external reaction.
The fixed coordinates are eliminated from implicit solver variables rather
than penalized with an arbitrary huge spring or allowed to drift.

This is an **ideal anchor**, not compliant retention, attachment strength,
substrate failure or a deployable wall-hook model. Free-endpoint scenarios retain
their original model boundary. The field is included in complete model JSON;
source identity changes invalidate older checkpoints rather than upgrading them.

The supported scenario is explicitly a *new initial scenario*, mapped from the
existing preloaded reference: 120 kg person plus 40 kg carried mass, EA2.5 MN,
line density 0.015 kg/m, 25:1 gearing and actual preload current/bus/mesh state.
It now includes free carrier rotation and ideal world support. No old live
trajectory is converted and no equilibrium reset occurs during integration.

The initial test uses a deliberately non-limiting 1000 Nm clutch ceiling to
isolate the joined equations. That is **not a proposed wearable clutch rating**
or procurement decision. Meaningful operating-envelope runs must replace this
fixture ceiling with justified candidate capacities and retain slip/failure
outcomes. Gear losses, thermal duty, body inertia and anchor strength remain
unqualified assumptions; the current screen alone cannot settle feasibility.

## Numerical issues found, not physical failures

1. Near-zero physical heat can acquire negative roundoff in implicit ODE ledger
   states. Both smooth-phase integrators now independently integrate physical
   rates using positive-weight adaptive quadrature at accepted time intervals.
   All nine physical heat channels must be nonnegative; the numerical energy
   defect remains separately signed. Disagreement with ODE ledgers is bounded
   and reported, not hidden by changing forces.
2. The first full-stiffness Radau attempt exhausted 120 seconds in its first
   interval. An increment-scaled derivative probe of 1.49e-19 added to the
   stored gradient produces **zero representable physical change and zero RHS
   change**. A 1e-6 physical-scale perturbation produces an RHS change of 666.67.
   The default increment Jacobian therefore loses essential stiffness terms.
   Physically scaled centered derivatives are the next explicit numerical fix;
   fresh trajectory and independent-solver gates must pass before adoption.

The actual SciPy Jacobian diagnostic is retained at
`work/r12-increment-jacobian-witness-v1`: the default derivative is zero;
physical-scale and half-scale estimates both return -6.666666667e8 for the
same cable acceleration/gradient entry. This directly confirms the missing
stiffness term, rather than inferring it solely from slow runtime.

The Jacobian-only retry (`work/r13-ideal-supported-inventory-v2`) still exhausted
the first-interval budget. Correct derivatives alone are insufficient when the
RHS itself rounds away sub-ULP strain increments. The older translating backend
already carries reference-plus-increment gradients through its constitutive
law; the new rotating/current wrappers had not forwarded that representation.
The next repair must propagate those existing gradient parts end to end, with
explicit tests, rather than increasing the runtime or loosening physical gates.

V3 implements that repair through cable, current, fixed-mode and solver layers.
A focused test confirms that a 5e-17 gradient increment, invisible when rounded
into its O(1) physical coordinate, still changes the stiff force calculation
through the reference-plus-increment representation. This changes numerical
representation, not material stiffness or forces selected to fit a result.

After the quadrature change, `work/r13-ale-port-restart-v3` again passes all six
restart gates and three tests with unchanged sources. The exact before/after
event continuation fixture is still the short soft-material free-endpoint case,
not the new loaded anchor scene. Its result does not qualify stiff motion.

The positive-quadrature event requalification also passes all twelve gates,
ten tests and unchanged sources (`work/r13-ale-port-hybrid-v2`). All nine
arrest/release trajectories retain their prior refined event timings and modes.
