# R24 rotating continuous-feedback motion

This is a **new exact-state continuous controller**, not the old sampled
translating policy or its saved session. It uses the existing tracking design,
the actual 25:1 gearbox/current plant and freely rotating carrier. Its linear
spring/damper approximation supplies a command only; all plant forces continue
to come from the nonlinear cable, inventory and circuit model.

The command clamps at 100 A and voltage duty at ±1. A 150 Nm assumed clutch
capacity is enforced by the exact-lock integrator. Actual current and energy
are checked separately; a clamped current request is not proof that the actual
current stays within the same bound. Anchor, carrier inertia, motor convention
and loss parameters remain provisional. This first controller tracks the
centered lumped 160 kg carrier, not the new articulated person's position.

## Initial 100 ms qualification

`work/r24-rotating-controlled-start-v1` passes its motion, mesh, temporal,
energy/current/capacity gates and six focused tests. The 8/16-cell height
difference is 4.49e-8 m, speed difference 6.89e-7 m/s and current difference
1.35e-4 A. Tenfold tighter temporal tolerance changes full state by at most
2.01e-6 in the declared comparison.

Fine-grid rise at 100 ms is **1.344 mm**, versus the 1.563 mm reference; speed
is 0.0463 m/s and actual current approximately -80.53 A. This is startup into
motion, not a completed lift or stop.

The initial short runner incorrectly represented an unassessed stopping gate
as `stopped: true` through a horizon shortcut. That is **not stopping evidence**.
The raw receipt is retained; the runner now omits stopping checks for a short
run and explicitly reports whether stopping was assessed. Three added tests
also prevent a stopped body from hiding ongoing payout and require tracking
accuracy at intermediate saved times, not just the final state.

The 0.7 s campaign must start fresh and pass full motion, intermediate tracking,
body stop and payout stop gates. It cannot inherit a stopping pass from this
short prefix. No broad stage or full-system acceptance follows from startup.
