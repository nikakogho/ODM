# Rotating clutch/brake event continuation

`work/r13-ale-port-hybrid-v1/summary.json` passes all twelve prospective gates,
ten focused tests and unchanged-source verification. Nine fresh trajectories
cover brake arrest, brake-capacity release and clutch arrest, 8/16 cells and
independent RK45/DOP853 timestep refinement. Durations are 3–5 ms, EA100 N,
zero gravity: these are interface cases, not an operating person-lift scenario.

Each trajectory locates exactly one expected event and continues in the new
mode. Brake arrest occurs near 1.85191 ms, brake release near 3.55590 ms and
clutch arrest near 0.510762 ms. Maximum event-time mesh discrepancy is 1.247e-10 s;
time/solver discrepancy 7.65e-16 s. Endpoint mesh difference is 1.589e-10 in mixed
coordinates/rates, full-state time difference 4.711e-13. Maximum energy error
is 4.66e-10 J and angular-momentum error 2.15e-12 kg m2/s.

The first brake-arrest unit fixture used 0.1 Nm and incorrectly assumed arrest
within 5 ms; it produced no event and failed. The corrected 1 Nm fixture has
initial payout deceleration 5.4067 m/s2 and an approximate 1.85 ms stopping
time, consistent with the fresh integrated result. This is a corrected test
setup, not a revised force law or loosened acceptance tolerance.

## What the solver does and does not do

- Exact coordinate elimination prevents drift during static clutch/brake phases.
- A fixed-mode evaluator exposes signed slip and required holding torque.
  Probe states may cross an event during root search but are not accepted as
  completed old-mode trajectories.
- Event continuation resolves the first crossing, selects an admissible new
  Coulomb mode, records its time and continues the same physical state.
- Synchronization permits only bounded numerical roundoff, not real slipping
  motion. It uses the full rotating mass matrix, preserves internal momentum,
  and records projection work separately from physical friction heat.
- Physical heat remains integrated from its physical rate; a failed capacity
  or unresolved event returns an error rather than skipping time.

No physical clutch collision, actuator delay, brake fade, wear, diode/BMS
switching, finite guide, harness or hardware rating is qualified by this result.
The run is not full-stiffness loaded travel and does not close R13.

Restart is being added as a separately source-bound held-command contract,
not an automatic upgrade of earlier translating/controller checkpoints.
