# Resolving stiff-force quantization without loosening the root gate

The 64-subdivision endpoint-Coulomb benchmark fails some very early roots at
1e-9 m/s tolerance, with and without impulse warm starts and with both the
original and analytical-impulse Jacobians. These failures are retained in the
corresponding campaign reports. Lower step size alone is not a general cure.

The conservative-force evaluation previously formed absolute end positions
and recovered their increments by subtraction. For very small steps,
`old_position + increment` can round back to the old position. With a stiff
spring, that loses a force response that matters at the nonlinear tolerance.
A new evaluator consumes the explicit displacement increment instead.

For an element vector `d` with change `dd`, its length change is evaluated as
`dot(dd, 2*d + dd) / (length_before + length_after)`. The tension-only secant
and normal-potential Gram increments use that change directly. The potential,
EA, contact stiffness, friction law and root tolerance are not softened.
Returned absolute state coordinates are still ordinary double precision;
the new operator is not an arbitrary-precision or compensated-state integrator.

Tests compare the new and original discrete forces across slack/taut and
contact cases, verify potential-work balance and axial moment, and exercise
a sub-ULP increment for which the old rounded-coordinate path loses the spring
response. Most importantly, the formerly failing mesh64 first step and a
40-step early trajectory now solve at 1e-9 m/s with the new evaluation.
The initial combined focused run passes 19 tests. The same early-step test
also passes at 1e-10 m/s; that run includes all six audit tests for nine passing
tests with unchanged sources and exact coverage. The full pulse and
spatial/temporal qualification remain outstanding.

This is evidence for a concrete roundoff mechanism in the early failure,
not a claim that all nonlinear failures have the same cause. The final audit
now includes the incremental-force source in its physical-code signature, so
later changes to this dependency cannot be hidden behind an unchanged caller.
