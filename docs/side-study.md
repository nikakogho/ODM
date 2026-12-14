# Can the gear tuck in beside the arms?

**The shared layout still puts the load too far back.** We kept the four front boxes fixed and let the other seven move into gaps beside the torso. All four combinations of mass and clearance miss a necessary condition for balance at rest on the short 60 kg model. The lighter case with touching boxes comes extremely close. Our estimates of the real box sizes are much less precise than this calculation.

[Dashboard](http://127.0.0.1:8765/#carried) | [Earlier balance result](rear-study.md) | [Results](../project/side-results.json) | [Aggregate check data](../project/side-proof.json)

## What the numbers mean

The 24 kg upper load has centre height Y and forward coordinate Z in millimetres. A higher position partly compensates for weight farther back. From the [pitch calculation](../scripts/rear_pitch.py), even the more favourable joint reference requires **Z + 0.057 Y of at least -58.834266 mm**. The table gives an optimistic upper bound on that score. A shortfall is a minimum change in the score, not a distance to move a particular box.

| Extra space on each rear face | Upper mass in boxes | Mass still unplaced | Score upper bound (mm) | Shortfall (mm) |
|---|---:|---:|---:|---:|
| None | 23.26 kg | 0.74 kg | -58.888 | 0.054 |
| None | 23.46 kg | 0.54 kg | -62.161 | 3.327 |
| 1 mm | 23.26 kg | 0.74 kg | -60.651 | 1.817 |
| 1 mm | 23.46 kg | 0.54 kg | -64.095 | 5.260 |

Values are rounded. The 1 mm allowance expands every face of each rear box, leaving 2 mm between two such boxes. We still give the unplaced upper mass zero volume and put it 420 mm high at the front edge, 263.5 mm forward. The [one earlier equilibrium](rear-study.md) allowed that mass to extend to 350 mm. Restoring that assumption adds 2.67 mm to the lighter bound and leaves both lighter cases unresolved. The 16 kg lower load remains centred and its installation is unresolved.

## How we checked the gaps

1. We reused the [occupied cells](cargo.md) for a short shape and two broader shapes, each at two mesh resolutions. We combined standing, 16 poses and 7,910 recorded instants from two clips of one performer. This checks a shared placement across three shapes. The balance requirement comes from the short example only.
2. The [search](../scripts/side_cells.py) allows continuous translation within a 620 mm width, heights from -150 to 420 mm and depths from -420 to 350 mm. Three mirrored pairs and one centred battery can use any permutation of their box dimensions along the axes. We check every depth interval, including pockets between surfaces. A 1 mm cell containing a sampled body or rig point rules out a translation interval only when the box necessarily covers that cell. We [added interior triangle points](../scripts/side_samples.js) to the earlier vertex and standing masks.
3. The surviving rear faces all lie at or behind -150 mm. For each quarter-millimetre translation interval, a [sampled triangle point](../scripts/side_depth.js) farther forward than -149.99 mm, strictly inside the common footprint, limits how far forward the box can extend. We round its depth forward and give the box the highest allowed position in the interval. Missed points and ignored collisions can only favour the layout.
4. Two boxes cannot contain the same interior point on the plane 148 mm behind the waist. We [subtract nonnegative prices](../scripts/side_limits.py) for points a box necessarily covers, maximise each group's remaining score independently, then add every price back once. We allow the box to retreat behind the plane to avoid all prices. The 5 mm spacing used to find prices places no restriction on box positions. The stored check data preserve the best score for each distinct set of charges, including the free retreat. Direct summation verifies the bounds without trusting solver convergence.

This excludes only the specified shared layout family in this virtual model. It does not rule out moving the front boxes, changing shapes or mass distribution, or adjusting individual placements at donning. No motion simulation from a new equilibrium was warranted. There is no evidence here of safe human use.

**Next we will test the short shape independently**, starting with 1 mm on each face. That will show whether fitting the broader shapes is what forces the short model's gear too far back.

## Reproduce

Use the [verified motion inputs](rig-replay.md), Python with NumPy, SciPy and ezc3d, Node and fresh output paths. Generate the three flank maps in [the order used for cargo](cargo.md) as tmp/a, tmp/b and tmp/c. Keep raw maps local. A full rebuild needs those inputs. The unit tests check the committed aggregate arithmetic and synthetic examples independently.

```sh
python -B -m scripts.side_samples --folder tmp/samples
python -B -m scripts.side_depth --folder tmp/depth
python -B -m scripts.side_results --folders tmp/a tmp/b tmp/c --interior tmp/samples --fine tmp/depth --proof tmp/proof.json --output tmp/results.json
python -B -m unittest scripts.test_side_results
node --test scripts/test_side_depth.js
```
