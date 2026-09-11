# Independent clutch and brake on the ALE-current candidate

The reel and gearbox output now have separate velocity coordinates and separate
inertias. The existing two-port Coulomb solver selects clutch and brake modes
from their shared mobility; neither port is represented as arbitrary damping.
Clutch and brake heat are separate physical ledgers. Numerical cable defect
and constraint projection work remain distinct from both.

The high-capacity clutch limit recovers the earlier rigidly connected ODE and
energy without duplicating gearbox output inertia. Finite-capacity tests cover
sliding, held reels and release after a capacity drop. Fifty seeded slip cases
check full mechanical/electrical/friction power balance.

The fixed-mode integrator brackets capacity and zero-slip events. The initial
half-step test failed with 147 versus 295 mode records despite similar final
coordinates: static roundoff velocity caused chatter. Accepted static states
now canonicalize their constrained velocities using the actual rotor inertia
metric, and the projection work is recorded. The unchanged event-count and
timing test passes. The original failure is retained in
`work/r13-flux-split-hybrid-initial-failure`.

`work/r13-flux-split-campaign-v1` contains clutch engagement, braking, capacity
drop and manual isolation, each at two maximum timesteps over 20 ms. All six
declared gates pass. Worst complete-coordinate difference is 1.145e-9 and
event-time difference 8.42e-17 s; maximum energy discrepancy is 3.14e-8 J.
These very small numerical differences do not imply comparably accurate real
hardware parameters. Caps, cable stiffness and geometry remain provisional.

Current scope: translating carrier, constant-radius storage, actual current,
compliant gear, independent friction ports. No free housing rotation, person,
harness, realistic guide, receiver or full-duty qualification is claimed.
The rigid-connection checkpoint format must not be used to discard this
independent rotor, modes, event history or projection ledger.

The fresh source-frozen experimental regression passes 320 tests in
`work/r13-flux-split-regression-v1`, with no failures, skips or source changes.
