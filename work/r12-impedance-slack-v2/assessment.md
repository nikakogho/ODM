# Retained spatial failure

The bounded longitudinal impedance removes the preceding runtime failure.
All eight trajectories complete. Energy, tighter-solver agreement and mixed
slack/taut behavior pass. Spatial qualification fails: one finest-pair velocity
difference is 0.02619 m/s against 0.02 m/s, and maximum gradient differences
do not decrease monotonically on 32/64/128 cells. This is not a passing slack
model. The next 64/128/256 campaign keeps the same thresholds and checks a
finer mesh range, not another tighter-ODE-only rerun. The original wave tests
still pass independently; they do not erase this nonlinear failure.
