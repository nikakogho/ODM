# Stage 1 Numerical Result — PASS

**Machine checks:** PASS  
**Stage 1 user gate:** PENDING

## Solver

- Classical fixed-step fourth-order Runge–Kutta (RK4)
- Baseline step: `0.01 s`
- Coordinate: `+y` upward
- Equation: `m y_ddot = T - m g`

## Primary case endpoint

| Quantity | Numerical value |
| --- | ---: |
| Position | 4.3867 m |
| Velocity | 4.3867 m/s |
| Acceleration | 2.19335 m/s² |
| Kinetic energy | 96.21568445 J |
| Potential energy | 430.18831555 J |
| Cable work | 526.404 J |
| Energy residual | 1.13686837722e-13 J |

## Equilibrium endpoint

| Quantity | Numerical value |
| --- | ---: |
| Position | 3.5527136788e-15 m |
| Velocity | 3.5527136788e-15 m/s |
| Acceleration | 1.7763568394e-15 m/s² |

## Acceptance checks

- [x] `primary_position_error`
- [x] `primary_velocity_error`
- [x] `equilibrium_position_drift`
- [x] `equilibrium_velocity_drift`
- [x] `primary_energy_residual`
- [x] `equilibrium_energy_residual`
- [x] `step_halving_position_change`
- [x] `step_halving_velocity_change`
- [x] `negative_tension_rejected`

## Interpretation

In the primary case the 120 N cable tension exceeds the 98.0665 N weight by
21.9335 N. Dividing by 10 kg gives a constant upward acceleration of
2.19335 m/s². The numerical position and velocity overlap the analytic solution.

The cable performs positive work as it retracts while pulling upward. That work
becomes the increase in kinetic plus gravitational potential energy. The
reported residual is `cable work − change in mechanical energy`; it should be
zero to numerical roundoff.

The equilibrium case sets tension equal to weight. Its zero acceleration and
zero physical motion verify the force signs independently of the moving case.
Values near `1e-15` in the saved result are binary floating-point roundoff, not
a predicted displacement.

Passing these checks does not add motor, drum, cable, or hardware realism. It
only verifies that the Stage 1 equation was implemented consistently. Stage 2
remains unauthorized until the user understands and approves this result.
