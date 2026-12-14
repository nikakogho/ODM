# Does the panel fold coincide with the belt crossing?

**The same right-step drawing had both flags at 28, 56 and 112 points per ring.** On that drawing both front panels crossed the belt. The right front panel also folded through itself. At every resolution at least one triangle of that panel participated in both intersections.

| Drawing | Builds with a panel crossing the belt | Builds with a fold | Panels crossing the belt on each flagged build |
|---|---:|---:|---|
| Previous Lower bands | 5,428 | 0 | All six |
| Direct rim, level lower edge | 1 | 1 | Both front panels |
| Direct rim, curved lower edge | 1 | 1 | Both front panels |

Each row covers 5,428 builds. The counts and affected panels were identical at each resolution. The direct rim change cleared belt crossings on 5,427 builds and added one fold. Changing the lower edge alone added or cleared **zero** drawing-panel pairs. The exception is already present with the level edge. Any further diagnosis should focus on how the front panels meet the upper rim. The comparison cannot separate the change in panel shape from the change in where the ends meet the rim.

## What was paired

The [earlier survey](current-survey.md) counted self-intersections as folds and reported belt crossings separately. Its aggregate counts could agree even if the events occurred on different drawings. This comparison regenerates the right-step pose for all 5,428 paired sets of dimensions, preserving the order in memory. It compares the drawing and panel name within each case, then intersects those matches across all three grids. No survey dimensions or row identifiers are exported.

1. The previous Lower bands drawing places the panel ends inside the height of the belt. Crossings there reflect the original overlapping geometry.
2. The [direct rim drawing](waist-rims.md) matches the panel ends to the belt rims and keeps the lower edge level. The shoulder update has no effect on the surfaces checked here.
3. The [curved belt](belt-curve.md) changes only the lower edge. The level and curved drawings share exactly the same panel meshes.

The [geometry check](../scripts/panel_exception.js) uses the [original intersection rules](../scripts/rig_audit.js) on intact meshes. A shared boundary alone does not count as a crossing. When one panel has both flags, a second check isolates pairs of triangles to look for a self-intersection involving a triangle that crossed the belt. A positive witness links the two flags to a common triangle. It cannot establish an identical intersection point or which event caused the other. A missing witness would be inconclusive for a crossing that depends on neighbouring faces.

Resolution means the original number of samples around each ring, before [replacing arcs with panel columns](../desk/waist-rims.js). Each panel still has nine rows and five columns. Agreement across these grids tests ring sampling only. The audit concerns one virtual pose with zero-thickness surfaces. It cannot establish material behaviour or physical fit.

## Reproduce

The [survey script](../scripts/panel_exception.py) verifies the pinned survey inputs with the original loader, reproduces the published profile summaries and checks the 28- and 56-point counts against the earlier survey. It uses two local Node workers. Use a fresh output path for the [aggregate results](../project/panel-exception.json).

```powershell
.\.venv-contact-dev\Scripts\python.exe -B -m scripts.panel_exception --output tmp/panel-exception-repeat.json
.\.venv-contact-dev\Scripts\python.exe -B -m unittest scripts.test_panel_exception -v
```
