# Where the panels meet the bands

**Keep the original drawing as a control.** [See the waist close-up](http://127.0.0.1:8765/#joins). Sharing edges fixes a mismatch in the drawing. Even with coincident edges, upper and hip panels still cut across the belt on every standing build. Test ending the panels at opposite belt rims next.

## What moves?

In the [Lower bands layout](combined.md), four upper panels connect waist to chest. Two hip panels connect thighs to waist. Each end has five points. For every build the [matcher](../desk/rig-joins.js) finds the nearest triangle on the intended band for each of these 60 points in standing. It saves the triangle indices and weights within that triangle. In subsequent poses it compares each panel point to that same weighted location. Drift means the change in the offset vector since standing, measured in the chest, pelvis or corresponding thigh frame. This removes rigid rotation of the band frame.

| End | Largest standing distance | Largest distance to tracked point | Largest drift | Largest distance to nearest surface |
|---|---:|---:|---:|---:|
| Chest | 0.332 | 0.332 | 0 | 0.332 |
| Waist, upper panels | 0.361 | 6.522 | 6.705 | 5.702 |
| Waist, hip panels | 0.990 | 0.990 | 0 | 0.990 |
| Thigh | 1.028 | 1.028 | 0 | 1.028 |

The last three columns are independent maxima over 8,606 drawings with 28 points around each ring. A full stature spans 640 drawing units. Unsigned distances do not indicate which surface is outside. The nearest surface can move to a different triangle each time. In the [endpoint results](../project/band-joins.json), each distribution summarizes per-drawing maxima. The field `changed` counts values above 0.0000001 drawing units. Only the drift count measures change since standing. The threshold filters numerical noise.

Only upper-panel waist offsets changed. Drift appeared in 109 of 208 grouped drawings, then 3,802 of 8,606 drawings from the recordings. With 56 points per ring the counts were 109 and 3,806, with a recorded maximum of 6.588. More points around the belt leave the same 34-unit vertical span between its two inner rows. The greatest original drift was at the right front on the smaller-shorter profile in the first clip. The dashboard illustrates a different, reproducible grouped pose on the short profile. It shows the distance to a tracked point, rather than drift.

## Why did the waist move?

The raw upper ends and raw belt are fixed in the pelvis frame. The contour operation moves each vertex independently to follow the torso. The upper ends sit halfway between two belt rows. Moving the ends directly gives a different result from interpolating between those rows after they move.

The [comparison](../scripts/waist_ring.js) first checks the raw drawing, then compares three contoured drawings. The middle row uses the original 28 angles at the panel height. The [shared row](../desk/waist-ring.js) substitutes the exact panel edges along its four contact arcs before applying the same contour operation. The panel positions and reference lengths stay unchanged. The two meshes still have separate indices.

| Recorded drawings | Original | Middle row | Shared row |
|---|---:|---:|---:|
| Upper waist drift in clip 01_02 | 2,373 | 478 | 0 |
| Upper waist drift in clip 01_04 | 1,429 | 73 | 0 |
| Largest drift in drawing units | 6.705 | 0.974 | 0 |
| Largest distance from an edge midpoint to belt | 5.785 | 0.404 | 0 |
| Upper panel crosses belt | 8,606 | 8,606 | 2,760 |
| Hip panel crosses belt | 8,606 | 8,606 | 8,606 |
| Crossing beyond the strip next to the belt | 3,066 | 2,642 | 2,636 |
| Original harness checks flagged | 591 | 591 | 591 |
| Turn only equipment overlap detected | 0 | 0 | 0 |

Before contouring, no upper waist drift was detected. In the grouped poses the middle row left four cases of drift, and the shared row left none. The shared row matches the upper waist edges by construction. The replay also checks all 16 upper edge midpoints. Matching endpoints alone says little about the rest of a panel.

The earlier harness check covers panel and band intersections with the body, folds, panel pairs, opposite thigh bands and degenerate triangles. It omits panel-to-belt crossings. We separately compared all six panels with the primary waist surface. In the [row results](../project/waist-ring.json), `upper`, `hip` and `beyond` count drawings with a crossing. A strip is the eight triangles between adjacent panel rows. The last category includes either panel family and excludes triangles in the one strip adjoining the belt. Counts overlap. Added and cleared compare the set of affected panel names per drawing. A drawing can gain one panel and clear another. The shared row added a crossing on a previously unaffected upper panel in one drawing and added a crossing beyond the adjoining strip on a previously unaffected panel in six drawings. This is why the lower total alone does not justify switching.

The [recordings](rig-replay.md) contain one performer and 662 usable samples out of 722 scheduled times, drawn on [13 virtual builds](rig-profiles.md). Repeated poses are correlated. This comparison tracks zero-thickness surfaces in sampled poses. It cannot establish fit, load transfer, strength, material behavior, adjustment range or suitability for a person.

## Repeat

The offline tests recompute standing and 16 grouped poses on every build and verify the saved source hashes and summaries. The other commands require the local recordings and dependencies from the recording study. Use fresh output paths. The second study checks its controls against the published first study by build and clip. Only aggregates are published.

```text
node --test scripts/test_band_joins.js
python -B -m scripts.band_joins --output tmp/band-joins-repeat.json
python -B -m scripts.waist_ring --output tmp/waist-ring-repeat.json
```
