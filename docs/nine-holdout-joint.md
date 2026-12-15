# Does the smaller region still help on different bodies?

**99 of 128 independent drawings passed all three checks with the trimmed region, up from 78.** The smaller shape retained all 78 previous passes and added 21. Harness conflicts now account for most of the remaining failures.

| Check | Original region | Trimmed region |
| --- | ---: | ---: |
| Storage alone | 91 | 121 |
| Standing balance alone | 119 | 118 |
| Storage and balance | 87 | 115 |
| Existing gear and harness alone | 105 | 105 |
| All three | **78** | **99** |

Starting with the 128 trimmed cases, the harness excluded 23 drawings. Of the remaining 105, storage excluded one and standing balance excluded a further five. Six of the seven storage failures also had harness conflicts. The standing calculation uses 28.16 kg of equipment, separate from wearer mass.

## Which contacts changed?

The same 51 standing, step and turn poses excluded 12 drawings in the development group and 23 in the independent group. The nine additional poses flagged seven of those 23 again. Neither group had an existing equipment crossing in the 51 poses. The independent group had none in all 60.

| Contact, 51 common poses | Development drawings | Independent drawings |
| --- | ---: | ---: |
| Right hip panel and right thigh | 1 | 9 |
| Waist and left forearm | 5 | 8 |
| Waist and left thigh | 4 | 8 |
| Waist and right forearm | 2 | 7 |

The independent group also had yoke contacts with the head or neck. Several contacts can affect the same drawing. Removing one type of conflict need not recover every drawing it touched. The right hip panel and thigh are the first pair worth checking for overlap with the other failures.

## What was compared

- The [independent survey selection](nine-trim-holdout.md) uses 128 participants disjoint from the first 128, with separate checks on participant identities and measured profiles. Both storage regions were frozen beforehand.
- The [baseline replay](../scripts/nine_holdout_joint.js) uses the same per-drawing equipment plane and right-hip curve on all 60 poses. It tests both 28- and 56-point meshes and adds the original bilateral 112- and 224-point thigh checks. It compares selected positive controls against the earlier three-variant solver. A hit on either mesh or either fine probe excludes a drawing.
- The [storage results](nine-holdout-complete.md) are matched by drawing to the baseline and [floor balance](nine-holdout-stance.md). The latter checks four frozen load allocations and nine standing templates with the appropriate centre for each shape. We require the whole 60 to 120 kg wearer interval. A person's recorded mass and the simulated equipment mass are separate inputs.
- The [comparison](../scripts/nine_holdout_joint.py) publishes aggregate counts only. The two groups use the same baseline, so differences come from storage and its associated floor calculation. Counts by contact label include a drawing at most once per label, even if it failed in several poses.

This tests transfer to different body drawings, while reusing the motion schedule from one performer and two synthetic poses. It leaves most of the recorded motion, movement between frames, other performers, loaded motion, packing, adjustment and physical fit unverified. The fraction of drawings passing is not a population estimate.

## Reproduce

[Aggregate results](../project/nine-holdout-joint.json) | [Tests](../scripts/test_nine_holdout_joint.py)

The tests require only public records and synthetic inputs. For a new replay, use the private baseline turn records, survey and motion inputs, the ten-pose batches and the local paired file from the [60-pose storage replay](nine-holdout-complete.md). Use fresh output paths and keep all drawing-level files private.

```powershell
python -B -m unittest scripts.test_nine_holdout_joint
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_holdout_joint --folder tmp/holdout-joint-repeat --turns tmp/turn-531 --ten tmp/trim-holdout649 --paired tmp/holdout-complete655/paired.json --generate --output tmp/holdout-joint-repeat.json
```
