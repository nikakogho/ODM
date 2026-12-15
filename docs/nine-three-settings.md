# What happens if the pack has only three positions?

**The closest of three pack positions retained 95 of 99 previous passes. A model-assisted choice retained 98.** Even after that model-assisted choice preserved all 99 in the two standing checks, one drawing developed an equipment crossing in another pose. Keep the original placement as the comparison standard.

| Position rule | Position changed, of 128 | Static checks clear, of 128 | Equipment crossings, drawings | All checks clear, of 128 | Lost from original 99 | Gained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 0 | 118 | 0 | 99 | 0 | 0 |
| Nearest | 81 | 115 | 11 | 95 | 4 | 0 |
| Round up | 81 | 116 | 8 | 96 | 3 | 0 |
| Standing screen | 83 | 120 | 10 | 98 | 1 | 0 |

The two static checks cover equipment crossings in standing and balance over the full wearer mass interval. The equipment column counts drawings with at least one crossing in any pose, including drawings already excluded by other checks. All four rules kept the storage result at 121 of 128. No moved box crossed the trimmed storage region.

Of the 99 original passes, nearest lost three to equipment crossings in standing and a fourth only during movement. Rounding up lost two to balance and one to a crossing only during movement. No rule recovered a previous failure. The next useful comparison is to apply these same rules unchanged to different drawings before considering a simpler adjustment range.

## Why the standing screen missed one

The original standing estimate went beyond the largest position. At the **175 mm cap**, equipment cleared the standing pose and the floor calculation passed. Both mesh densities then flagged the same eight moving poses across the two clips. The saved flags combine box crossings against body and harness, so they cannot identify which box or surface was involved.

A standing check can flag estimates above the cap. Five of the 104 drawings that originally cleared geometry and storage exceeded it, and one of those five had no equipment crossing at 175 mm in any sampled pose. Exceeding the cap warns that the model is moving the pack closer than originally estimated. It does not predict the crossing by itself.

To trace this from the existing private batches, restrict the original 104 to positions with crossings only after standing. Three drawing and position combinations remain. Both meshes agree on 16, 10 and 8 affected poses respectively. The first combination changed away from an original position already among the three choices. That could only happen if the original position failed the standing screen. The second had an estimate beyond the [185 mm maximum among the original 99 passes](nine-donning-range.md). The remaining combination used only the original estimate and 175 mm, identifying the loss without a new simulation.

## Post hoc sensitivity to the position limits

**Keeping the original position above 175 mm restores all 99 original passes in these paired records.** This is an unvalidated follow-up chosen after examining the loss. It only switches between two recorded outcomes per drawing. No settings were tuned and no additional simulation was run.

| Standing-screen fallback | Drawings using fallback | Added positions observed | Total positions | Positions changed from original | Passes retained | Gains |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| None | 0 | 0 | 3 | 83 | 98 | 0 |
| Above 175 mm | 10 | 4 | 7 | 73 | 99 | 0 |
| Outside 155 to 175 mm | 59 | 8 | 11 | 24 | 99 | 0 |

The original assignments across 128 drawings include 10 above the cap at 180, 185, 190 or 195 mm and 49 below the lowest position at 135, 140, 145 or 150 mm. Every fallback replaces a changed position. Both fallbacks include the single lost drawing. Neither can lose another original pass by restoring its original choice, and the standing screen gained no passes to begin with.

For a separate comparison, freeze the upper-only rule now. If the original standing estimate exceeds 175 mm, keep it unchanged. Otherwise use the standing screen below. The seven positions reflect this sample. A new group may require further positions under the same rule.

## How the model chooses a position

The [standing comparison](nine-donning-range.md) identified 155, 160 and 175 mm as one set that could keep all 99 previous passes in standing. That calculation could pick the most favorable position for each drawing. Here the model has to pick a position **before seeing the movement or storage results** and keep it throughout. Larger numbers put the nine equipment boxes farther back in torso coordinates.

| Rule | Input and choice |
| --- | --- |
| Original | Use the [existing estimate](nine-holdout-joint.md) based on the rear extent of a standing drawing. This already rounds up in 5 mm steps. |
| Nearest, primary comparison | Pick whichever of the three positions is closest to that estimate. Break ties toward the rear. |
| Round up | Pick the first position at or beyond that estimate, capped at 175 mm. This differs from nearest only when the estimate is 165 mm on this grid. |
| Standing screen | First discard positions with a standing equipment crossing or a floor balance failure anywhere in the 60 to 120 kg wearer interval. Pick the closest remaining position, breaking ties toward the rear. If none survive, retain the nearest result and its failure. |

The standing screen is a model-assisted best case for the two static checks. It uses the same four load allocations on nine frame templates and a separate 28.16 kg equipment mass. No selector uses the survey participant's recorded mass to relax the interval.

## What changed in the replay

The [comparison](../scripts/nine_three_settings.py) pairs all 128 drawings by their private order. It checks every distinct selected position, including the original, against the body and harness on both mesh densities for all 60 poses. It separately checks the moving boxes against both sides of the trimmed storage region on all poses. That intersection uses only the posed box frames and the pelvis-fixed cell grid, so it is evaluated once per pose and position.

The panel geometry, body and storage cells remain fixed between rules for the same drawing and pose. We reuse the original [harness checks](nine-holdout-joint.md) and [storage checks](nine-holdout-complete.md) for these unchanged parts. Reuse requires zero original box crossings and zero original box-to-storage overlaps. The comparison also verifies each selected position's standing crossings against the earlier standing replay.

The 128 drawings supplied the three positions. Counts describe this same sample. They do not establish transfer to new drawings or performers. A crossing test at selected frames cannot establish clearances between poses, physical fit, an adjustment mechanism or loaded movement.

## Reproduce

[Aggregate results](../project/nine-three-settings.json) | [Public tests](../scripts/test_nine_three_settings.py)

The tests use synthetic data and public records. Regeneration needs the private survey, motion inputs, [baseline batches](nine-holdout-joint.md) and [storage masks](nine-holdout-complete.md). Use fresh cache and output paths. Keep the batches private. Omit `--generate` to recheck existing batches.

```powershell
python -B -m unittest scripts.test_nine_three_settings
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_three_settings --folder tmp/holdout-joint656 --ten tmp/trim-holdout649 --paired tmp/holdout-complete655/paired.json --cache tmp/settings674-repeat --generate --output tmp/settings674-repeat.json
```
