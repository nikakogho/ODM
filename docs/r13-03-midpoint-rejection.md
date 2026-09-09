# R13.03 — rejected coarse midpoint window

The 128-elements-per-turn midpoint experiment completed both 10 ms pulses
and exact replays at 5 and 2.5 microseconds. Source and fixture guards pass.
Completion is not accuracy: this candidate fails the unchanged 1% tests.

| Comparison | Relative difference |
|---|---:|
| Final angle | 3.4468% |
| Final rotor spin | 1.8320% |
| Final cable displacement field | 3.4262% |
| Final cable velocity field | 86.5482% |

The velocity field differs by 0.013953 m/s against the finer maximum magnitude
of 0.016121 m/s. This is not hidden by otherwise good conservation or replay.
The 5 us case took 970.96 s forward / 1552.00 s including replay; 2.5 us took
1869.84 s forward / 4109.33 s including replay, under concurrent host load.

Evidence is retained on `codex/r1303-midpoint-reference`, commit `e380406`, in
`simulation/results/r1303-midpoint-pulse-128/summary.json`. The ordinary
endpoint-method acceptance audit must not be tricked by relabeling this
different integrator. The reported numerical differences were computed using
the common observable and final-field comparison functions, not by treating
the method as an already accepted endpoint solver.

The finer 128 midpoint exploration was deliberately interrupted and its input
and progress snapshot retained as incomplete. That is a prioritization choice,
not proof that the method cannot converge at finer timesteps. Current acceptance
work concentrates on the endpoint method. The remaining 256 midpoint run will
retain its first complete case before further work on that route is stopped.
