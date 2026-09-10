# R12 next diagnostics and R14 continuation

Current experiment source is `r09_compiled.py`; its full-state acceptance gate
failed and must not be silently relabeled as passed. `probe_r09_divergence.py`
compares readable reference, compiled backend and a one-ULP paid-length
perturbation of the reference, all on the reference timestep sequence.

## Arithmetic-order candidates to inspect after the frozen probe

- Reference ALE acceleration groups `force + (flow_next - flow_current)`;
  the initial compiled code groups `(force + flow_next) - flow_current`.
- NumPy constructs `linspace(-u,0,N+1)` and averages adjacent speeds for faces.
  The compiled version uses algebraically simplified formulas. Match the
  actual operation order before interpreting backend discrepancy.
- Reference edge lengths and strain rates use row-wise sums; the compiled
  version uses dot products. BLAS/reduction arithmetic can differ.
- Reference reel RHS evaluates `(m0*bias) @ g`; the compiled code uses
  `m0*(bias @ g)`. Preserve the reference multiplication association.
- These are mathematical-equivalence/roundoff questions, not demonstrated
  equation errors. Preserve the existing failed results and test any correction
  against the same complete-state gate, not a new wider threshold.

## Next actual-drive integration step

`r14_closed_material_drive.py` already couples electrical current, compliant
gear and finite clutch to the translating carrier/material world. The output
brake and capture/lifecycle remain to be added. Reuse the same frozen-state
physical mobility that is used for clutch impulses:

- A is the 4-by-4 carrier/reel acceleration mass matrix; K is its inverse.
- Effective output rotational inertia is `r²/K[3,3]`, not bare drum inertia.
- A torque impulse Q changes payout speed by `K[3,3]*Q/r` and carrier velocity
  by `K[:3,3]*Q/r`, preserving linear momentum.
- Dry grounding uses the exact zero-speed event. If clutch-locked and its
  torque capacity can transmit the stop, ground the combined output and gear
  inertia, avoiding the earlier R14 artificial-slip/creep bug.
- For static grounding, solve the required reaction inside the common RK
  stage. Splitting a moving brake around an unconstrained loaded RHS is not a
  static-hold model. With an output-only static brake the required torque is
  `-du_free*r/K[3,3]`. With both rotors held, clutch torque equals the mesh
  torque and the brake supplies the remaining output reaction. Check both
  capacities before accepting that constrained mode.
- Brake heat is physical work; support angular impulse is a separate ledger.
  Orientation is still constrained in this experiment. No free-rotation or
  full harness reaction claim follows from linear momentum conservation.

Continuous launch on a moving carrier must apply equal/opposite spring forces
to hook and carrier and account for spring potential as an internal store.
Capture must use actual endpoint position/velocity and a declared receiver
potential/dissipation/latch, not reconstruction into a supported initial state.
Then add joint/body/harness geometry and actual rotational reactions; these
remain open even if the translating-carrier case passes.
