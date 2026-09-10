# Runtime improvements to test after frozen refinement runs

Do not change equations or tolerances to make long cases cheaper.

1. Clutch and brake impulses only need the mass-matrix mobility and winding
   geometry, not a full cable/contact force evaluation. Compute that mobility
   directly from the same coupled matrix and verify it against both backends.
2. An open clutch with zero capacity is an identity subflow. Test exact state
   recovery before short-circuiting its force/contact evaluation.
3. If projection onto the endpoint chord is strictly monotone and every
   projected element gap exceeds the diameter, nonadjacent contact is
   impossible. This gives a provable O(N) rejection before pair searches;
   it is not a heuristic that can skip a folded configuration.
4. When no contact pair is active, augmentation is exactly zero and need not
   reassemble the contact response or the discrete potential-gradient term.

Compare full saved trajectories against the prior implementation, not merely
wall-time or final hook position. Keep source-freeze boundaries intact.
