# What did every twelfth frame miss?

**Both layouts crossed the harness in the same nine drawings under both waist estimates and both meshes. Every one fell between the earlier samples.** The layouts use the same nine estimated boxes and the same standing adjustment as in the [representative poses](nine-boxes.md). We froze the lower thigh position and moved both layouts with the torso.

[Compare on the dashboard](http://127.0.0.1:8765/#budget) · [Counts, surface pairs and runs](../project/nine-clip.json) · [Earlier sample](nine-motion.md)

## One recording, two estimates of waist movement

The first recording contains 4,346 time points. At 3,224 we could estimate the waist with either three or four markers. We replayed both estimates on each of 13 synthetic body shapes. That gives 41,912 matched drawings per layout. Each drawing is one shape at one time. We counted a drawing once even if several parts crossed.

| Crossings on both ring meshes | Flat | Stack |
| --- | ---: | ---: |
| Original three markers | 154 | 154 |
| Alternative four markers | 20 | 20 |
| Both estimates | 9 | 9 |
| Same box and surface across all four checks | 9 | 9 |

The first two rows require the 28 and 56 point meshes to flag the same drawing. Agreement across both estimates requires all four checks to flag it. The stricter last row requires at least one identical box and surface pair across all four checks within a layout. Box numbers refer to the [earlier geometry](../project/nine-boxes.json). The lowest two boxes are limiters on Flat and brakes on Stack.

## How much did the sample miss?

The nine drawings were spread over five instants and five synthetic shapes. They formed seven runs lasting up to three consecutive frames. Sampling every twelfth frame missed all seven runs. The earlier three problem instants accounted for five of the nine drawings. Checking the rest of the recording found four more.

The bottom right box crossed the waist belt in eight of the nine drawings and the right back panel in three. Two drawings had both. No body surface crossed a box. Neither layout had a unique flagged drawing on either mesh or waist estimate. This recording gives no clearance advantage to the narrower layout.

Changing how the waist was estimated removed 145 flags and introduced 11 others. We do not know which estimate is more accurate. The nine shared drawings are the first cases to check against any revised placement. Keep the other 156 as sensitivity checks.

The calculation splits a run whenever a frame is missing, the shape changes or the crossing disappears. The sampling clock uses every twelfth raw frame. Dropping incomplete frames does not reset that clock. The [earlier checks](nine-motion.md) reproduced the three selected problem instants and 270 matched scheduled instants before we extended the comparison.

## Keep the missing data separate

Another 504 instants had enough markers for the original estimate only. Neither layout had a crossing in those 6,552 drawings on either mesh. This group cannot tell us whether the alternative estimate would have introduced a crossing.

The remaining 618 instants lacked required input markers. We excluded them. The second recording has no fourth waist marker. The next check uses its original estimate and keeps it separate from this paired comparison.

One performer supplied both recordings. The 13 shapes are synthetic medians. This study measures box intersections with body and harness surfaces at recorded instants. It leaves movement between instants, equipment thickness beyond the proxies, pressure, balance and loaded movement unresolved. The frame, rollers, line storage and harness mass remain outside the nine boxes. The result cannot establish fit or authorise human use.

## Reproduce

Use the simulation environment with Node, NumPy, ezc3d and access to the pinned [source recordings](rig-replay.md). Run the [comparison](../scripts/nine_clip.py) with a fresh output path. The [batch runner](../scripts/nine_batches.py) stores only crossing results and checksums in the ignored `tmp/nine-clip-cache` directory. It checks the input hashes and batch digests before reuse. Only aggregate results are published.

```sh
python -B -m scripts.nine_clip --output tmp/nine-clip-check.json
python -B -m unittest scripts.test_nine_clip
```
