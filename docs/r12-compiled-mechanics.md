# Compiled evaluation of unchanged translating-reel equations

This candidate compiles the existing Rusanov ALE mechanical equations without
fast-math, changed parameters, altered flux or energy correction. It is separate
from the directional-flux candidate. An isolated copy of the original Python
function body supplies the compiled mechanical evaluator to the original drive,
fixed-mode solver and event policy. No shared module globals are patched.

The original numerical/checkpoint policy is not silently replaced. Historical
sessions still select their existing backend. Backend adoption will require
explicit source/runtime identity and restart/event qualification.

## First coupled benchmark

`work/r12-compiled-interval-v1/summary.json` passes six tests and all declared
gates. One hundred identical commands span 20 ms of a full-weight supported
actual-current model. Both implementations run twice in opposite order;
median elapsed speedup is **2.32x**. The original takes about 27.3 seconds and
the compiled candidate about 11.8 seconds on this loaded host. First compile
cost is separately recorded as 7.28 seconds. This is not a universal speed
claim or a full-duty benchmark.

Maximum difference across all sampled physical fields, including heat/impulse
ledgers, is 2.12e-15. Both use 17,917 evaluations and retain the same modes and
clock. Energy discrepancy stays below 2.68e-9 J. The six tests include 100
seeded stiff/soft/slack/taut/winding/gravity evaluations, stable tiny gradient
increments, invalid inputs, no global mutation, full drive ports and one
complete implicit interval. Runtime used Python 3.14.6 and Numba 0.67.0.

## Events and backend-bound continuation

`work/r12-compiled-events-v1/summary.json` now passes brake arrest, capacity
release and clutch reversal against both the original hybrid implementation
and fresh resolved explicit references. Worst complete-state discrepancy is
4.07e-9; event-time discrepancy is below 5.31e-13 seconds. Modes, event types
and energy checks pass. These short cases do not cover every compound event.

`compiled_continuation.py` now records a distinct backend identity, its sources,
Numba/LLVM runtime versions and the existing physical representation. Four
focused tests pass: same-partition JSON continuation, exact fresh-process
continuation, source/runtime/schema rejection and scheduled-command boundaries.
The physical inner object is not a claim that the old evaluator generated the
new state; the mandatory outer policy identifies the compiled evaluator.

The full 0.7 s powered-motion comparison now passes
(`work/r12-compiled-motion-v1`). Maximum height difference is 4.45e-15 m,
current difference 2.83e-10 A, and energy-error-field difference 3.73e-9 J.
All sampled modes and clocks agree. This diagnostic is not a migrated controller
checkpoint. The expanded source-frozen regression passes **500 tests**, with
zero failures, errors or skips (`work/r12-compiled-regression-v1`, 646 seconds).
These do not alter the concurrently running original-policy lifecycle.
The compiled path is not yet adopted into the joined operational supervisor.
