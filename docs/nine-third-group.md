# Does the smaller storage region help a third group?

**101 of 128 drawings passed all three checks with the trimmed region, up from 83.** It kept every previous pass and added 18. The [previous separate group](nine-holdout-joint.md) gained 21. Both comparisons favor the smaller region, with the harness accounting for most remaining exclusions.

| Drawings passing | Original, 881 cells per side | Trimmed, 725 cells per side |
| --- | ---: | ---: |
| Storage alone | 96 | 120 |
| Standing balance alone | 118 | 118 |
| Harness and existing gear alone | 109 | 109 |
| Storage plus harness and gear | 85 | 105 |
| All three checks | **83** | **101** |

The harness excluded 19 drawings. Among the remaining 109, storage excluded four and standing balance excluded another four with the trimmed shape. No existing gear box crossed the body, harness or storage region. The most frequent harness conflicts involved the waist and left forearm on nine drawings and the right hip panel and thigh on eight. Contact counts can overlap.

Both meshes confirmed all eight trimmed storage conflicts. Every one involved the body and four also involved harness surfaces. Four of the eight had already failed the separate harness screen. Across the two regions, 361,255 candidate cell queries led to 369,086 body-part checks because some cells needed multiple checks. All returned outside.

Keep the trimmed region as the comparison baseline. For the next harness change, count drawings recovered after all three checks. A lower contact count alone can leave the same drawings excluded.

## What the third group tests

The [comparison](../scripts/nine_third_group.py) fixed ranks 257–384 in the [existing seeded order](../scripts/nine_row_choice.py) before checking any outcomes. It reads both [ANSUR II files](../scripts/fit_study.py) at the pinned revision and verifies their hashes. All 384 participants across the three groups have distinct identifiers and distinct 13-measurement drawing profiles. Body mass stays separate from those dimensions.

The separation applies to this series of 60-pose comparisons. An [earlier standing and step study](../project/rig-coverage.json) used all 5,428 eligible survey records, including this group. The same motion schedule recurs throughout, with 58 selected frames from one performer and two synthetic poses. The result cannot establish population coverage, continuous movement clearance or transfer to a new performer.

## How the checks fit together

- The [baseline](nine-holdout-joint.md) keeps the same equipment plane rule and right hip panel. It checks the harness and nine equipment boxes in both 28- and 56-point meshes, plus bilateral hip-panel and thigh tests at 112 and 224 points. A single conflict excludes the drawing.
- The [storage screen](nine-holdout-complete.md) uses those same surfaces. It compares the original and trimmed regions on each drawing, pose and mesh. Each shape without a surface hit on a given pose receives [direct checks](../scripts/nine_direct_field.js) for any cells that could be inside body geometry. A surface hit on the larger shape cannot hide a containment problem on the smaller one. Any unresolved result excludes that drawing.
- The [standing calculation](nine-holdout-stance.md) checks the whole 60–120 kg wearer interval across four frozen load allocations and nine standing templates, with 28.1615 kg of equipment. Trimming moves the assumed position of stored mass. A drawing can therefore gain storage clearance and still fail standing balance.
- A separate synthetic control with a fractional stature change exercises standing and step on both mesh resolutions. The combined worker must exactly reproduce the earlier baseline and every category of the full storage grid before the counts can be published.

These are drawing and static balance checks. Actual packing, adjustment when putting the system on, loaded motion and physical fit remain unverified.

## Reproduce

[Aggregate report](../project/nine-third-group.json) · [Offline checks](../scripts/test_nine_third_group.py)

The first command checks the public archive and synthetic cases. A fresh replay needs Node, the motion study files and access to the pinned survey. Keep per-drawing results under the ignored local `tmp` directory. The second simulation command reads the cached geometry and performs the direct containment and standing checks.

```powershell
python -B -m unittest scripts.test_nine_third_group
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_third_group --folder tmp/third-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_third_group --folder tmp/third-repeat --paired tmp/third-repeat/paired.json --output tmp/third-repeat.json
```
