# Does the gap survive movement?

The [follow-up study](segment-results.md) checks the position of the boxes against the climb model.

**A small tilt brings the overlaps back.** The [earlier position](pack-rise.md) cleared every tested drawing at a fixed distance. After a two-degree tilt, 438 survey models had a crossing under one estimate of hip movement and zero under another. The difference matters more than the apparent precision of the gap.

[Try the movement comparison](http://127.0.0.1:8765/#packsize). The two pictures show the middle example in the starting position. The bars count models where at least one of the selected movements introduced an overlap.

## How fragile was the fixed position?

We used the raised pair, 11 mm farther back than the starting drawing. Each survey column counts a model once across eight poses, two ring resolutions and two equipment motions. The second column uses an additional waist marker in the three poses where it is available. The replay uses the original estimate on 13 examples at every complete time. The values below are counts of virtual models or drawings, with no inference about population rates.

| Extra movement | Original hip estimate, 5,428 models | Extra marker, 5,428 models | Complete replay, 102,830 drawings |
| --- | ---: | ---: | ---: |
| Fixed | 0 | 0 | 0 |
| Up to 1 mm shift per axis | 2 | 0 | 0 |
| Up to 5 mm shift per axis | 168 | 0 | 0 |
| Separate tilts of 0.5 degrees | 3 | 0 | 0 |
| Separate tilts of 2 degrees | 438 | 0 | 0 |

The [movement report](../project/pack-tilt.json) separates direction and motion. At two degrees, turning with the back panels affected 104 models at the left shoulder strip. Following the torso affected 348 models at the waist, including 13 with a right back strip overlap. Fourteen models appear in both groups. The smaller tilt flagged one shoulder and two waist cases. The 13 examples missed the entire effect.

The movement amounts are illustrative. The two boxes move together. Each tilt rotates the pair about its shared midpoint, once in each direction about each local axis, for six tests at each angle. There is no interpolation between angles. Shifts use the full range on all three local axes at once. Expanding each half-length by the shift is equivalent to taking the union over those translations. A flag means at least one position gives a crossing.

## What does extra space cost in the standing model?

For a conservative check, let R be the distance from the midpoint to the farthest corner. A rotation by angle A about any axis through that midpoint moves each point by at most 2R sin(A/2). Adding that amount and the translation range to each half-length encloses all such positions. Some corners of the enlarged box are unreachable. An overlap with that larger box is inconclusive.

| Range in the simulation | First whole mm with no overlap of the tested volumes | Combined centre moves back at 60 / 90 / 120 kg |
| --- | ---: | ---: |
| Fixed | 11 | 3.2 / 2.6 / 2.1 mm |
| Translation up to 1 mm per axis | 12 | 3.5 / 2.8 / 2.3 mm |
| Translation up to 5 mm per axis | 16 | 4.6 / 3.7 / 3.1 mm |
| Conservative envelope for 5 mm and any rotation up to 2 degrees | 28 | 8.1 / 6.5 / 5.4 mm |

The last row is a sufficient separation for the enlarged virtual volumes. It cannot establish the smallest separation for the combined motion. The [mass calculation](pack-offset.md) translates the same 35.3 kg group within a 62.1 kg equipment estimate. The values describe the shift to the centre of each scenario before any imposed wobble. No material, attachment mass, contact forces or deformation are represented. The [120 kg contact failure](carried-peak.md) remains a separate open issue.

## How far do the panels actually move in the model?

We compared three ways of following the same rotation. The first turns about the original torso reference. The second adds half the translation inferred from the ends of both back strips. The third uses the entire fitted translation. Each keeps the two boxes rigidly paired. We measured movement relative to the boxes at 70 strip points excluded from the four-point fit. Each drawing yields the root mean square displacement of those points relative to standing. Lower values mean the gear follows the drawn panels more closely.

In the [original 8,606 sampled drawings](../project/panel-follow.json), 7,846 fitted translations exceeded 5 mm on at least one axis. The median translation magnitude was 16.0 mm. The changes are inferred from moving points on virtual surfaces. They cannot identify how real gear would move. The illustrative small shifts and a change in the underlying motion assumption answer different questions.

With the original hip estimate, the eight survey poses at 11 mm gave one shoulder overlap under both halfway and full translation. The extra marker estimate gave zero. At 16 mm none of those overlaps remained. These checks involve no additional tilt or shift.

The [complete replay](../project/follow-complete.json) found lower relative movement with full translation in every one of 102,830 drawings on each grid. Its 95th percentile fell from 41.57 mm to 21.27 mm. At zero additional rear displacement, the finer grid flagged 185 drawings for full translation and 18 for rotation alone. At 11 mm both counts were zero. Matching the panel movement helps with relative displacement, but its one remaining survey conflict and the missing connection prevent a design choice on this evidence alone.

## Does the illustrated equipment match the climb simulation?

There is a separate accounting problem. If the 35.337 kg group in the rear boxes moves entirely with the upper segment, the remaining 26.806 kg can give the lower segment at most **43.14% of the equipment mass**. This is an intentionally generous ceiling. It assigns every other retained item to the lower segment. Wearer mass is separate.

| Equipment assigned to lower segment | Mass available on upper segment | Upper allowance left after drive and power |
| --- | ---: | ---: |
| 40% | 37.286 kg | 1.949 kg |
| 45% reference | 34.179 kg | Short by 1.158 kg |
| 50% | 31.072 kg | Short by 4.265 kg |

The [120 kg comparison](carried-split.md) found that only the 50% case met the contact criterion under the forward disturbance. That result cannot be attributed to a drawing with the entire illustrated group assigned to the upper segment. No interpolation between tested fractions is justified here.

The [accounting check](../project/segment-scope.json) also relaxes the assumption by fixing only the drive and holding group on the upper segment. At 50% that leaves just 0.235 kg there for all other entries. Neither accounting choice establishes where the moving mass belongs. The back panels span both body regions and the current ledger supplies no measured split. The next task is to check which of the other entries can be assigned from existing evidence before rerunning the climb model.

## Repeat the comparison

Use the [same recordings and survey inputs](pack-rise.md) with Python, NumPy, ezc3d and Node. Run from the repository root using fresh output paths. Each command checks the relevant earlier reports. Replays may take several minutes.

```text
python -B -m scripts.pack_tilt --output tmp/new-tilt.json
python -B -m scripts.panel_follow --output tmp/new-follow.json
python -B -m scripts.follow_complete --output tmp/new-complete.json
python -B -m scripts.segment_scope --output tmp/new-segments.json
node --test scripts/test_pack_tilt.js
python -B -m unittest scripts.test_pack_tilt
```

The [movement calculation](../scripts/tilt_trials.js) keeps complete triangles near the largest envelope and uses the earlier [interval calculation](../scripts/rise_windows.js). We checked the filter against complete surfaces on synthetic tests and 13 selected challenging survey drawings per grid. The [translation comparison](../scripts/panel_follow.js) checks that both boxes move together. The report also verifies the squared displacement identity for a halfway translation.
