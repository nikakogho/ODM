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
