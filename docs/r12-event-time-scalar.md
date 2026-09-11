# Brake-entry event scalar repair and explicit policy handoff

The powered-stop campaign passes. Its first continuous brake-handover attempt,
however, fails before completing the initial 1 ms engagement interval. This
failure is retained in `work/r24-motion-handover-v1/failure.json`.

## Reproduced cause

`work/r12-event-scalar-witness-v1/failure.json` records the actual exception
frames and types, together with the original input hash and source manifest.
The event localizer computes a wave-speed-limited explicit bridge. NumPy's
square root makes the selected limit a `float64`; that propagates through
rollback into an interval duration. The receiving interface intentionally
requires a native Python number and rejects it.

The actual witness has a limit of 1.878546e-7 s, rollback 4.696365e-8 s and
bridge start 5.760530e-7 s. All three are finite NumPy scalars. This is a
software type-contract failure, not evidence that the physical brake failed.

The repair converts the internally computed minimum to native `float`.
It changes no force law, numerical tolerance, event bracket or acceptance
threshold. External NumPy-scalar durations remain rejected as before. The
original event source is archived beside the witness.

The archived failure is independently reproduced after repair in
`work/r12-event-scalar-witness-v1/reproduced.json`, without replacing any current
source file. The replayer verifies the historical archive and unchanged inner
physics, then explicitly executes the old event policy. The original
`diagnose_event_scalar.py` was the pre-repair diagnostic; use this command on
the repaired checkout:

```powershell
.venv-r39-check/Scripts/python.exe scripts/reproduce_event_scalar_failure.py --input work/r24-stopping-retrieval-v1/0.0002-1e-08.json --output work/new-event-reproduction.json
```

## Historical state integrity

The ordinary source-bound continuation reader **still rejects** the old outer
checkpoint after the event-policy source changes. No old checkpoint hash is
edited, and historical motion is not relabeled as a new-policy rerun.

`event_policy_handoff.py` permits one explicit transition between the two
reviewed event-policy hashes. It verifies the old outer digest, requires every
other source hash to remain identical, verifies that the archived/current
policy differ only by the declared native-scalar conversion, and validates
the original inner checkpoint against the unchanged physical model and fixed-
interval solver. The new outer checkpoint must contain a canonically byte-
identical inner checkpoint. Each run records both parent and new seals and the
transition time, 0.7 s.

This is a documented numerical-policy handoff using the same validated
physical state, not a general source-mismatch bypass or physical-model
migration. Changes to any other physics source are rejected. This avoids
recomputing the unchanged motion prefix merely to change an internal scalar
representation at the next event.

Five tests cover historical rejection and unchanged inner content, current-
policy passthrough, every other source mismatch, corrupted outer/inner seals,
and the actual failing brake-entry witness. The initial equality test compared
Python tuples with JSON lists; it was corrected to compare canonical checkpoint
bytes, which is the serialization contract. The physical witness passed after
the scalar repair.

## Evidence boundary

The repaired source-frozen regression passes **428 tests**, with no failures,
errors or skips (`work/r12-event-scalar-regression-v1/summary.json`). Eight
focused event/handoff tests also pass. The archived failure replayer confirms
the exact old error with unchanged current sources.

The repaired coupled campaign is kept separately as `work/r24-motion-handover-v2`.
Its result, not the successful 1 ms witness alone, determines whether the full
unloading and disconnect sequence passes. The old v1 failure remains retained.
