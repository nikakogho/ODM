# Internal brake events in the implicit candidate

Checkpoint: all 353 experimental tests pass, no failures/errors/skips and
unchanged sources, in 155.318 s. Report:
`work/r13-flux-event-regression-v1/summary.json`.

The implicit adapter now brackets a rejected fixed-mode interval and uses the
existing explicit hybrid solver across a small, resolved window around the
event. A small rollback avoids restarting a rounded material state directly on
a capacity boundary. It does not change friction capacity or physical damping.

The stiff arrest reference stops at approximately 0.824312 microseconds.
The new candidate agrees with its refined explicit reference within the declared
1e-6 complete-state and 1e-10 second event-time bounds in a focused test.

## Counterexample and repair

A 109.55 N m brake, initially holding a 160 kg lumped carrier moving downward
at 0.01 m/s with a compatible cable velocity profile, exposes an internal
capacity crossing at approximately 6.944486 microseconds. Initial bridging
failed with an invalid negative trial heat. Rolling back from the rounded
boundary alone did not repair it.

The underlying explicit event probe integrated tiny cancellation velocities in
coordinates that were still constrained static before the event. It then used
that spurious velocity to select a slip direction. The fix projects **all old
static constraints**, in addition to any zero-slip constraints, before choosing
the post-event mode. Projection work remains explicitly recorded. No negative
physical heat is accepted, no tolerance is weakened and no damping is added.

The repaired crossing releases in the positive payout direction with one
capacity event and no spurious reverse-slip cycle. Its 100 microsecond explicit
half-step reference passes with state difference 7.61e-12 and source hashes
unchanged (`work/r13-flux-capacity-reference-v1/summary.json`). The implicit
comparison also passes its original state/event/energy bounds in a focused test.

This is a candidate, not a guarantee that arbitrarily brief multiple crossings
cannot occur between sampled points. More event/fault/refinement campaigns and
clutch coupling remain before full-duty adoption. The first arrest reference
artifact lacked a source manifest; it is retained as preliminary evidence only.
