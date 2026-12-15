# Where does the 30 kg sit?

**The earlier split is possible on paper with the lighter 12N catalogue mass. It leaves 1.42 kg unassigned after one full-body harness.** Counting all that remainder below the waist changes which edge of the foot touches in one near-unloaded case. With simulated friction, that difference appears very late, when the floor carries only 1.47 N. Treat it as a reason to check motion before choosing a layout.

[Change the brake comparison](http://127.0.0.1:8765/#budget) · [Calculation and 36 trials](../project/layout-split.json) · [Script](../scripts/layout_split.py)

## Rebuild the two segments

The [earlier motion runs](lower-ascent.md) put 55% of wearer mass below the joint, then added 7.01 kg of equipment below and 22.99 kg above. The [nine preparations](../project/lower-hold.json) confirm that allocation. The [return simulation](../scripts/continuous_climb.py) loads the same [configuration](../scripts/lower_hold.py). Individual parts have no positions in this model. Counting mass on a segment cannot establish fit or where the load actually transfers.

- Below, 50 m of line weighs 4.10 kg and the roller allowance is 0.80 kg. The old 2.11 kg harness completed the 7.01 kg. One [TECHNIC M/L](technic-budget.md) instead gives 6.625 kg below and leaves 0.385 kg. No size is assigned to a person. The custom harness weight is unknown.
- Above, the [retained estimates](harness-room.md) count 2.84 kg drives, 2.50 kg power, 2.00 kg electronics, 2.65934 kg frame and 4.96 kg limiters. The rollers have already been removed from the frame and roller total. Adding the catalogue 7.00 kg pair gives 21.95934 kg above, leaving 1.03066 kg.

| Mass source | Before custom harness, overall room | With one 1.725 kg reference, overall room | Above waist if harness counted below |
| --- | ---: | ---: | ---: |
| 12N catalogue | 3.141 kg | 1.416 kg | 1.031 kg |
| 12N [shipping only](nine-weights.md), archived | −1.859 kg | −3.584 kg | −3.969 kg |
| Basic catalogue | 0.741 kg | −0.984 kg | −1.369 kg |
| Compact catalogue | −1.259 kg | −2.984 kg | −3.369 kg |

Negative means over the assumed allocation. The [listed battery](joint-cost.md) weighs **over** 3 lb. Its mass has no documented upper bound here. Replacing 2.5 kg by that lower limit could save **less than 1.140 kg**. The earlier 1.179 kg difference also counted 40 g less for the drives. Even with both changes, Basic would exceed the original upper allocation by more than 0.190 kg. With the reference harness it would leave less than 0.195 kg overall, possibly a deficit. Neither the [conflicting prices and weights](brake-options.md) nor the mass of missing equipment are resolved.

## What changes when weight moves?

We kept 30 kg total to isolate allocation. The catalogue 12N case has 3.14066 kg for the reference harness and everything else unassigned. Counting all of that above or all below gives the two extremes. They are sensitivity cases. The middle rows count the reference harness entirely below and assign the remaining mass differently.

| Gear below | Gear above | Assumption | Final upper angle, short drawing, 120 kg | Weaker wall row at full line support |
| ---: | ---: | --- | ---: | ---: |
| 4.900 kg | 25.100 kg | Harness and remainder above | 14.35° | 45.25% |
| 6.625 kg | 23.375 kg | Only remainder above | 13.28° | 41.26% |
| 7.010 kg | 22.990 kg | Earlier motion split | 13.06° | 40.44% |
| 8.041 kg | 21.959 kg | Harness and remainder below | 12.50° | 38.36% |

The [static balance comparison](posture-path.md) covered three drawings at each of 60, 90 and 120 kg, four allocations and 201 load shares, plus a 99.9% sample. All nine original summaries and saved samples reproduced. The script checked 224 selected states against the separate body and contact equations, including the friction repeat. The weakest final row carried 23.13% of wall load across the 36 cases.

At 99.9% line support without friction, only the short drawing at 120 kg changed edge relative to the earlier split. We repeated that pair with the [existing slip model](slip-path.md) at an assumed coefficient of 0.30. Both 1,000 and 2,000 increments gave the same rounded results at these points.

| Floor force left | 7.010 kg below | 8.041 kg below |
| ---: | --- | --- |
| 7.35 N | Front | Front |
| 2.94 N | Front | Flat |
| 1.47 N | Front | Rear |

In the last row the lower angle relative to flat changes from +0.0450° to −0.0048°. Net model foot displacement changes from 10.25 to 11.24 mm over the transfer. This small difference cannot establish a preferred distribution, a loss of balance or the behaviour in motion.

The [moving comparison](split-motion.md) reproduced the earlier start and repeated this pair with individually calculated adjustments. Both kept the front edge loaded last. The custom design, installed mass, adjustment across users and stopping behaviour remain open. Virtual work only.

## Reproduce

Use the simulation environment and a fresh output path.

```sh
python -B -m scripts.layout_split --output tmp/check-layout-split.json
python -B -m unittest scripts.test_layout_split
```
