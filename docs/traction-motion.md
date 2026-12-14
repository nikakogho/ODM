# Can a lighter virtual climb keep both contacts loaded?

**Both contacts stayed loaded, but every 60 kg climb rose too high.** The 120 kg cases passed the model's motion checks. Each endpoint has six conditions with 40 kg of virtual gear. The minimum contact share was 12.72% after rounding at the finer time step, above the 10% threshold.

The simulated target was a 50 cm rise. The [existing check](../scripts/contact_assisted_screen.py) limits the highest point to 57.5 cm and requires the final height to be within 1 cm of the target. The 60 kg cases settled near 49.34 cm, so checking only the final height would miss the failure. The [12 fine-step replays](../project/traction-peak.json) reproduced the original trajectories and recovered the peak heights.

| Wearer | Peak rise across six conditions | Time of highest recorded sample | Outcome |
|---|---:|---:|---|
| 60 kg | 580.16 to 580.19 mm | 7.00 s | 5.16 to 5.19 mm above the limit |
| 120 kg | 560.53 to 560.57 mm | 6.54 s | At least 14.43 mm below the limit |

The six peak heights at 60 kg span less than 0.03 mm. Neither changing direction nor moving 4 kg between the model segments fixed the excess rise. The next check is to compare the last part of the two simulated climbs and identify when the difference develops, keeping the same target and height limit.

[Interactive comparison](http://127.0.0.1:8765/#carried) | [Saved trials](../project/traction-motion.json) | [What the parts could weigh](traction-support.md) | [Older simulations](carried-reverse.md)

## How to read the numbers

The model has two contacts against a wall. The table shows the smallest fraction of their combined force carried by either contact at any solver evaluation. A value of 50% means equal sharing. The [existing comparison](../work/contact-rows-v1/protocol.json) requires at least 10% throughout. This is a simulation criterion. The contacts do not represent measured human feet or pressures.

| Wearer | Equipment on lower segment | Steady | Forward | Reverse |
|---|---:|---:|---:|---:|
| 60 kg | 40% | 35.23% | 37.54% | 16.76% |
| 60 kg | 50% | 31.84% | 33.34% | 12.72% |
| 120 kg | 40% | 46.00% | 19.38% | 23.36% |
| 120 kg | 50% | 42.36% | 25.80% | 18.84% |

Values use the finer 0.25 ms step. Separate equipment from wearer mass throughout. At 40% the equipment contributes 16 kg below and 24 kg above. At 50% it contributes 20 kg each. The person contributes 55% of their mass to the lower segment in every run.

The difference from the [62.143 kg study](carried-reverse.md) depends on the wearer. With 40% of the gear assigned lower, the 120 kg forward minimum increased from 0.40% to 19.38%. At 60 kg the reverse minimum fell from 26.57% to 16.76%. Different totals also produce different equilibrium settings, so this comparison cannot isolate the effect of reducing equipment mass on an unchanged rig.

## What the model leaves out

The [inventory audit](traction-support.md) found just 0.54 to 0.74 kg left on the upper segment at the 40% split in the lighter comparison, before assigning the interface parts. Assigning the old pair of disconnects there would put it over by more than 7 kg. The 50% split already conflicts with the earlier upper limiter allowance. Both equipment groups stay on the wearer in the model.

These are hypothetical loads at the body segment centres with inherited radii of gyration. Moving actual hardware away from the centres would change balance and inertia. The [older volume tests](weight-study.md) demonstrated that problem for a different inventory. Neither study verifies a wearable layout, an adjustable fit or a cost. We sampled only the endpoints of the 60 to 120 kg goal.

## Verification

The [runner](../scripts/traction_motion.py) reuses the existing unoccupied climb and contact equations. It changes the equipment total and distribution and prepares a fresh equilibrium for each combination. It keeps the settings fixed through each climb. The forward and reverse cases apply equal and opposite pitch moments to the lower segment. Magnitude scales with wearer mass, using the previous virtual offset of 25 mm and a one-second ramp starting at 1.5 seconds.

All 24 integrations completed and passed numerical checks. The 0.5 and 0.25 ms results agreed on the motion and contact decisions for all 12 conditions. Maximum differences were under 0.012 mm in final rise, 0.039 N in peak tension and 0.003 percentage points in minimum contact share. Within each matched set, the initial state and first 76 frames agreed before the disturbance. All 24 rows have `matched_control` true for the new quiet controls. They have `matched_start` false against the older, heavier reference because the equipment mass and distribution changed.

The frame and sensor phase labels disagree at 1.10 seconds in every case and at 5.66 seconds for 60 kg. We kept those differences. Paired state and contact load checks passed. The [height replay](../scripts/traction_peak.py) records both the solver maximum and the maximum among the sampled heights. It compares the input, setting, initial state, frames and trajectory with the original runs.

The original 16 steady and forward integrations finished but the report failed because the summary repeated a mass field. We corrected the reporting code and ran a complete 24-case comparison including reverse, the weaker direction in the [earlier 60 kg study](carried-reverse.md). The failed report contributes no rows. We left the controller, acceptance rules and solver untouched.

The [offline tests](../scripts/test_traction_motion.py) verify input hashes, mass accounting, controls and time step agreement. For a fresh integration use new paths for both files. The checkpoint keeps the raw reductions local for recovery.

```sh
python -B -m unittest scripts.test_traction_support scripts.test_traction_motion
python -B -m scripts.traction_motion --output tmp/new-motion.json --checkpoint tmp/new-motion-checkpoint.json
python -B -m scripts.traction_peak --output tmp/new-peak.json
```
