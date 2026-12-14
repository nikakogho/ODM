# What changes when the thigh bands sit lower?

**Keep the original drawing as the reference.** Lowering the bands by half their height cleared 567 harness issues and added eight across 8,606 drawings. It also left a larger gap around the model's tapering thighs and made the largest hip panel distortions worse. The next comparison should keep the gap constant.

On the [dashboard](http://127.0.0.1:8765/#overview), open **Compare designs** and choose **Pelvis** or **Thigh bands**. Then try **Â¼ band lower** and **Â½ band lower** below the result. Both clear these two examples. The figures under the buttons count the recorded poses for the selected build.

## What moved

The [original comparison](leg-conflicts.md) identified the pelvis and the opposite band as frequent sources of crossings. This experiment changes only the simulated harness. Both bands and the lower ends of their hip panels move together along their respective thigh axes. Each alternative has a new standing reference for each build. The band shape and size stay fixed. The body, upper harness and equipment motion remain the same.

The model's thighs narrow towards the knees. At the band's centre plane, the front and side gaps grew by **11.1â€“17.0%** for the quarter shift and **23.1â€“35.7%** for the half shift across the 13 builds. These are differences between drawn surfaces. The model has no physical contact, tightening or load response.

## What changed in motion

Each column uses the same 13 synthetic builds and 662 [sampled poses](rig-replay.md) from two clips of one performer. Counts describe drawings. The rows can overlap.

| Drawings flagged | Original | Â¼ lower | Â½ lower |
| --- | ---: | ---: | ---: |
| Thigh band crosses pelvis | 312 | 11 | 1 |
| Bands cross each other | 298 | 34 | 4 |
| Hip panel crosses body | 41 | 44 | 50 |
| Any harness issue | 1,389 | 864 | 830 |
| Previously flagged, now clear | â€” | 528 | 567 |
| Previously clear, now flagged | â€” | 3 | 8 |
| Fixed equipment overlaps body or harness | 0 | 0 | 0 |

The half shift produced nine new hip panel crossings. One of those drawings already had a harness issue. Keeping only the net totals would hide the eight newly flagged drawings. Both clips improved in aggregate. For the lower 5% by mass example, the original 78 flags became 79 with the quarter shift. The half shift cleared one and added one.

Standing flags fell from four to two to zero across the 13 examples. For the 16 typical poses, both shifts cleared the same five cases and left 13 of 208 drawings flagged. Neither small comparison exposed the new issues seen in recorded motion.

## What crossed the hip panels?

All nine new hip panel crossings occurred in the arms-low group. Seven involved the left hand, one the left thumb and one the right thumb. All three cases introduced at the quarter shift were also present at the half shift. With the original forearm directions, the same surfaces crossed at 28, 56 and 84 samples per body ring.

Using the [wrist midpoint](hand-replay.md) removed all nine new hip crossings at all three resolutions. The right-thumb drawing still had another harness issue. This recheck only covers the nine selected drawings. It cannot tell us how many new issues a full replay with the wrist midpoint would introduce.

## Hip panel shape

For each drawing we took the largest percentage increase and decrease in edge length across the two hip panels, relative to that version's standing drawing. These are geometric changes. The model has no fabric properties.

| Edge change | Original | Â¼ lower | Â½ lower |
| --- | ---: | ---: | ---: |
| Median increase | 11.77% | 11.40% | 11.11% |
| 95th percentile increase | 19.15% | 20.22% | 21.78% |
| Maximum increase | 31.59% | 35.69% | 40.05% |
| Maximum decrease | 21.73% | 26.01% | 29.25% |

## Reproduction and limits

Run `python -B -m scripts.leg_drop` with the [motion dependencies](rig-replay.md) and `node --test scripts/test_leg_drop.js` for offline checks. The [runner](../scripts/leg_drop.py) checks previous [harness counts](rig-bands.md) and the original pelvis count. The [worker](../scripts/leg_drop.js) uses closer shoulders, the original arms, unchanged waist, default thigh shape, 28 samples per ring and the fixed-size [Turn only](fixed-motion.md) equipment comparison. The [export](../project/leg-drop.json) contains counts, edge summaries and checks of new hip crossings.

This is a virtual comparison of independent poses. It cannot show whether the bands stay in place, support a person, or fit the 60â€“120 kg range. The [120 kg balance simulation](carried-peak.md) still fails its separate disturbance check.
