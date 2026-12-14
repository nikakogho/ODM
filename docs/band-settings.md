# What changes after sizing?

**Use three linked settings as the simple comparison. Keep nine linked settings for the standing check.** Nine linked settings reduce the largest standing percentage mismatch on nine builds compared with three upper and three lower choices. Four builds tie. The advantage does not carry through movement. Changing the starting size alone cannot keep the same panel lengths in these drawings.

Open [the comparison](http://127.0.0.1:8765/#sizing). The gold panel joins the waist and chest. On the shorter example, the inner edge measures 60.8% of its standing length in the right step and 109.4% in the bent-elbow pose. The two poses differ in torso and limb directions. The elbow alone does not explain the change.

## One choice per build

The [13 synthetic builds](rig-profiles.md) are combinations of survey medians. The [16 pose groups](rig-poses.md) come from two clips of one performer. The settings change the reference lengths against which we judge the same [Lower bands](combined.md) drawings. Every comparison retains 13 harness issues and zero equipment overlaps among 208 poses with the original arm directions and Turn only. No new garment geometry is simulated.

| Standing choice | Standing median | Standing worst | Moving median | Moving 95th percentile | Moving worst |
|---|---:|---:|---:|---:|---:|
| Fixed middle build | 8.97% | 17.53% | 25.28% | 45.74% | 66.56% |
| Three linked | 7.14% | 12.83% | 23.13% | 39.70% | 51.42% |
| Nine linked | 6.12% | 10.84% | 24.05% | 40.12% | 53.85% |
| Three upper by three lower | 7.14% | 12.83% | 23.01% | 39.70% | 51.42% |
| Continuous upper and lower | 5.26% | 10.36% | 23.40% | 39.81% | 52.50% |
| Individual standing edge lengths | 0% | 0% | 21.22% | 37.34% | 52.01% |

Each drawing contributes its largest absolute percentage deviation from the selected reference across 840 edges, including diagonals. We undo the viewer’s common height by multiplying each distance by stature divided by 640. This also scales the model’s arbitrary offsets. Common drawing units do not give fabrication dimensions.

The middle build supplies the baseline. Three linked settings scale all six panels to 90%, 100% or 110%. Nine linked settings span the same range in 2.5 percentage point increments. The split menu chooses independently for the four upper and two lower panels. The ranges are sensitivity assumptions. We minimize the largest percentage discrepancy at standing and freeze every choice before applying the poses. For continuous adjustment the minimizing scale is the midpoint of the smallest and largest standing ratios in each family.

Splitting the three settings gave exactly the same standing peak as three linked settings on all builds. Only the smaller-waist, shorter-back build selected two different scales. Its motion scores improved in 15 poses and worsened in the left turn. The other 192 drawings tied. Compared with nine linked settings the split menu improved 90 poses, worsened 54 and tied 64. Checking the maximum absolute distance instead gave 88, 56 and 64. At standing the split improved absolute distance on two builds despite never improving peak percentage.

## Is it just one short edge?

For observed lengths between a and b, the smallest possible maximum percentage discrepancy for a single constant target is 100 × (b − a) / (b + a). The target (a + b) / 2 equalizes the two errors. Even giving every edge its own fixed target with advance knowledge of all poses leaves a peak of at least 28.58% on the shorter example. The observed 53.85% worst case with nine linked sizes is a separate result on a different build.

We checked all five lengthwise paths on each panel, summing eight adjacent edges per path. The same inner path on the left front gave the largest upper-panel bound in every build, ranging from 21.36% to 28.58%. Replacing that path with the direct distance between its endpoints changed the bound by less than 0.015 percentage points in each build. So the movement of the ends matters even if the mesh points are redistributed. The worst lower-panel path bounds ranged from 7.52% to 8.20%.

## Do the 16 poses capture the extremes?

**No.** We kept all standing choices fixed and replayed 662 sampled poses on each of 13 builds. The two clips contain the same performer who supplied the pose groups. Sixty of 722 scheduled times lacked markers and were omitted. Harness issues and equipment overlaps reproduced the earlier counts of 591 and zero across 8,606 drawings.

| Choice | Median | 95th percentile | Worst | Drawings exceeding the same build’s 16-pose peak |
|---|---:|---:|---:|---:|
| Three linked | 22.30% | 46.76% | 98.20% | 749 |
| Nine linked | 22.68% | 47.76% | 98.54% | 722 |
| Three upper by three lower | 22.24% | 47.25% | 98.20% | 742 |
| Individual standing edge lengths | 20.21% | 48.60% | 100.54% | 753 |

The split improved 514 drawings over three linked settings, worsened 60 and tied 8,032. The whole difference comes from one build. Keep the split as a comparison. The data do not justify requiring a second control.

Every menu’s largest single-edge mismatch occurred on the left back during a right-step sample in clip 01_02. In contrast, the largest whole-path bound across upper panels moved from the left front to the right front for every build. Those bounds ranged from 26.37% to 35.80%. The shortest and longest samples came from different clips. This measures the range across recordings, not a single transition. On the shorter example, the right front ranged by a factor of 2.12 and the displayed left front by 2.09.

**Next compare movement on both sides.** Separate changes in the endpoints from changes introduced when the drawing follows the torso. Keep the actual right-step samples and check the front and back together before changing the layout.

## Reproduction

The [sizing script](../scripts/band_settings.js) produces the [pose comparison](../project/band-settings.json). The [sample runner](../scripts/band_replay.py) and [worker](../scripts/band_replay.js) reproduce the [recording summary](../project/band-replay.json) with the [local source clips and dependencies](rig-replay.md). Use fresh paths. Tests read the published summaries and recalculate the viewer grid offline.

```text
node scripts/band_settings.js tmp/size-repeat.json
python -B -m scripts.band_replay tmp/recordings-repeat.json
node --test scripts/test_band_settings.js scripts/test_band_replay.js
```

The result applies to geometric correspondence on virtual surfaces. No measured panel motion, material stretch, adjustment travel, load capacity, user fit or suitability for human use follows from it.
