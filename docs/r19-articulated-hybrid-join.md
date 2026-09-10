# R06/R19/R20 articulated friction and restart join

The actual-current articulated branch now handles sliding, synchronization,
static capacity loss and re-selection of independent clutch/brake modes.
It uses the same bounded event-bracketing strategy as the rigid-person branch,
with a full shared mechanical mobility and separate friction heat ledgers.
Numerical zero-slip projection work remains separate from physical heat.

Four dynamic tests cover synchronization energy/momenta, capacity drop,
unchanged timestep refinement and an internally bracketed capacity event.
The join exposed an omitted free-coordinate case in the preceding electrical
wrapper: its static-coordinate constructor rejected two disengaged ports.
An explicit identity coordinate map now handles free motion, with a regression
covering all four static/free mode combinations. A tuple/array conversion error
in the reversal check was also caught and fixed before acceptance.

Complete restart packets include model, body/strap geometry, every state/heat
coordinate, mode history, projection work, original energy reference, future
command/isolation schedule and exact source/runtime identity. Two restart
tests verify exact continued state and reject rehashed semantic corruption,
including mismatched modes, invalid heat, future events and omitted ledgers.
Initialization now also serializes plain numeric scalars consistently.

This is not yet an articulated launch/capture lifecycle or a body-contact
model. The duplicated event orchestration between the rigid and articulated
branches is a maintenance risk to resolve when the integration interface is
consolidated; neither branch's passing tests automatically qualify the other.

The source-frozen combined regression passes 126 tests without exclusions or
source changes (`work/r19-articulated-hybrid-regression-v1`, 69.74 seconds).
