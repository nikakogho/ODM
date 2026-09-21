# R12: cost of the explicit-input reference trace

The 16-cell 50 ms campaign in `work/r30-explicit-tilted-50ms-v1` costs
456.127 s for three schedules, including setup and validation. That is too
expensive to extrapolate blindly to many long mission/fault cases.

The retained fixed-phase diagnostics separate these costs:

| Schedule | Summed phase wall time | Accepted steps | Counted RHS calls | Jacobian evaluations |
|---|---:|---:|---:|---:|
| 1e-7, 100 us maximum step | 73.671 s | 695 | 17,039 | 18 |
| 1e-8, 50 us maximum step | 152.671 s | 1,185 | 24,662 | 18 |
| Same tighter setting, split observations | 189.968 s | 1,196 | 29,754 | 34 |

Phase times exclude some setup/reporting and are not a separately controlled
machine benchmark. No competing project physics job was launched by this
task; other host activity was not controlled. RHS counts include quadrature
and Jacobian-related evaluations, not just the integrator's `nfev` counter.

The split schedule adds nearly no accepted steps but many evaluations and
Jacobian rebuilds. This points to interval restart overhead as one candidate
bottleneck; it does not prove that a cached Jacobian would remain valid.
The existing rejected/qualified cache experiments must be respected.

## Next numerical work

1. Profile one representative fixed-mode interval with the unchanged physical
   equations; distinguish compile/setup, derivative, linear algebra and passive
   quadrature cost.
2. Compare a cheaper explicit numerical policy against the retained tighter
   reference, without changing physical damping or acceptance thresholds.
3. Retain peak/cable/event checks as well as saved-observation agreement.
   Large slack in sampled errors is not proof that short transients are resolved.
4. Investigate saving dense-output observations without restarting the solver
   at each observation, while correctly reconstructing heat and numerical
   ledgers. Do not reset clock/history or silently omit event projections.

No faster policy or solver change is qualified by this cost report alone.

## R12.e1: unchanged warm interval profile

`work/r12-explicit-interval-profile-v1` profiles the first 5 ms at the reference
1e-8 / 50 us policy. Complete physical state, clock, numerical ledgers, modes
and event history reproduce the prior trace **exactly**. Energy, closure and
source-freeze checks pass. Compilation/setup takes 68.878 s in this process;
the instrumented warm interval takes 44.485 s. Neither is a speedup claim.

The cumulative profile attributes 18.643 s (about 42%) to passive quadrature
and 5.264 s (about 12%) to Jacobian construction. These are nested cumulative
costs and must not be added to parent totals. The full coupled RHS dominates
both. The earlier restart/Jacobian observation alone was therefore not a
complete bottleneck diagnosis. Reducing necessary steps may reduce both costs,
but accuracy between display frames has to be checked before adoption.

## R12.e2: opt-in numerical policy benchmark

`run_explicit_policy_benchmark.py` compares reference 1e-8 / 50 us and candidate
1e-7 / 200 us settings over the actual event-free 25 to 30 ms interval, with
three alternating warm timing pairs. Both start from the same complete saved
state. The reference must exactly recover the original continuation endpoint.
The physical model, damping, quadrature, acceptance limits and event mechanism
are unchanged. The candidate is not substituted into existing checkpoints.

`explicit_interval_observer.py` injects a local solve observer without mutating
module globals. It reconstructs the solver's constrained coordinate layout and
compares kinematics, cable tension and port torques on the union of both sets
of accepted times. Reported peaks are over that finite union, **not certified
continuous extrema**. Dense raw passive ledgers are not treated as corrected
heat; independently corrected continuation endpoints supply the heat/energy
checks. Eventful intervals are explicitly refused by this bounded observer.

`work/r12-explicit-observer-tests-v1` passes five focused tests: constrained
reconstruction, no aliasing, out-of-range and eventful/unrun refusal, plus the
existing physical-increment Jacobian oracles. The real reference replay is an
additional end-to-end check, not replaced by the synthetic layout tests.

### Completed narrow policy result

`work/r12-explicit-policy-benchmark-v1` passes all three pairs with unchanged
sources. Every reference endpoint exactly reproduces the original complete
state. Each pair compares 163 times. Maximum cable-tension difference is
1.98e-6 N, port-torque difference 2.67e-8 N m, cable-velocity difference
9.40e-10 m/s and corrected endpoint heat difference 7.11e-14 J.
All energy, accepted-closure and empty-event-history checks pass.

Reference accepted steps: 101; candidate: 62. Warm integration times are
5.747/4.223 s, 5.671/4.057 s, and 5.483/4.192 s (reference/candidate).
Median observed speed ratio is 1.361, range 1.308 to 1.398. Setup is separately
37.870 s; the timing excludes the subsequent comparison work, includes the
same observer for both policies, and is not a controlled cross-machine result.
The original first-interval profile and these later-interval timings must not
be directly compared as a speedup: they use different states and instrumentation.

Remaining before promotion: accumulated whole-trace error, startup transients,
event localization/history, changed masses/harness/mesh, fault cases and
whole-suite regression of any eventual production change. Current production
policy and physical equations are unchanged. R12 is not closed.

## R12.e3: accumulated 50 ms candidate continuation

`run_explicit_policy_trace.py` advances both policies from the original fresh
physical input. It selects initial modes using the unchanged phase selector;
after that each policy owns and carries its own complete continuation state.
The candidate is never reset to reference states at observation boundaries.
Each 5 ms interval compares the union of accepted times, cable/kinematic
dimensions, port torque and dense cable closure; corrected endpoint heat,
interval energy, accepted-state closure and event history are also gated.
The reference must exactly reproduce every original saved endpoint.

The initial focused receipt `work/r12-explicit-policy-trace-tests-v1` passes
six tests, including wrong clocks, events, policies, initial ledgers/modes,
missing observations, failed parents and changed-model refusals. A successful
trajectory would qualify only this assumed event-free 50 ms case; it would
not qualify eventful brake/limiter switching, uncertain hardware or missions.

The 16-cell run `work/r12-explicit-policy-trace-v1` passes all ten intervals,
with exact reference replay at every endpoint and unchanged sources. Across
1,897 within-interval comparison times (interval boundaries counted in each
adjacent interval), maximum cable-tension error is 7.57e-6 N, port-torque error
1.18e-7 N m, cable-velocity error 3.33e-9 m/s and corrected heat error 7.39e-13 J.
Summed warm integration times are 83.269 s reference and 58.806 s candidate,
an observed ratio of 1.416. Setup takes 37.197 s separately. This single
trajectory timing is descriptive; the earlier three-pair benchmark remains
the repetition evidence for its narrower interval.

A subsequent admission-hardening test explicitly rejects NaN, infinite,
boolean and string clocks. This changes only preflight checking, not the
physical equations or the completed V1 trajectory. The finer mesh and
eventful policies remain separate gates.

### Finer-mesh result

`work/r12-explicit-policy-trace-32-v1` passes all ten 32-cell intervals with
unchanged sources and exact recovery of every original reference endpoint.
Across 2,079 within-interval comparison times, maximum cable-tension error is
6.15e-6 N, cable-velocity error 8.83e-9 m/s, port-torque error 1.12e-7 N m and
corrected heat error 8.74e-13 J. Warm integration costs 118.995 s reference
versus 87.037 s candidate, observed ratio 1.367; setup is 56.220 s separately.
Both mesh runs carry the candidate's own state through startup and all ten
intervals. This does not add an eventful-case or continuous-extrema claim.

The final focused preflight/observer/spatial-postprocessor receipt
`work/r12-explicit-policy-trace-tests-v2` passes 14 tests with unchanged
sources. It is distinct from the older 766-test full regression. Existing
production equations and default numerical policy have not been changed.

Next: eventful/fault policy checks before any default-policy promotion;
the next engineering integration remains [R30.g4.a-e](r30-equilibrium-initialization-next.md).
