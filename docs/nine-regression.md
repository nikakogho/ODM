# Did the new position create crossings elsewhere?

**Both virtual layouts went from 292 affected drawings to zero across the two recordings.** Moving all nine boxes 10 mm farther behind the torso removed the earlier crossings and introduced none among the 102,538 previously clear drawings. Keep this offset for the next balance comparison. Neither shape has a clearance advantage in this screen.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results by layout, mesh and waist estimate](../project/nine-regression.json) · [How the offset was chosen](nine-shift.md) · [Earlier conflicts](nine-recheck.md)

## What was checked?

A drawing is one virtual shape at one recorded instant. We replayed each complete instant on all 13 shapes. A crossing on any mesh, available waist estimate or layout counts once. The two alternatives also had identical totals when counted separately. Flat projects 57.9 mm less behind the torso. Stack is 126 mm narrower.

| Recording and waist coverage | Complete instants | Drawings | Originally affected | Previously clear | Affected after shift |
| --- | ---: | ---: | ---: | ---: | ---: |
| First, three and four markers | 3,224 | 41,912 | 165 | 41,747 | 0 |
| First, three markers only | 504 | 6,552 | 0 | 6,552 | 0 |
| Second, three markers only | 4,182 | 54,366 | 127 | 54,239 | 0 |
| Total | 7,910 | 102,830 | 292 | 102,538 | 0 |

The [first recording](nine-clip.md) lacks complete inputs at 618 instants. The [second](nine-second.md) lacks them at 116. Neither gap counts as clear. Both recordings come from one performer. We chose the offset using a subset of these movements, so the replay tests for regressions and cannot establish performance on independent motion.

## Controls

- Recomputed the unchanged and shifted layouts from one scene for each available pose and waist estimate at both 28 and 56 points per ring. Each virtual body retained the same [standing adjustment](nine-boxes.md). The shift adds 10 mm to that adjustment. It does not change the height, harness surfaces or box spacing.
- Checked each original box and surface result against the earlier full runs. The second replay starts at its own first instant. The older stored results include a 313-instant control prefix which we skip for that comparison.
- Recovered the earlier shift results for all previously affected cases. Counted newly affected drawings in the complementary set, separately by layout, waist estimate and mesh.
- Skipped a surface only when every vertex was in front of the nearest original box plane, allowing a small numerical tolerance. Projection onto the torso axis is linear, so the triangles between those vertices also stay in front of both placements. The unfiltered calculation checked every flagged case and both ends of each batch.

## What is still open?

The screen checks intersections with modelled surfaces. It gives no minimum gap and misses motion between frames, material thickness and complete enclosure. The [nine estimated boxes](box-audit.md) omit a frame, rollers, line and connections. The harness itself still has [thigh conflicts](band-turn.md). Fit, strength, loaded motion and safety remain unverified.

Next, check whether the different box positions change the [earlier balance result](layout-split.md). Keep the two equipment mass estimates distinct and separate from wearer mass. A position that avoids surface crossings can still place too much mass behind the torso in the model.

## Reproduce

Use the recording environment described for the [first](nine-clip.md) and [second](nine-second.md) replays. On a new machine populate both original caches first. The [batch driver](../scripts/nine_sweep.py) and [geometry check](../scripts/nine_sweep.js) save local results without poses. Each run has its own time limit. The [comparison](../scripts/nine_regression.py) reuses checkpoints after verifying their source, input and result hashes.

```sh
python -B -m scripts.nine_sweep first
python -B -m scripts.nine_sweep second
python -B -m scripts.nine_regression --output tmp/nine-regression-check.json
python -B -m unittest scripts.test_nine_regression
node --test scripts/test_nine_sweep.js
```
