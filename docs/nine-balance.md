# Can the wearer balance with all nine boxes behind the torso?

**Neither rear layout balanced at the point where the feet stopped carrying weight.** The centred control balanced in all nine comparisons. The same 30 kg of equipment with 19.30 kg in the rear boxes missed equilibrium in all 18 layout cases. Keep Flat and Stack as comparisons. Next, test whether distributing the same equipment around the wearer can recover balance.

[Dashboard](http://127.0.0.1:8765/#overview) · [All cases and residuals](../project/nine-balance.json) · [Recorded clearance](nine-regression.md) · [Mass split](layout-split.md)

## How far off were the two layouts?

The table shows how far the combined centre of the nine boxes sat behind the rearmost balanced position found at the same height in the sampled model. Each cell spans the short, middle and tall drawings. The comparison keeps the other 3.69 kg above the waist centred.

| Wearer | Flat | Stack |
| --- | ---: | ---: |
| 60 kg | 161.0–165.8 mm | 186.5–191.7 mm |
| 90 kg | 149.6–154.7 mm | 174.6–180.4 mm |
| 120 kg | 137.9–142.4 mm | 162.8–167.8 mm |

The boxes’ mass centre lies 187–192 mm behind the torso origin in Flat and 208–213 mm behind it in Stack. Across the nine cases the rearmost balanced centres we found lay only 21–53 mm behind the origin in Flat and 16–50 mm in Stack. These are mathematical comparisons. Some of those positions would put the boxes inside the virtual body. Undoing the [10 mm change](nine-shift.md) alone cannot close the gap.

## Which assumptions matter?

- **Contact.** We used the [static unloading model](posture-path.md) at full vertical line support. The feet still touch the floor with zero reaction. The baseline requires each wall row to carry at least 10% of the total wall force. We also extended the comparison until one row first unloaded at either end of the interval. The net pitch moment remained negative at every sample.
- **Mass without positions.** We kept 7.01 kg below the waist and 22.99 kg above it. Of the latter, the 3.69 kg outside the boxes includes the 2.65934 kg frame estimate and a 1.03066 kg allowance. We also moved that combined point mass 155 or 160 mm forward and backward, matching the magnitude of the selected plane for each shape. Even in the forward case with the relaxed wall criterion, the closest sampled moment missed zero by 34.5 N·m. These are sensitivity cases, with no packaging claim.
- **Conflicting weights.** This uses the catalogue mass example. The [seller estimate](layout-split.md) reaches 31.86 kg before the harness, so it cannot represent the same 30 kg trial. No hardware was selected.
- **Coordinates.** The [standing adjustment](nine-boxes.md) is fixed per shape. The drawing spine origin maps to the simulation joint, as in the [joint-aligned frame replay](frame-fit.md). The upper-local coordinates use height and signed forward depth, converted from millimetres to metres. The lower registration applies to the feet. The earlier hip-midpoint convention would change that alignment. The side-view model omits lateral offsets of 3.4 mm in Flat and 1.3 mm in Stack. It does not assess roll.

## Checks and limits

The [driver](../scripts/nine_balance.py) reproduced all nine centred summaries and saved samples using 201 load fractions each. It then checked 402 lower-body angles per case in the interval around flat feet that meets the 10% criterion, and 802 through first wall-row unloading. We retained the original floor, contact locations, stiffness, upper joint law and support directions. The new cases use the positions of all nine boxes rather than assigning that equipment to the original upper centre.

For a fixed lower angle the wall loads in this model are independent of upper pitch. With the upper segment vertical and centred, the negative of the remaining moment gives the required upper spring torque. Dividing by stiffness gives the relative angle. Solving the upper gravity moment at that angle gives the required box depth. We discarded inverse estimates outside the model’s joint interval, affecting 31 or 32 samples per 120 kg case. We kept all direct evaluations of the actual box positions. The largest admissible rear offset in each sampled interval occurred at the same end. We checked those 18 limiting states with the independent constrained-body equations, with residual accelerations below 0.000001 in m/s² and rad/s².

The results describe a sampled static transition with fixed wall geometry. They do not rule out other contact geometries, different mass distributions or motion away from the floor. The earlier clearance replay still omits frame volume and connections. These unoccupied calculations cannot establish physical fit or safety.

## Reproduce

Use the [static replay environment](posture-path.md) with Python, NumPy, SciPy and Node. Choose a fresh output path.

```sh
python -B -m scripts.nine_balance --output tmp/nine-balance-check.json
python -B -m unittest scripts.test_nine_balance
```
