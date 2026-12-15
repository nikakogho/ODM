# Does any tested lower storage volume match the motion model?

**No.** The motion comparison assigns the line mass to a point about 294 mm below the model hinge. Even the lowest surface of any tested pelvis-fixed storage volume is more than 45 mm above it. Each of the 15 distinct controls also overlaps another part in at least 22 of 51 poses on each drawing. Keep the motion result separate from the storage drawings.

[Saved offsets](../project/nine-lower-match.json) | [Calculation](../scripts/nine_lower_match.py) | [Checks](../scripts/test_nine_lower_match.py) | [Mass comparison](nine-stock-moments.md)

## Why the vertical offset matters

The [line comparison](../scripts/nine_stock_moments.py) subtracts 3.28 kg at the lower centre before adding the frame. We recovered this same lever from the change in lower first moments in all ten recorded body comparisons. In the upright drawing, the point is 293.964 mm below and 18.261 mm behind the hinge across the three wearer masses to the precision shown. This is a mass-accounting assumption. It does not locate actual stored line.

The original side pair comes close in depth, within 1.28–5.23 mm. Its midpoint is 306–309 mm too high. This explains why an [unloaded fore-aft check](nine-reserve-moment.md) could change very little despite a large mismatch in where the mass moves when the body tilts.

The closest nominal centre on each drawing belongs to the wide front control at pelvis height. Offsets are from the model's line centre to that control's centre. The last column compares the lowest surface across **all** tested volumes to the same line centre.

| Drawing | Above | Forward | Centre distance | Minimum vertical gap |
| --- | ---: | ---: | ---: | ---: |
| Short | 154.8 mm | 211.1 mm | 261.8 mm | 73.8 mm |
| Middle | 140.1 mm | 212.2 mm | 254.3 mm | 59.1 mm |
| Tall | 126.6 mm | 217.8 mm | 252.0 mm | 45.7 mm |

## Scope of the exclusion

We combined the [five original placements](nine-place.md), [eight additional pelvis-fixed height cases](nine-elevation.md) and [two larger front shapes](nine-follow.md). The first 13 use 4.2386 L and the other two use 15 L. As in the [frame comparison](nine-frame-store.md), standing coordinates are relative to the drawing's spine origin. We negated the [centre-to-joint vector](../project/posture-path.json) and rotated it through the flat angle. The 60, 90 and 120 kg references share the same pose counts on each drawing.

Even an uneven distribution confined to one or more of these volumes cannot put its centre below their lowest surface. This excludes reproducing the model's line centre with **all** its mass confined to these controls and all other components held fixed. It leaves other regions, smaller or differently shaped volumes, mass outside those volumes and the behaviour of deployed line unresolved. Torso-following controls move in a different frame.

The next comparison should pair a volume that clears the pose screen with its own centre and inertia assumptions before using any motion result. No new motion was simulated.

Run `python -B -m scripts.nine_lower_match --output tmp/lower-match-repeat.json` with Node available and a fresh output path. Check with `python -B -m unittest scripts.test_nine_lower_match`.
