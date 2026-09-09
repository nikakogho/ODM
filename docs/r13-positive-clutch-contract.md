# R13 positive-clutch integration contract (reduced reference implemented)

A fixed-housing, three-degree-of-freedom potential-based reference now exists.
See `r13-positive-clutch-reference.md` for evidence and limitations. Full carrier,
brake, limiter and supported-chain integration remains unimplemented.

The proposed load path includes a positive, bistable disconnect between the
gearbox and traction rotor. The existing dry-friction link is not evidence that
this particular mechanism has been simulated. This document specifies the next
bounded implementation; it does not claim a selected vendor, tooth drawing,
manufacturing feasibility or completed R13 gate.

## Owned states and ports

- Separate input/output rotor angles and momenta; neither rotor's inertia is
  copied into the other when the clutch is open.
- An explicit engagement coordinate and, if modeled dynamically, its actuator
  mass/inertia. Its housing reaction belongs to the carrier.
- A mechanical latch/retention state distinct from electrical power and command
  state. Bistability must not be replaced by an assumed power-off state.
- Tooth index, backlash phase and engagement depth, or an explicitly bounded
  reduced geometry with a declared validity range.
- Mechanical work from the actuator and both rotary ports; separately owned
  elastic energy, frictional heat and any unresolved impact-loss ledger.

## Required physical behavior

An engagement request is not permission to snap angular positions or erase
relative kinetic energy. Misaligned or rapidly moving teeth must encounter a
declared contact/compliance law, remain unengaged, or produce an explicit
rejected/out-of-envelope result. Backlash, reversal, partial engagement and
disengagement under load must be represented, not inferred from a binary flag.

A possible reduced reference uses a shared potential `U(phi, x)` for relative
rotor phase `phi` and engagement coordinate `x`. Rotary and axial efforts are
the negative derivatives of the same potential. Then changing engagement depth
cannot silently destroy stored tooth energy. This is a mathematical reference
contract, not a claim that a guessed potential reproduces an actual tooth form.
Its phase periodicity, flank/chamfer geometry, contact stiffness and retention
law need explicit parameters/provenance and later physical validation.

Rated-torque exceedance must not be implemented as unexplained torque clipping.
Any slip, tooth damage, disengagement or broken-link outcome needs its own
state transition and energy accounting. Parameter uncertainty must remain
visible until drawings and applicable measured/vendor evidence exist.

## Acceptance checks before joining the supported chain

1. Open-state equivalence: independent rotors and correct carrier reactions.
2. Engaged zero-backlash limit: recover the constrained-inertia reference without
   duplicate inertia or invented energy loss.
3. Finite-backlash reversal: tooth contact, peak torque and energy converge.
4. Misalignment and relative-speed sweep: no instantaneous state snapping.
5. Actuator work versus change in engagement/contact energy, including opening
   under load and partially engaged states.
6. Power/command loss in both latched states; preserve the declared mechanical
   state rather than assigning a convenient failure outcome.
7. Contact and latch boundary restarts, complete saved state, deterministic
   events and documented numerical uncertainty.
8. Correct placement relative to the independent brake and disconnecting
   limiter in the selected load path, followed by combined fault cases.

These remain R13 implementation obligations. They cannot be substituted by the
new fixed-axis rotor/contact benchmarks, and they do not authorize hardware use.
