# How much of the line weight changes position?

**The 32 m model has about 2.13–2.21 kg in storage.** Assigning only that mass to the [15 previously tested centres](nine-lower-match.md) shifts the lower segment's centre by 7.15–22.04 mm. Each placement also changes pitch inertia. None inherits the [earlier return result](nine-range-motion.md). All 15 already have pose conflicts.

[Six records and 90 comparisons](../project/nine-lower-shift.json) | [Calculation](../scripts/nine_lower_shift.py) | [Independent checks](../scripts/test_nine_lower_shift.py)

## Stored and deployed mass

Both time steps use the same tall drawing and 120 kg wearer. At each recorded length, the two sides deploy twice the per-side length. We multiply by the model's 0.082 kg/m and assign the rest of that inventory to storage. The two masses vary in opposite directions. Their sum, the moving mass and the lower segment mass stay fixed within each comparison.

| Inventory | Interval covered | Deployed kg | Stored kg | Stored kg at 22 s | Ideal stored L |
| --- | --- | ---: | ---: | ---: | ---: |
| 10 m | 0–24 s | 0.4125–0.4954 | 0.3246–0.4075 | 0.3255 | 0.376–0.472 |
| 32 m | 0–24 s | 0.4125–0.4954 | 2.1286–2.2115 | 2.1295 | 2.467–2.563 |
| 50 m | 0–12 s only | 0.4125–0.4954 | 3.6046–3.6875 | 3.6055 | 4.177–4.274 |

The [10 m](nine-stock-motion.md) and [32 m](nine-range-motion.md) records include solver-tick extrema. The [50 m comparison](nine-inventory-runs.md) uses bounds from the ascent and a separate observation at 22 seconds. Both original jobs stopped then. The missing return interval remains unknown. Values are rounded across both steps.

The tall 50 m ascent includes a sampled ideal reserve of 4.274 L. That already exceeds the original 4.239 L nominal boxes based on the short drawing. Their centres remain useful for comparing moments. Treat the volumes as illustrative only. The [ideal cylinder](nine-volume.md) ignores empty space and packaging.

## What changes if only the stored mass moves?

We hold the deployed fraction at the original mass point and the stored fraction at each fixed centre in turn. This deliberately leaves the weight of the active line on the wearer. The model does not resolve its actual spatial distribution, suspended weight, transfer between segments or motion inside the storage space.

| Inventory | Lower centre shift, mm | Whole centre shift, mm | Vertical moment change, kg·m | Forward moment change, kg·m | Added pitch inertia, kg·m² |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 m | 1.12–4.16 | 0.56–2.07 | 0.041–0.286 | −0.090 to +0.123 | 0.019–0.216 |
| 32 m | 7.15–22.04 | 3.60–11.09 | 0.270–1.551 | −0.490 to +0.665 | 0.120–1.143 |
| 50 m, ascent | 11.87–36.03 | 6.03–18.31 | 0.456–2.587 | −0.818 to +1.109 | 0.199–1.869 |

These are changes at the same instantaneous body pose. The table uses point masses in the vertical and fore-aft plane. For the 32 m case, the original pitch inertia is 6.494 kg·m². Even the side pair, whose upright depth barely changes, adds 0.174–0.181 kg·m² because of the height difference.

## When can a motion result transfer?

Let `P` be the earlier line mass point before frame redistribution, `B` the archived lower centre after frame redistribution and `C` the new storage centre. We use metres relative to the same joint, vertical first and forward second. Stored mass is `m`, lower mass is `M` and displacement is `D = C − P`.

- The change in first moment is `m D`. The lower centre moves by `m D / M`. The whole centre uses the total moving mass as denominator.
- The change in pitch inertia around the new lower centre is `m (|C − B|² − |P − B|²) − m² |D|² / M`. We check both endpoints and any interior maximum of this quadratic. Contents centred in a box can add up to another `m (halfHeight² + halfDepth²)` from their spread. The maximum such extra bound among the 32 m comparisons is 0.068 kg·m², rounded upward.
- At the flat angle, the signed gravity moment change about the joint is `9.80665 m D_forward` in N·m, positive toward the wall. Its magnitude at any pitch is bounded by `9.80665 m |D|`. The 32 m bound is 16.22 N·m rounded upward. No change in wall force can be inferred from that bound.

Matching the old mass centre preserves the first moment at every pitch if the contents follow the same segment. The centred spread still matters for inertia. A purely lateral split at the same height and depth preserves the point contribution to pitch inertia, while sideways balance and other inertia axes remain open. A new placement needs its own mass and inertia comparison before a loaded replay. No new motion was simulated here.

Run `python -B -m scripts.nine_lower_shift --output tmp/lower-shift-repeat.json` with a fresh path, then `python -B -m unittest scripts.test_nine_lower_shift`.
