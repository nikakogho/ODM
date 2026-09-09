# Deliberately interrupted exploratory run

This run is incomplete and is not an acceptance result. It was stopped after
the preceding 128-resolution, 5/2.5-microsecond midpoint comparison completed
with exact replay but failed final displacement (3.43%) and velocity (86.55%)
refinement. Compute was redirected to the endpoint-method candidates, whose
earlier local temporal errors were substantially smaller.

This does not prove that the midpoint method cannot converge at finer steps.
It records a resource/prioritization decision, not a physical infeasibility.
The saved input fixture and last progress snapshot are retained. There is no
completed forward/replay result for this run and no final source-guard seal.
The candidate implementation is retained in commit `8c8aaf0`.
