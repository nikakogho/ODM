# R13 common-stage powered material milestone

The electrical current, finite bus and battery stores, compliant/backlash gear,
three additional rotor states, articulated body, distributed material/storage
state, rope friction, brake and two dry links now evolve from the **same RK
stage state**. This is a fixed-topology reference, not the R13 integration seal.

The combined energy ledger treats motor and gearbox work as internal transfer,
not external work. Copper, ESC, battery, snubber, gearbox and friction losses
remain physical heat; constraint/static/projection work remains separate.
Snapshots bind the full state, parameters, implementation dependencies and
runtime versions. Electrical and mechanical clocks are identical.

## Verification

- 60 instantaneous motoring/generating and snubber cases pass the combined
  power identity, with both gearbox flanks and randomized motor speed/current.
- Four 100 microsecond trajectories cover PWM and isolation/snubber operation
  at 2 and 1 microsecond timesteps. All six campaign gates passed; every
  midpoint restart replayed exactly.
- Final-state refinement differences were `4.97e-14` (PWM) and `9.34e-13`
  (snubber). Combined energy residual remained below `1e-8 J`.
- The upgraded focused runner passed **37 tests**, zero failures/errors/skips,
  exact IDs and unchanged implementation/test/scenario inputs. This is not a
  new full-regression result; the previous full baseline is 995 passing tests.

Evidence is under `simulation/results/r13d-powered-material/`: `campaign`
contains raw traces, source hashes and the inspected plot; `verification-final`
contains the broader fixture-bound focused evidence. The campaign's explicit
source binding covers its physics modules, while fixture/scenario binding is
provided by the separate focused report, not a pre-run campaign fixture freeze.
Future campaign runners should save the materialized configuration and fixture
manifest before starting the trajectory.

## Limits and next work

The physical values are provisional and the cable is deliberately soft for this
coupling test. Runtime was approximately 61 seconds per coarse case and 123
seconds per fine case including replay; useful-duration, realistic-stiffness
operation is not demonstrated. Isolation still permits the initially stored
inductive current to produce torque while it decays: isolation does not mean
instantaneous zero torque.

Protection thresholds currently raise explicit guards. Separately tested
[topology rules](r13-power-topology-plan.md) distinguish command loss, passive
diodes, snubber, BMS and dump hysteresis, but their localized event integration
is next. The mechanical limiter latch, finite ends, actual multi-turn routing
and supported forward-wall operation also remain open.
