# R25 rotating continuous fixture: failed convergence gate

This is not an R25 pass. The 2-cell, EA6000 N, 100 N target fixture now runs
from spring launch through receiver capture into actual-current retrieval,
with a separate equipment body, person body and preliminary straps. It remains
a supported-person, zero-gravity investigation, not full duty.

## Evidence retained

- `work/r25-rotating-lifecycle-v1`: strict NumPy-scalar timestep rejection before
  integration; fixed by explicit conversion at the runner boundary.
- `work/r25-rotating-lifecycle-v2`: 1 s horizon, capture at 0.4904205242 s,
  maximum energy discrepancy 1.4752e-5 J; no quiet hold.
- `work/r25-rotating-lifecycle-half-v1`: 1 s horizon, capture at 0.4904412983 s,
  maximum energy discrepancy 6.1164e-6 J; no quiet hold.
- `work/r25-rotating-comparison-v1/time.json`: **FAIL**. Capture timing differs
  by 20.774 microseconds, but the middle cable node differs by 0.0143335 m and
  0.574653 m/s. Limits remain 0.001 m/rad and 0.05 m/s or rad/s, with a 0.1 ms
  event-time limit and 0.05 J energy limit. Good energy is insufficient.
- `work/r25-rotating-continuation-v1`: exact saved-state continuation from 1
  to 3 s, original energy reference and controller events retained. Energy
  discrepancy remains below 2.357e-5 J, but **no quiet hold** was achieved.
- `work/r25-rotating-lifecycle-mesh-v1`: 4 elements, capture at 0.4890242630 s,
  about 1.396 ms earlier than the 2-element run. No mesh qualification follows.
- `work/r25-rotating-regression-v1`: 62 source-frozen experimental/contract
  tests passed without failures, errors, skips or expected failures. This
  component regression does not override the failed trajectory gates.

The retained plot shows broadly matching payout/capture alongside divergent
late slack-node motion. The cause is not yet isolated. Possible contributors
include unresolved taut/slack events, undamped internal cable motion, the very
coarse spatial representation and absent finite-thickness cable contact.

## Next bounded investigations

1. Retain the 4-cell zero-damping run as a spatial diagnostic. Do not infer mesh
   convergence from matching output quantities alone.
2. Add independent passive air and constitutive-damping port tests. Initial
   viscosity values for a declared sensitivity screen: 0, 1, 6 and 20 N s;
   EA remains 6000 N. They are provisional, not measured cable properties.
3. Run candidate nonzero-damping cases with the same timestep acceptance limits,
   energy ledgers and explicit source/parameter manifests. A pass with changed
   damping is a **different physical model**, not a repair of the undamped
   numerical failure. The zero-damping convergence question remains open.
4. Quantify internal node motion, taut/slack crossings and element stretch;
   add event-aware or adaptive stepping if physical damping alone does not
   establish convergence. Do not erase or reinitialize the slack cable.
5. First decouple controller cadence from numerical step size. The current
   runner updates the controller at every physics step, so refinement also
   changes the digital controller. Introduce an explicit fixed controller
   clock and preserve its held command and next tick across continuation.

`scripts/variational_dissipation.py` is currently an unjoined prototype. It
includes material payout velocity in air drag, resolved element stretch-rate
damping and separate air/strain heat outputs. Six tests pass, including the
alternating-node drag counterexample, passive work, zero-off identity and mesh
consistency for uniform transverse motion. This does not validate the chosen
coefficients or a complete atmosphere/contact model.
