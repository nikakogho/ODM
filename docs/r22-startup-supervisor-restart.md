# R22.b.1 — startup supervisor restart

This is the startup portion of R22.b, not the complete operational lifecycle.
R22.b.2 still needs motor-to-brake handover/guard restart. R22.b.3 needs unified
phase-local motion origins and a freshly generated full lifecycle with pauses
in each phase. Neither the broader R22 nor R24 gate is closed here.

## What was missing

The previous startup runner could save the mechanics/electrics but not its
accumulated 10 ms quiet dwell, preload reference origin or release/hold deadline.
Restoring only physical state could delay or improperly advance the next phase.

The new `startup_session.py` seals the physical continuation and:

- original input state, original start clock and original accounted energy;
- preload displacement/current targets, timestep and current allowance;
- completed command count and complete command history;
- quiet-since timestamp and brake-release timestamp;
- original preload timeout, post-release hold endpoint and explicit phase;
- persistent maximum energy error and exact physical/controller source hashes.

Phases are `preload`, `motor_hold`, `complete` and `refused`. At the release
decision boundary the phase is already `motor_hold`, but the last executed
command still applied the brake. The **next** command removes it. This boundary
is saved explicitly rather than pretending brake release happened earlier.

Snapshots are allowed only after completed solver/control intervals. This keeps
the held-command schedule unchanged. There is no in-flight solver interruption
claim. The next command is determined by the saved physical state, phase and
absolute reference origin; no new initialization or gain computation occurs.
Trace output is invocation-local and must be concatenated for full replay.
Wall-clock budgets restart per invocation; command/history budgets do not.

The contract rejects malformed JSON, unknown schemas/sources, changed resume
settings, inconsistent phase clocks, incomplete histories, impossible dwell and
terminal-session continuation. A checksum is an integrity check, not proof of
measurement authenticity or protection against a malicious author re-signing a
coherently fabricated dataset.

## Prospective validation

1. Compare uninterrupted physical startup with repeated JSON round-trip resumes.
   Require exact physical checkpoint, supervisor session and concatenated trace.
2. Pause during preload, inside a nonzero quiet dwell, exactly at the release
   decision, during motor-only hold and at the terminal endpoint.
3. Repeat the insufficient-current case and require terminal `refused` with no
   release, retaining the brake. Reject an attempt to continue either terminal
   phase as though it were an unfinished startup.
4. Require the physical checkpoint and trace to match the previous startup
   campaign exactly. This checks that extracting the supervisor did not change
   the established nonlinear startup path; no historical source seals are edited.
5. Preserve the 1e-6 J accounted-energy bound and verify unchanged sources.
6. Run focused corruption/invalid-input tests and the full experimental suite.

The two physical cases use nominal 120 A and insufficient 20 A command clamps;
neither is a claim of an actual purchased part's rating. The source is the actual
saved brake-held endpoint in `work/r24-motion-handover-v2/case-0.json`. Its earlier
lift/stop prefix remains historical, not a new-source full lifecycle rerun.

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_startup_session_campaign.py --output work/NEW-startup-session
.venv-r39-check/Scripts/python.exe scripts/run_rotating_regression.py --output work/NEW-startup-session-regression
```

Fresh output paths are mandatory. The campaign retains mid-dwell and exact
release-decision sessions for replay, plus complete uninterrupted output and
per-boundary receipts. Campaign results are appended after execution.

## Retained comparison defect

The first campaign's historical backward-parity checks compared live Python
tuples against JSON-loaded lists using direct equality, and therefore returned
false. Its uninterrupted-versus-resumed checks still passed. Comparing the saved
JSON establishes that the nominal physical checkpoint and trace are identical
to the historical data. The failed original assessment is retained.

`startup_session_parity.py` checks exact canonical JSON after strict numerical
normalization, not approximate numerical closeness. Tests require a real state
change and a boolean/integer change to remain unequal, and reject nonfinite data.
`reassess_startup_session.py` records a separate, source-hashed reassessment;
only the two representation checks are recomputed. Every other original check
is retained. No trajectory is regenerated or modified for this repair.

## Fresh-interpreter checks

`verify_startup_process.py` resumes three actual nonlinear control intervals in
a new Python interpreter and compares the complete resulting session digest
with the in-process continuation. Both the mid-dwell snapshot (tick 445) and
exact release-decision snapshot (tick 531) pass with unchanged sources. Their
quiet-since timestamp stays 0.8276882711454133 s. Evidence is in
`work/r22-startup-process-v1` and `work/r22-startup-release-process-v1`.
This is process restart, not clean-machine installation qualification.

## Physical campaign result

The initial raw-representation assessment remains FAILED at
`work/r22-startup-session-v1/summary.json`. Its source-frozen physical runs and
restart checks passed; only the tuple/list backward-comparison fields failed.
Commit `e861aed` retains that script and evidence before the assessment fix.

The separate canonical reassessment at
`work/r22-startup-session-reassessment-v1/summary.json` **passes every check**,
including exact previous-physics/trace parity. It retains every original verdict
alongside the corrected comparison results. No physics rerun was needed.

| Nominal interruption | Completed intervals | Saved phase | Guard state |
|---|---:|---|---|
| Early preload | 2 | preload | No quiet dwell |
| Inside quiet dwell | 445 | preload | Original quiet-since retained |
| Release decision | 531 | motor_hold | Original release and quiet-since retained |
| After brake removal | 534 | motor_hold | Original hold deadline retained |
| Finished hold | 708 | complete | Further startup continuation rejected |

The weak-current case restarts after intervals 2, 236 and 472, then reaches
`refused` at interval 708. It never releases. Both cases exactly reproduce their
uninterrupted sessions, physical checkpoints and full concatenated trajectories.
Maximum accounted-energy errors are 5.472e-9 J (nominal) and 3.842e-9 J (weak),
under the unchanged 1e-6 J gate. The nominal release time remains
0.8377574717095085 s, unchanged by restart.

The first full regression passed 453 tests; the final regression adds the three
canonical-parity tests. These are software tests, not 453 independent physical
scenarios. The nominal and weak cases are the two physical restart cases here.

Final verification: `work/r22-startup-session-final-regression-v1/summary.json`
reports **456 tests passed**, zero failures/errors/skips/expected failures,
unchanged selected sources, 223.9 s. The source-manifested process checks remain
separate evidence, not additional tests folded into this count.

## Exact next work

- **R22.b.2:** save/restart brake application, motor unloading, disconnect guard
  state and the post-disconnect hold. Test interruption during guard dwell and
  exactly at the disconnect decision, including no-disconnect cases.
- **R22.b.3:** join phase-local motion origins and retain the required recent
  quiet-motion observation window across restart. Regenerate a full updated-
  source motion/stop/brake/startup lifecycle and test interruption in each phase.
  A physical checkpoint does not substitute for the required observation buffer.
- Then return to the stated R09–R13 spatial/cable integration programme. These
  controller checks do not resolve the known spatial convergence failures.
