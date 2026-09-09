# Sharp regularized reference: final segment completed

The 32-subdivision balanced-tail epsilon=1e-6 m/s, relative-tolerance=1e-4
reference now reaches the end of the 10 ms pulse. It was extended from the
last complete 9 ms macro state of the failed 1,200-second campaign, with
identical hashed physical solver sources and fixture bytes. The new 9-to-10 ms
segment replays exactly. **This is not full-campaign restart certification:**
`restart_exact` remains false and `segment_restart_exact` is true.

Final angle: 0.00014833188450228386 rad.
Final spin: -0.16324461546010038 rad/s.

The 10 us unsplit dry-friction experiment ends at 0.000145910914 rad and
-0.163036394 rad/s. The spin is close, but the angle differs by about 1.63%.
This cross-method observation does not pass the 1% gate and is not a dry-limit
proof: the regularized method still has a finite epsilon and loose tolerance,
and the dry method still has time/space/root refinement requirements.

The epsilon=1e-4, relative-tolerance=1e-7 final segment also completed on the
separate mesh-refinement branch. It ends at 0.00019781241653670016 rad and
-0.18025055063450826 rad/s. Its new segment replays exactly, but the earlier
failed prefix likewise prevents a whole-campaign restart claim. The large
change between epsilon=1e-4 and 1e-6 shows why the faster smooth law cannot be
silently treated as a qualified dry-friction replacement.

The preserved resume report's row-level `statistics`, `elapsed_s`,
`total_with_restart_s` and `last_internal_diagnostic` are inherited from the
failed parent. They are historical prefix metadata, not timing/counters for
the extension. The top-level `elapsed_s` is the new extension plus replay.
Do not use those inherited row fields for runtime comparisons.

Evidence is in `simulation/results/r13-stage-predictor-final-segment`.
No R13 seal, actual tail controller, moving carrier or supported-body result
is established by completing this short numerical reference.
