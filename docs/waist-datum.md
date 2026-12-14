# Where does the belt sit?

**Keep the shared joint for replaying the virtual climb. Neither position establishes physical fit.** Moving the body up or down cannot make the old harness model agree with the 13 current drawings. Stop trying to size the harness from those old dimensions. Keep the lower position as a check on how much the choice matters.

[Compare both positions](http://127.0.0.1:8765/#overview) | [Saved measurements](../project/waist-datum.json) | [Body crossings](guided-fit.md)

## A belt match can hide a shoulder mismatch

The [original two segments](../simulation/scenarios/stage_08a_multibody_3d.json) and [harness frames](../simulation/scenarios/stage_09a_harness_geometry_3d.json) used provisional dimensions. In neutral local axes, we multiplied each normalized node by the frame half dimensions, added its frame origin and expressed the result relative to the joint. The four waist nodes agree with each other, as do the four chest nodes and two shoulder nodes.

The [current drawings](../desk/rig-model.js) use the [profile heights](rig-profiles.md) relative to a waist landmark. The [measurement definitions](../work/fit-forms-v1/protocol.json) subtract waist height at the navel from chest and shoulder heights. No field locates the simulated joint. We compared the centres of the standing bands and the arm pivots to the similarly named old nodes. These are possible correspondences, each with a different modelling purpose.

| Height in mm, positive upwards | Old model from joint | Drawing from waist pivot | Shift needed to match |
|---|---:|---:|---:|
| Belt centre | -104 | -29 to -24 | Down 75 to 80 |
| Chest | 402 | 186 to 256 | Up 146 to 216 |
| Shoulder | 658 | 348 to 421 | Up 238 to 310 |

For the middle shape, lining up the belt requires moving the drawing down 77 mm. Its shoulders would then sit 356 mm below the old nodes. Even the best compromise leaves a 178 mm discrepancy. Across all shapes the smallest possible worst discrepancy is 157 to 195 mm. For each drawing it equals half the difference between the largest and smallest signed shifts. This measures disagreement between models, not a sizing allowance for a person.

The strongest reason to retain the earlier view is that the [old low pull points](../simulation/scenarios/e02_supported_reference.json) average 105.46 mm below the joint in lower segment coordinates, very close in height to the old belt. In the reference drawing axes the vertical difference is 105.76 mm. That position locates the drawing pivot, with the drawn belt another 24 to 29 mm below it. These values refer to the original points, before the pull points were raised.

## What changes in motion?

For each of the 6,676 saved frames we expressed the earlier pivot in the upper segment axes, relative to the common joint. We asked how far that point moved from its initial coordinates there. A point fixed to both segments would have zero drift. The shared pivot has zero drift by construction.

| Wearer mass | Straight | With either sideways turn |
|---|---:|---:|
| 60 kg | 0.14 mm | 1.83 mm |
| 120 kg | 0.62 mm | 4.49 mm |

These are peak differences, rounded to the same values at both integration steps. They are small compared with the initial 106 mm difference between the two drawings. They describe the consistency of two rigid segments and say nothing about actual strap movement. The lower view still gives [six arm crossings at 120 kg with elbows high](guided-fit.md). In the shared view the smallest gap across all four postures is only 5.3 mm to a line of zero thickness.

## Decision

Use the shared rotation centre for the motion illustration and keep both views available. New physical fit claims would need corresponding torso, belt and shoulder positions under the same conditions. Another arbitrary height sweep cannot supply them. The next simulation question is whether the virtual system can return from the supported hold without resetting the load, line or body states. The current result covers only ascent and hold. No physical equipment selection or human use follows from this comparison.

## Reproduce

The offline test recomputes the neutral heights from the public scenarios and meshes. To repeat the motion check use the [same archives as the guided replay](guided-fit.md#reproduce) and a fresh output path. The replay verifies the inputs, states and samples against their recorded hashes.

```sh
python -B -m unittest scripts.test_waist_datum scripts.test_guided_fit
python -B -m scripts.waist_datum --original tmp/roll-cases-299 --folder tmp/check-wide --output tmp/check-waist-datum.json
```
