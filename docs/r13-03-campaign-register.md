# R13.03 campaign register

**Parked on 2026-09-09 after user-approved engineering-model reset.**
Descriptions of running work below are historical. Owned unfinished campaigns
were stopped with retained partial data and interruption notes; see
[the active plan and archive commits](engineering-model-reset.md).
The completed three-stage prefix is retained in `8b128d9`, not a full-pulse seal.

No campaign below currently closes R13.03. This register separates numerical
experiments from accepted results; it is not a full-system physics claim.
All use the provisional six-turn, fixed-cylinder, 40 N prepared-tail, 5 Nm
sin-squared 10 ms benchmark. Mesh counts are **elements per turn**.
The common prepared fixture SHA-256 is
`f41d97defcbc7f3e4f866171ba0b2a8ff61b385ff0cb88f6b9eed2a01de1a13b`.

| Campaign/output directory | Numerical variant | Cases | Status |
|---|---|---|---|
| `r1303-fine-spatial` | Original endpoint method, narrow 1e-12 Jacobian boundary band | 128/256 at 5/2.5 us | Complete, rejected: both 256 cases fail; report retained in `codex/r1303-fine-grid`, commit `b75f6bf` |
| `r1303-finer-time-128` | Same original endpoint method | 128 at 1.25/0.625 us | Complete, both exact replays and guards pass; rejected at 4.7814% final velocity difference |
| `r1303-finer-time-256` | Same original endpoint method | 256 at 1.25/0.625 us | Complete, rejected: line-search failures at steps 4534 and 8675; commit `b5ff4fa` |
| `r1303-narrow-band-256` | Same endpoint equations, 1e-10 approximate-Jacobian boundary band | 256 at 1.25/0.625 us | Full-pulse/replay qualification in progress; both retained single-step failures recover at unchanged root tolerance |
| `r1303-quasi-finer-128` | Same endpoint equations, midpoint-Hessian correction matrix with exact-matrix fallback | 128 at 0.3125/0.15625 us | In progress |
| `r1303-quasi-finer-256` | Same accelerated correction method | 256 at 1.25/0.3125/0.15625 us | In progress; 1.25 us is an explicit whole-trajectory equivalence case |
| `r1303-midpoint-pulse-128` | Different midpoint time integration with guarded endpoint fallback | 128 at 5/2.5 us | Complete with exact replays, rejected at 3.43% displacement and 86.55% velocity difference; see [rejection report](r13-03-midpoint-rejection.md) |
| `r1303-midpoint-pulse-256` | Same midpoint time integration | 256 at 5/2.5 us | First case completes and replays exactly; subsequent case deliberately interrupted; no final campaign guard |
| `r1303-midpoint-finer-128` | Same midpoint time integration | 128 at 1.25/0.625 us | Deliberately interrupted; incomplete, not acceptance evidence |
| `r1303-quasi-tight-root-128` | Endpoint equations with the same 12-iteration quasi-Newton candidate | 128 at 0.15625 us, root 1e-10 m/s | Prospective tight-root comparison in progress; does not assume the candidate window passes |
| `r1303-radau-prefix-128` | Two-stage Radau IIA with unsmoothed stage contact | 128 at 5/2.5 us, 2 ms prefix | Rejected first-step roots; absolute-coordinate force cancellation diagnosed and retained on `codex/r1303-radau-coulomb` |
| `r1303-radau-increment-prefix-128` | Same Radau equations, increment-preserving endpoint force evaluation | Same prefix | Corrected prefix/replay in progress; eight focused tests pass; not a full 10 ms pulse |

The completed 128-resolution 0.3125 us endpoint row replays exactly. Its
preliminary comparison with 0.625 us gives 7.00% final velocity difference,
so this next pair also fails; final whole-campaign provenance is still pending.

The 512/1024 static fixture family is now prepared and rechecked at the
unchanged 1e-6 N final force gate. See [preparation evidence](r13-03-finer-static-preparation.md).
It has not yet passed a dynamic spatial-refinement campaign.

## Source separation

- `414354c`: narrow Jacobian-boundary candidate and retained-failure regression.
- `1fc5618`: correction-matrix acceleration, not a new physical residual.
  Equivalent cherry-pick on the independent-reference branch: `8230e7c`.
- `8c8aaf0`: midpoint time-integrator experiment. This is a different method,
  not interchangeable with the endpoint reports.
- `429ca02`: longer approximate-matrix iteration experiment, single-step tests
  and timings only. It is not substituted into running campaigns.
- `9ad1de7`: assembled 12-iteration-fallback candidate with explicit accelerated
  dry/elastic independent-reference tests; those eight focused checks pass.
  Full regression passed all 1233 tests in `r1304-candidate-full`; source-bound
  evidence is retained in commit `a73c0c2` on that branch.

No active worktree's source is edited while its source-guarded run is active.
Commits of unchanged source and completed evidence do not alter a running
solver. Timings are measured on a shared, concurrently loaded host; cold
compilation, warm stepping and complete forward/replay costs are distinct.

## Acceptance still required

1. Complete the proposed window and replay its cases exactly.
2. Pass the existing one-percent aggregate **and local final-field** tests.
3. Compare spatial resolutions at temporally qualified steps.
4. Tighten the root tolerance within that accepted window.
5. Verify any accelerated complete trajectory against the original correction
   method; a one-step speed test is insufficient.
6. Assemble the final source-bound regression and runtime/limitation report.

Explicit window selection preserves its full parent report and lists excluded
cases. It cannot select failed cases and does not itself constitute a pass.
Original failures are not deleted when a finer window is tested.

## Higher-order and runtime investigation checkpoint

The corrected two-stage Radau 2 ms prefixes now complete and replay exactly.
The 5/2.5 us pair still differs by 8.3927% in final cable velocity. The
1.25/0.625 us pair improves to 2.4436% (displacement 0.01450%), but still fails
the unchanged 1% velocity gate. Finer-prefix evidence is retained in candidate
commit `15120ed`; prefixes cannot close the required full 10 ms pulse audit.

The three-stage, fifth-order Radau variant is now under investigation. Its
17 rooted-tree order conditions through order five, smooth spring convergence,
stiff-limit stability, cross-stage Jacobian and dry friction tests pass.
Together with the two-stage and retained linear-failure tests, this is 16
focused tests (`4415d9b`). Formal smooth order does not guarantee that order
at the nonsmooth contact transitions. Full-border 128-resolution prefixes at
2.5/1.25 us are running; compact-factor prefixes at 1.25/0.625 us are separate.

Larger-mesh short probes exposed an ill-conditioned Newton direction, not
physical high velocity. A 1e-12 correction-matrix reaction-diagonal
stabilization plus an absolute residual check recovers the retained failures
without changing the nonlinear equations or their tolerance. The 512/1024
ten-step probes replay exactly, with final root residuals around 1e-14 m/s
and no least-squares fallback. This is feasibility evidence, not refinement.

A compact factorization eliminates only explicitly verified uncoupled identity
variables. Three independent factor tests and the assembled 19 focused solver
tests pass (`77e5258`). In six alternating retained 512-resolution warm-step
measurements, median time decreases from 0.5948 to 0.5221 seconds, with exactly
identical states and stage guesses. Whole-prefix equivalence remains in
progress. Matrix construction also has exact sparse-array equivalence tests.

The tight-root endpoint 128-resolution, 0.15625 us full pulse completes and
replays exactly (`7ea69aa`): maximum root 9.9969e-11 m/s, forward 3474.10 s,
total including replay 6265.80 s. Comparison with the normal-root counterpart
awaits its completed campaign. This is not an accepted temporal window.

The Radau acceptance audit now requires an explicit factor implementation and
binds compact runs to the compact-factor source hash. Seven audit tests pass.
Earlier exploratory reports without this explicit metadata are not silently
promoted to acceptance reports; final qualification must be rerun with the
metadata-producing driver. No active campaign source has been edited.

The metadata-producing candidate is checkpointed as `6cc964e` on
`codex/r1303-radau-full-pulse`. Its solver preflight passed 26 focused tests;
the subsequent tightened acceptance contract passed eight tests separately.
Full 10 ms three-stage compact-factor campaigns are now running:
`r1303-radau5-full-128` and `r1303-radau5-full-256`, each at 2.5/1.25 us.
Their source tree is frozen. These are prospective qualification runs, not
an assertion that the selected meshes or steps will pass.
