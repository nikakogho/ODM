# Does the right hip change help in the opposite turn?

**Keep the right hip curve for the next model.** It recovered five drawings across the complete set of 51 poses. It made no difference within the newly tested right turns. Adding its left counterpart changed no recorded conflict. The remaining 12 drawings need other changes.

[Comparison](../project/nine-turn-pair.json) | [Recorded poses and panel changes](../scripts/nine_turn_pair_cases.py) | [Earlier one-sided comparison](nine-hip-cell.md)

## What changed

Each of 128 virtual drawings kept its standing equipment position and the 10 mm inward shift of the two upper equipment rows. The nine boxes stayed on their original sides. We tested the original hip panels, the previous right-side change and that change with a mirrored left counterpart. All three variants used the same body and equipment for each pose.

Only the panel change was mirrored. Its lateral displacement changes sign on the left. Because the panel grid runs the other way around the left leg, right vertices in columns 3 and 4 correspond to left columns 1 and 0. The same eight interior-row vertices shift on each side. Both ends, mesh topology and all other surfaces remain fixed.

## Why the two turn sets have different lengths

The two recordings marked 01_02 and 01_04 supply 13 and 12 scheduled left turns, and 9 and 15 scheduled right turns. We used their 49 individual avatar poses plus standing and a right step. We excluded the separate viewer summaries. These are samples from recordings, with no shared endpoint or one-to-one matching between directions. The torso-right vector projects to angles of 10.27 to 21.09 degrees in the horizontal x-z plane on left turns and -18.13 to -12.38 degrees on right turns. The projection describes the avatar.

We matched the drawings across all observations. Each drawing counts once even when it fails more than one check, more than one pose or both turn directions.

## Results

| Panels | Clear across original 27 poses | Clear across 24 additional turns | Clear across all 51 | New gear conflicts |
| --- | ---: | ---: | ---: | ---: |
| Original | 111 | 123 | 111 | 0 |
| Right curve | 116 | 123 | 116 | 0 |
| Both curves | 116 | 123 | 116 | 0 |

Five drawings had a harness conflict during the additional turns. All five also failed at least one original pose. The right upper arm crossed the chest band on two drawings. The right forearm crossed the waist on two and the right hip panel on one. Both thigh bands crossed on one drawing. These labels overlap. No equipment conflicts appeared on any of the 128 drawings.

We first reproduced the earlier 27 poses under the exact [previous mesh checks](nine-fit-misses.md), including all named conflicts on the original meshes and the tighter right thigh check. The comparison above uses the 28 and 56 meshes for every surface and adds 112 and 224 points around **both** thighs for the two same-side hip checks. The added left thigh check did not change which drawings cleared the original poses. Comparing the full sets of affected drawings, poses and named pairs showed that adding a left curve produced no new or removed crossings.

On the curved panels all triangle normals retained a positive dot product against the original. The largest triangle edge change was under 1.84%, and each panel's total area changed by less than 0.17%. The result gives no indication that changing the left hip surface would resolve any remaining harness conflict. The next useful comparison concerns arm clearance in both turn directions.

These checks compare sampled virtual surfaces. They do not measure the clearance distance, how fabric responds to load, real adjustment, balance or movement between the poses.

## Reproduce

Use the same local survey and contact environment as the [standing comparison](nine-donning.md). Use a fresh scratch folder and output path. Keep the individual masks local.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_turn_pair_cases --folder tmp/turn-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_turn_pair --folder tmp/turn-repeat --output tmp/turn-repeat.json
python -B -m unittest scripts.test_nine_turn_pair
```
