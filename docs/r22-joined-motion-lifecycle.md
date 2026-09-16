# R22.b.3 — joined supported-motion lifecycle

Status: bounded R22.b.3 complete. Implementation, focused tests, source-frozen
regression and fresh two-cycle physical/restart campaign pass. The 13 September
attempts were interrupted without a completed result; the 16 September campaign
uses separate v2 evidence directories. Parent R22 and full-system acceptance
remain open.

## What is joined

The parent supervisor runs powered motion and stopping, brake handover, and
motor preload/brake release on the same physical state and original energy
reference. A second cycle starts from the first cycle's actual endpoint. It
does not restore the original height, spool inventory, clock, current, heat,
mesh deflection or controller command history.

Motion now has explicit reference time, body height and paid-length origins.
The second motion origin is derived from the supported endpoint; reduced
controller coefficients use its actual geometry. The initial reference remains
a preloaded, preattached translating 160 kg fixture. This is not launch or
general 3D harness dynamics.

The parent checkpoint embeds a source-bound phase checkpoint, phase/cycle,
configuration, original energy reference through the child, transition receipts
and the recent actual motion samples needed by the brake-entry quiet guard.
Receipts compare the entering and outgoing physical-state digests. Recreating
an equilibrium or inventing a quiet history is forbidden. Pending transitions
are serializable and can be resumed in a fresh interpreter.

## Prospective checks

The two-cycle campaign compares an uninterrupted baseline against repeated
JSON restores at motion, guard-dwell, release-decision and hold boundaries.
It requires exact canonical equality of the complete endpoint checkpoint and
sampled trajectory, plus fresh-interpreter one-step parity at four boundaries.
Each cycle must end motor-supported, with body and reel speeds below 5 mm/s,
and body height within 2 mm of 30 mm per completed cycle. The original energy
residual must stay below 1 microjoule. Existing electrical-domain checks remain
unchanged. These are numerical criteria, not hardware safety limits.

Focused tests cover a real nonzero-clock/nonzero-height startup endpoint,
short exact restart, preserved physical history, mismatched parent/child
state, corrupt recent samples, invalid configuration, source identity and
strict JSON. The 24-test focused suite passes; seven tests are new.

`work/r22-motion-lifecycle-regression-v2/summary.json` records 468 tests,
zero failures/errors/skips and unchanged sources in 427.97 seconds. This
regression does not include the separate directional-flux candidate, which
has its own explicitly scoped evidence.

## Deliberate limits

- Four cable cells, fixed carrier orientation, preattached ideal receiver.
- Exact-state inner feedback; missing observations are tested separately in
  the handover supervisor and do not constitute a complete sensor model.
- Ideal commanded brake/clutch capacity, no actuator delay or fade here.
- Assumed component parameters and 120 A command clamp, not verified ratings.
- At most two short cycles; not full travel, exhaustion or endurance.
- Controller-session schema v2 rejects old v1 sessions rather than silently
  adding missing reference origins. Historical evidence is not relabeled.

Parent R22/R24 and R09–R13 spatial qualification remain open. Completion of
this checkpoint is followed by spatial/model-error isolation, not another
open-ended series of controller wrappers.

## Fresh baseline completed; replay still running

Historical subsection below records the baseline-only checkpoint. The complete
campaign has since passed; see the final receipt following it.

The six freshly generated phase outputs in `work/r22-motion-lifecycle-v2/`
now reach the declared terminal phase after two cycles. Final time is
1.7155149434 s, body rise 59.7048 mm, body vertical speed 0.22865 mm/s and
payout speed -0.18461 mm/s. The motor-supported modes are `(0, 2)`, with
9,622 retained commands and five physical-state-preserving transitions.
Maximum original-reference energy discrepancy is 1.39e-8 J.

This completes the **baseline**, not the independent replay/process checks.
The figure is generated from actual phase samples and explicitly labels that
remaining verification. It also shows the assumed current demand exceeding
the catalogue comparison value: software trajectory success is not hardware
feasibility approval.

![Two completed baseline cycles, replay pending](../work/r22-supported-cycle-visual-v1/supported-cycles.png)

## R22.b.3 final receipt

`work/r22-motion-lifecycle-v2/summary.json` passes all eleven gates. The repeated
JSON-restored run has **exact canonical final snapshot and full sampled-trajectory
equality** with the uninterrupted two-cycle baseline. All four fresh-interpreter
boundary continuations match their expected snapshot digests. Phase transitions,
nonzero second-cycle origin, energy, electrical domain, quiet endpoints and
terminal-state rejection pass with unchanged sources.

Final rise is 59.7048 mm after 1.715515 simulated seconds; maximum energy
discrepancy remains 1.3854e-8 J. The entire fresh baseline/replay campaign took
5,394 seconds on this host. The bounded R22.b.3 checkpoint is complete.
Parent R22/R24 remain open: no launch, actual sensor/actuator faults, full travel,
rotating harness or endurance is included. The 9,622-command run fits the current
10,000-command physical-history cap; finer two-cycle grids need preflight/history
work rather than a claim that every accepted configuration is executable.

![Two cycles with exact replay verified](../work/r22-supported-cycle-visual-v2/supported-cycles.png)
