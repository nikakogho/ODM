# Can the wall explain the chest conflicts? (#564)

**Three nearby hand conflicts survive the wall check on the short drawing.** In clip 01_02 the left hand overlaps the chest box at frames 972, 973 and 974, counted from zero. The entire drawn body stays behind the simulated wall at both endpoint masses for every sampled state and throughout the free-phase range defined below. The smallest conservative wall gap across those three frames in that range is 2.28 mm, rounded down. Keep these conflicts in the design review. The wall alone cannot rule them out.

The five original short and tall conflicts from [#561](nine-hand-review.md) all cross the standing wall and the full free-phase range. Testing only those central frames would have missed the surviving neighbours. The two middle conflicts have no corresponding motion record and remain open. The free turns and the climb use independent clocks. No evidence here establishes that anyone made these reaches while climbing.

## What survives

Counts include only frames with an overlap on a part identified at the original hit. In the 25-frame window around short pose 27, frame 984 is the centre. Both mesh resolutions and both integration steps agree.

| Short drawing, pose 27 | Entire body behind wall | Some body past wall | Unresolved |
| --- | ---: | ---: | ---: |
| Original standing joint, either mass | 12 | 13 | 0 |
| Free-phase range, 60 kg | 8 | 13 | 4 |
| Free-phase range, 120 kg | 3 | 14 | 8 |

For short poses 18 and 36, all 19 and 16 overlapping neighbours including the centre respectively extend through the wall across the free-phase range. The same holds for all 15 and 23 overlapping frames at tall poses 18 and 27. An unresolved frame stays in the record.

## Scope of the bounds

Each row below counts the original 51 poses. Triples give the numbers behind the wall, past the wall and unresolved. Free means no floor support in the motion model. Each drawing is independently placed at every candidate joint position using its original torso and limb pose. Rotation about the joint is lower pitch minus flat pitch, following [the standing overlay](nine-space-audit.md). No second torso rotation is added.

| Drawing and wearer | Free samples per step size | Standing | Free samples | Continuous free-phase parameter range |
| --- | ---: | --- | --- | --- |
| Short 60 kg | 528 | 24 / 27 / 0 | 24 / 27 / 0 | 24 / 27 / 0 |
| Short 120 kg | 544 | 24 / 27 / 0 | 24 / 27 / 0 | 24 / 27 / 0 |
| Tall 60 kg | 529 | 11 / 40 / 0 | 7 / 41 / 3 | 7 / 40 / 4 |
| Tall 120 kg | 452 | 11 / 40 / 0 | 7 / 40 / 4 | 6 / 39 / 6 |

The [report](../project/nine-wall-range.json) matches each of the eight archived [#545](nine-profile-link.md) runs by hash. The 0.25 and 0.5 ms grids each retain 481 ascent readings at 25 ms intervals through 12 s. Complete runs also retain 120 return readings at 100 ms intervals. Both tall 120 kg runs have observations to 22 s and rejected final equilibria. They lack a retained return trace with all required fields, so only ascent is compared. All-mode results include the floor-supported samples. With zero wall pressure there is no finite upper distance bound from pressure alone. This prevents a universal rejection across all modes.

## How the bounds were calculated

The saved rotation is lower minus upper pitch. At each sample, centre rise minus sole gap gives the change in centre height above the lowest sole edge. The weighted segment centres give the centre vector from the joint. Subtract each sole vector and solve its vertical projection for lower pitch. Keep both angular roots for both edges wherever the predicted lowest edge agrees with the saved height.

For each root, let L and H be ordered projected tip depths from the joint, W total wall force and k the stiffness of one row. The [wall model](../scripts/contact_rows.py) includes nonnegative closing damping, so the sum of compressions cannot exceed W/k in the unsaturated replay. Joint distance D is at least max(H - W/k, (L + H - W/k)/2). Positive pressure requires D below H. Both rows carrying pressure requires D below L, which the free-phase weak-row check supports. Retain every feasible branch and bound the maximum projected body vertex depth on each.

The continuous calculation covers every combination of pitch and distance between the free samples' outer limits. It uses 65 uniformly spaced angles and widens each extremum by half the spacing times the largest joint-to-vertex radius. This bounds angular interpolation of the rigid mesh. It does not bound time between recorded states, hand motion between camera frames, or equipment deformation. The numerical classification tolerance is 0.00001 mm. These are drawing comparisons only. Loaded fit and physical suitability remain unknown.

Run `python -B -m scripts.nine_wall_range --output tmp/wall-check.json` with the verified local pose inputs and original motion archives. Run `python -B -m unittest scripts.test_nine_wall_range` for the offline checks.
