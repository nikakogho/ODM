# R22.b.2 — brake-handover supervisor restart

## Scope

This checkpoint adds completed-command restart to the previously verified
motor-to-brake handover. It does not close R22, R24 or the full lifecycle gate.
It starts from the actual saved stopped state, keeps the original energy
reference and all physical/event/command history, and does not rebuild an
equilibrium. The older stop checkpoint uses the already-reviewed explicit
event-policy scalar transition; its inner physical state is unchanged and the
transition receipt is saved. The old stop prefix is not relabeled as a new run.

## Preserved supervisor state

`handover_session.py` binds the controller and physical sources, and stores:

- initial physical input and clock;
- completed interval count and complete held-command history;
- original unloading start, spring deflection and motor current;
- controller timestep/scale and exact versus missing observation policy;
- guard time, last-sample timestamp, quiet-since timestamp and latest observation;
- disconnect decision time and the post-disconnect hold endpoint;
- phase and persistent maximum accounted-energy error.

The runnable phases are brake application, unloading, brake-only hold, completed
hold and refused disconnect. Snapshots begin after the completed 1 ms brake-
application interval, so there is no claim of restoring an in-flight integrator.
At the disconnect decision, the saved phase changes to brake-only hold while
the last executed command still had the clutch engaged. The next command
disengages it. The guard state remains pinned at its decision timestamp during
the subsequent 20 ms hold; it is not silently advanced or reinitialized.

The contract checks schema/source identity, complete typed guard state, derived
timestep, phase origins, chronological command history and phase/guard/physical
clock consistency. Finished and refused handovers cannot resume as unfinished
unloading. Resume cannot silently change controller step or observation policy.
Checksums detect integrity/source mismatches, not maliciously authored evidence.
Wall-clock runtime budgets apply per invocation, while the command-history
budget remains cumulative; this is not a global compute-quota mechanism.

The initial 100 ms quiet-history gate still applies to fresh handover entry.
That history is supplied by the caller; a unified lifecycle's rolling observation
buffer remains R22.b.3 work. The new session does not invent missing entry data.

## Prospective physical campaign

Two cases are required, with identical initial physical state:

1. **Exact observations:** interrupt after brake application, inside a nonzero
   guard dwell, exactly at disconnect eligibility, during brake-only hold and at
   completion. Require exact uninterrupted/resumed physical checkpoint, complete
   session and concatenated trajectory. Require exact canonical-JSON parity with
   the previous nominal handover, rather than tuple/list object equality.
2. **Missing disconnect observations:** keep the actual plant and inner motor
   control running, but feed no observations to the disconnect guard. Interrupt
   repeatedly. The guard must never accumulate quiet dwell; the clutch must
   remain engaged and the supervisor must finish as `refused` after the original
   unloading timeout. This is a sensor-data-loss simulation, not power loss or
   an actuator failure.

The nominal mid-dwell and disconnect-decision checkpoints must also resume for
three nonlinear intervals in fresh Python interpreters with exactly matching
resulting session digests. Those checks are process restart, not clean-machine
installation qualification.

Fixed gates: energy error below 1e-6 J; body speed below 0.005 m/s and height
within 1 mm of the 30 mm stopped position; current magnitude at most 121 A;
bus strictly 42–80 V; battery current -9–90 A. These are retained assumed
simulation envelopes, not hardware ratings. Nominal final mode must be brake
only with a completed 20 ms hold. Missing-observation final mode must retain
both static ports. Pauses must not change numerical partitions or thresholds.

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_handover_session_campaign.py --output work/NEW-handover-session
.venv-r39-check/Scripts/python.exe scripts/run_rotating_regression.py --output work/NEW-handover-regression
```

Fresh output paths are mandatory. Source/input hashes, transition receipts,
physical results, selected restart snapshots and fresh-process receipts are
saved separately from unit-test results. No physical component data is invented.

## Next dependency

R22.b.3 must join phase-local motion origins and the recent quiet-observation
buffer, then regenerate an updated-source motion/stop/brake/startup lifecycle
with interruptions in every phase. Separate successful phase restart tests do
not establish that joined lifecycle. After that, the known R09–R13 spatial/cable
integration and convergence work remains open.

## Nominal result

The nominal case in `work/r22-handover-session-v1/exact.json` passes exact
session, physical-state, trajectory and entry-state comparison. Its physical
checkpoint and canonical trajectory also match the historical nominal handover
exactly. The existing numerical policy transition receipt remains separate.

| Interruption | Completed intervals | Physical time (s) | Saved phase |
|---|---:|---:|---|
| Brake applied | 1 | 0.701 | unload |
| Inside quiet dwell | 416 | 0.747951890271 | unload |
| Disconnect decision | 502 | 0.757681679580 | brake_hold |
| Clutch disconnected | 505 | 0.758281679580 | brake_hold |
| Hold complete | 603 | 0.777681679580 | complete |

The guard's quiet-since timestamp is 0.7476124790158115 s; it survives every
applicable restart. At and after the decision, the last-sample/guard timestamp
remains 0.7576816795799067 s while physical time advances through the hold.
Both fresh-interpreter three-interval checks produce identical complete-session
digests to their in-process counterparts. The nominal maximum accounted-energy
error is 3.609e-9 J. No thresholds or solver settings were changed.

## Software regression

`work/r22-handover-session-regression-v1/summary.json` reports **461 passed**,
zero failures/errors/skips/expected failures, unchanged selected sources,
257.3 s elapsed while the physical campaign also ran. This timing is not an
isolated performance benchmark. The count includes five new handover-session
tests; the two physical cases and fresh-process checks are separate evidence,
not additional physical scenarios hidden inside that software test count.

## Complete campaign result

`work/r22-handover-session-v1/summary.json` **passes every declared check**
with unchanged sources and inputs. The campaign took 558.3 s, including repeated
physical trajectories and fresh-process checks; this is not simulated duration.

The missing-observation case restarts after completed intervals 1, 589 and 1179,
then reaches `refused` at interval 1769 / time 0.9010263662620263 s. The original
fixed-step timeout policy ends 26.366 microseconds beyond its nominal 0.2 s
unloading deadline; this is less than one controller interval and is retained,
not silently changed to an exact-time event.

It never disconnects. Final clutch and brake modes are both static `(0, 0)`,
with no last valid sample or accumulated quiet dwell. Final simulated motor
current is about -5.87e-32 A, but the decision remains
`allow_disconnect: false`, reason `missing_observation`. Near-zero simulated
current is not substituted for missing sensor evidence. Final body speed is
0.640325 mm/s; reel payout speed remains zero under the static brake constraint.

Uninterrupted and repeatedly resumed runs have exactly equal complete sessions,
physical checkpoints and concatenated trajectories in both cases. The missing-
observation maximum energy error is 4.075e-9 J, the campaign maximum, below the
unchanged 1e-6 J gate. No solver/physics change or reassessment repair was needed.
The additional missing-observation horizon is a restart/refusal test at one
numerical setting, not an independent full spatial/refinement qualification.

R22.b.2 is complete within this stated phase-local scope. R22.b.3 and all larger
integration, real-data and hardware-qualification gates remain open.
