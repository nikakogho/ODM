# R30.g3.c: explicit-state fresh-process restart

The constant-command receiver/person path now has a strict checkpoint format.
It stores the original design and fresh input, complete physical state,
absolute clock, active friction modes, accumulated numerical defect,
projection work and event history. It also binds the numerical policy,
backend, runtime and source file set/content hashes.

`work/r30-explicit-restart-prepare-v1` passes all six checks in 123.062 s.
The tilted compact-inertia sensitivity case advances to 1 ms, is serialized,
then advances to 2 ms in the same process. A separate uninterrupted 2 ms
integration passes dimensional and energy comparisons against that split run.

`work/r30-explicit-restart-resume-v1` starts a **separate Python process**,
validates the saved 1 ms state, and advances it to 2 ms. All six checks pass
in 52.617 s. The entire canonical state JSON is byte-identical to the
same-schedule in-process result, including clocks and ledgers; all reported
dimensional differences are zero. Sources and inputs remained unchanged in
both campaigns. There were no physical mode-transition events in this witness;
event-history shape/continuity has a separate synthetic contract test, not a
claimed eventful restart demonstration.

## Refusal and integrity boundaries

The loader rejects duplicate keys, invalid types/shapes, nonfinite values,
negative heat, missing running modes, invalid fixed friction modes, mismatched
projection/event ledgers, altered energy references, unsupported numerical
policies, changed sources/runtime/backend and checksum corruption. The
original accounted-energy reference is independently recalculated. The
checkpoint is for held command/topology only; it does not serialize an
arbitrary controller or authorize a disconnect.

SHA256 detects corruption and drift, not malicious re-signing or authenticity.
Agreement with an energy scalar cannot prove a physical trajectory's history.
The six original unit tests pass in `work/r30-explicit-checkpoint-tests-v1`.
Two additional worker CLI tests cover incompatible arguments and preservation
of existing output. Their later focused receipt is separate from the
source-frozen physics campaigns; adding tests changes the source manifest and
does not retroactively rewrite either campaign.
`work/r30-explicit-restart-selected-v1` passes all 17 selected tests in
26.060 s, with zero failures/errors/skips and unchanged sources. It includes
eight checkpoint/CLI tests and nine interval/comparison tests. The original
reference energy error in the resumed physical state is 2.33e-10 J.

## Still open

This is a 2 ms reproducibility witness for one assumed configuration, not
long-duration stability, spatial convergence, eventful restart, generalized
equilibrium/control, real component qualification or human safety. Longer
and mesh-refined explicit-input motion remain the immediate next gates.
