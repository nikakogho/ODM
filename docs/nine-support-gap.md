# Which arm conflicts did the newer checks cover?

**Neither newer check tests arms against the supports.** The [99 of 128 result](nine-holdout-joint.md) still describes storage, equipment and harness geometry, and standing balance. The [12 static holds](nine-flex-hold.md) still describe equilibrium. Neither establishes usable reach.

## Two shared frames

We matched the [earlier arm tests](nine-radii.md) to the 58 recorded frames in the survey schedule by clip and zero-based frame index. The other two poses are synthetic. We kept the primary waist reconstruction, excluded wall crossings and counted a span conflict under either endpoint convention. The [source clock](../scripts/nine_grip_cases.py) repeats frames across models and hand assumptions.

| Clip 01_04 frame | Earlier drawing and wearer | Hand reconstruction | Nearest distance to span centreline at quarter support | Still blocked with [both hands held fixed](nine-both.md) at full support |
| --- | --- | --- | ---: | --- |
| 444 | Tall 60 kg | Right, wrist midpoint and turn | 6.58 mm | Yes |
| 3708 | Short 60 kg | Left, wrist midpoint | 2.84 mm | Yes |
| 3708 | Short 90 kg | Left, wrist midpoint | 9.72 mm | No |

The comparison radius was 10 mm. Of the [20 persistent lower-span conflicts](nine-levels.md) across five stances, only **one of 14 distinct frames** appears in the new schedule, frame 444. All 20 were tall 60 or 90 kg cases. The hold uses short 60 and tall 120 kg. Only the short 60 kg example above shares both a scheduled frame and a hold model label. No recorded arm pose was applied in that hold.

## Why the counts stay separate

- The [earlier replay](../scripts/nine_levels.js) moves arm meshes with the upper torso and checks fixed and wall-projected frame ends, lines and wall. It assumes 30 kg of gear. The [hand target variant](../scripts/nine_both.js) preserves hand positions in world coordinates as the torso moves.
- The [survey worker](../scripts/nine_turn_pair_cases.py) and [holdout extension](../scripts/nine_holdout_joint.js) use a mannequin drawing and nine equipment boxes at a per-drawing depth. Their crossing checks omit the spans, lines and wall. A matching clock does not reproduce the previous stance, hand reconstruction or body dimensions.
- The [hold solver](../scripts/nine_flex_hold.py) uses attachment-centred coordinates, four tip reactions and two line forces. Its upper arm vector runs from the body joint to the upper mass centre. It represents no limb. The 28.16 kg hold uses the original storage shape.

The 78 original survey passes are a subset of the 99 trimmed passes. Adding the **same** arm-clearance filter to both sets could leave 0–78 original passes and 0–99 trimmed passes. The improvement could fall to zero or remain as high as 21. This ordering holds only for a shared filter. If the two layouts change posture differently, recompute both. Old frame counts cannot be subtracted from survey drawing counts.

**Smallest next check.** Motion and Fit can replay frame 3708 on the short 60 kg model. First recover the old midpoint-hand result under both endpoint conventions. Register the [rigid segments](../scripts/nine_frame_store.py) to the lower body and hand to the upper body at the archived hold. Check the tip coordinates before testing the arm against the fixed span, line and wall. Stop if registration fails. Preserve frame 444 as a separate tall 60 kg control. This would test the coordinate transfer only.

[Computed intersection](../project/nine-support-gap.json) · [Calculation](../scripts/nine_support_gap.py) · [Tests](../scripts/test_nine_support_gap.py)

Run `python -B -m unittest scripts.test_nine_support_gap` to reproduce the comparison from the public reports.
