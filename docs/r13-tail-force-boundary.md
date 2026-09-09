# Explicit constant-force tail boundary

This experimental boundary releases the trailing endpoint and applies a
constant world force, initially aligned with the trailing straight segment.
It is an idealized force source, not a simulated tail motor/controller, storage
reel or finite inventory. The leading endpoint remains fixed and the cylinder
carrier remains fixed. No supported 120 kg motion is claimed.

The force's energy reservoir is the potential `-F dot x`; it is included once
in the energy balance. Friction heat and shaft work retain their own states.
The external-force array is copied and read-only. Five new tests cover constant
acceleration and reservoir energy, zero-force equivalence, fixed pins, restart,
unchanged Jacobian, input validation and initial load balance. Together with
the preceding sparse/contact checks, twelve focused tests pass in
`r13-tail-force-focused-v2`.

## Initial-state distinction and rejected load jump

The original fixed-end fixture is relaxed to roughly 13.25 N (32 mesh) or
13.21 N (64 mesh). The authored pre-relaxation 40 N was **not** its relaxed
endpoint tension; this distinction was already recorded in the earlier implicit
contact report. The initial constant-40-N experiment therefore introduced a
roughly 26.7 N load jump. It failed its time budgets and is retained as
`r13-constant-tail-campaign`, not qualified as a balanced-tail run.

The runner now rejects an initial free-node force imbalance above 1e-6 N unless
`--allow-initial-load-jump` is explicitly selected. That option authorizes a
numerical load-jump experiment, not a physical test. A new static preparation
keeps reference lengths fixed, moves the tail endpoint and verifies an actual
40 N reaction before releasing the endpoint into this force boundary.

The prepared dynamic campaign remains separate and does not close R13. The
real tail actuator, its latency/limits, storage and loss-of-tail-force behavior
still require integration and qualification.
