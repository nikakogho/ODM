# Receiver RHS profiling lead

`work/r12-receiver-rhs-profile-v1` profiles 100 evaluations at the actual saved
8-cell, 0.7 s receiver/person endpoint, after warming the compiled kernels.
Profiled elapsed time was 0.624 s, including profiler overhead. This is not
an uninstrumented solver benchmark or a speedup result.

The rotating cable/current join dominates the profile; the articulated body
kernel is not the only or largest cost. Clutch/brake mode selection is still
invoked by the free-force evaluator, and kinematic rotation/mass/port work is
repeated across nested evaluators. Any optimization must retain force, energy,
housing reaction, closure and event parity. No running campaign was modified
and no timestep, stiffness or damping was relaxed for performance.

The receipt records the script, input design and saved-state hashes; it is an
exploratory profiling lead, not a complete dependency-frozen qualification.
