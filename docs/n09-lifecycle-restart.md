# N09 moving lifecycle restart development

The same shared retrieval loop now accepts a fully owned continuation context
and exposes accepted-boundary callbacks. There is no alternate dynamics loop.
On continuation it preserves absolute time, original energy reference,
original diagnostic origin, complete physical state, controller phase memory
and prior event history. It does not solve a new equilibrium, reset heat,
re-energize an isolated drive or repeat a completed preload check.

`scripts/n09_lifecycle_checkpoint.py` wraps the strict direct physical packet
with the original state, event history and numerical tolerance. Typed schema,
source identity, original energy, phase/event agreement and event-clock ordering
are checked on import. Four focused tests pass: two packet-validation tests
and two deliberately mocked-dynamics control-flow tests. The latter are not
physical or numerical trajectory witnesses.

The prospective `work.n09_direct_lifecycle_restart` campaign runs the complete
6.2 s direct-route segment, retaining raw results before comparison. It saves
accepted states near 0.60, 0.98, 2.00, 4.98, 5.08, 5.58 and 6.00 s, then resumes
each in a fresh process through the next actual accepted boundary. These test
preload, travel, braking, unloading and isolated hold without changing the
original interval boundaries to manufacture a comparison. In particular,
0.98 to 1.00 s stops before the next loop performs release: it is not evidence
of fresh-process continuation across that switch. The same distinction applies
at the brake-ramp and isolation boundaries.

Full-state absolute gate: 1e-8 in each stored native-unit state channel;
discrete modes, controller memory and events must match. Original energy and
source gates must also pass. Budget: 1500 s continuous run plus up to seven
360 s fresh-process continuations (cold compilation is material). All raw
trajectories, packets and failed comparisons are retained. One-step restarts
do not establish long-duration divergence bounds or fault-state coverage.

The additional `work.n09_direct_phase_restarts` campaign addresses that gap.
For release, brake ramp, unloading and isolation, it starts from retained
pre-boundary checkpoints, runs to 40 ms after the boundary, and retains a
complete state exactly at the boundary. A fresh process then resumes that
boundary packet to the same endpoint. Thus the switch executes in both paths,
and the comparison includes resulting mode, controller and event histories.
Each short continuous case is budgeted by the existing 1500 s driver cap and
each child by 360 s; no accuracy limit or physical law changes.

The independently running mesh/time campaign remains unchanged in its frozen
checkout. This control-flow refactor is a new source snapshot, not a retroactive
source match for old receipts. N09 remains open until real dynamics witnesses
and the other route/transport/slack/launch gates are complete.

## Completed witnesses

`work/n09-direct-lifecycle-restart-v1/summary.json` passes all seven fresh-
process one-interval comparisons, with identical physical states, modes,
controller memory and event history. Wall time is 1746.471 s including the
continuous 6.2 s run and repeated cold processes. Sources remain unchanged.

`work/n09-direct-phase-restarts-v1/summary.json` independently passes all four
actual switch-crossing comparisons: release, braking, unloading and isolation.
Every checked continuous-state difference is exactly zero, and discrete state,
controller and events agree. Wall time is 724.211 s. These are numerical
continuation witnesses; they do not establish hardware switching reliability,
fault-state restart coverage or long-duration stability.
