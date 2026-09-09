# Balanced-tail friction regularization study

The first epsilon=1e-4 m/s, relative-tolerance=1e-5, 32-mesh case completes
10 ms and exact midpoint replay in 87.410 seconds (49.271 seconds forward).
Every retained accepted state satisfies the unchanged physical energy gate.
Source bytes remain unchanged. Accepted macro-state diagnostics are retained
for later investigations, together with their source and fixture hashes.

This is a promising runtime result, not evidence that epsilon=1e-4 can replace
the intended dry-friction limit. Compared with the completed epsilon=1e-6,
relative-tolerance=1e-3 case, both numerical tolerance and friction smoothing
changed. Their final angles are 0.0001999941 and 0.0001499314 rad; final shaft
speeds are -0.1787591 and -0.1616171 rad/s. These differences are too large to
claim equivalence, and cannot be attributed solely to smoothing from this
mixed comparison.

The next campaigns separate tolerance, spatial mesh and epsilon axes. No
energy correction, added material damping or relaxed global energy gate has
been used. Success on this fixed-carrier, ideal constant-tail experiment still
does not establish actual tail-drive/storage or supported-body integration.

## Completed refinement attempts

The epsilon=1e-4 campaign completed and exactly replayed the 32/64 cases at
relative tolerance 1e-5 and energy absolute scale 1e-11 J. The 32-to-64 pair
still differs by about 1.69% in final speed, 1.43% in heat and 1.39% in shaft
work, failing the 1% comparison. The relative-tolerance=1e-7 cases exhausted
600 seconds after nine and two complete milliseconds respectively. They do
not supply completed tolerance evidence.

At epsilon=1e-5 and relative tolerance 1e-5, both cases exhausted 900 seconds:
the 32 mesh returned three complete milliseconds, the 64 mesh nine. These
failures are retained rather than replaced by the faster coarse-epsilon cases.
Separate finer-mesh and tail-segment continuation studies do not retroactively
turn these failed whole campaigns into passes.
