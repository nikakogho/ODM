# Can the revised pack make the same trip on the tall model?

**The tall 60 kg model completed the trip at both time steps. The tall 120 kg model stopped at 22 seconds in both runs.** All four climbed about half a metre. The heavier model had a valid foot reading, but neither of its predicted final poses kept contact with the wall.

[Starting poses](../project/nine-tall.json) | [Matched returns](../project/nine-tall-motion.json) | [Rigid frame comparison](../project/nine-tall-gap.json)

| Wearer kg | Step ms | Rise mm | Frame space mm | Time off floor after landing in ms | Lowest support in last second | First 50 ms impulse in N s | First 50 ms peak in N |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 | 0.25 | 507.59 | 25.14 | 31.75 | 99.84% | 1.673 | 625 |
| 60 | 0.50 | 507.59 | 25.14 | 31.0 | 99.84% | 1.670 | 394 |
| 120 | 0.25 | 509.13 | 16.52 | 54.25 | Stopped | Unknown | Unknown |
| 120 | 0.50 | 509.13 | 16.52 | 54.0 | Stopped | Unknown | Unknown |

The 60 kg runs lasted 24 seconds. Both lost contact twice after landing. The peak force changed with the time step, so the simulation cannot predict landing peaks reliably. The 120 kg runs also lost contact twice before the stop. Their clearance and interruption times cover only the first 22 seconds. The stopped runs did not return the complete landing trace or final hold.

## Why did the heavier case stop?

At 22 seconds the tall 120 kg model had stationary floor contact with 20.13 to 20.21 N of foot force and a single admissible pitch estimate. The solver then looked for a final resting pose at the starting line tension. It found a flat pose and one on the rear foot edge. Both predicted zero wall force. The recorded stop, "No unique final equilibrium", means **zero admissible choices** in this case.

We repeated that final calculation at the true simulated foot position. Both choices still failed. In contrast, the static reverse test had 177.75 N of wall force at the reading and predicted 3.53 N at its eventual flat endpoint. At 60 kg the moving test predicted over 18 N at the true foot position.

The moving and static 120 kg foot positions differed by only 0.545 to 0.548 mm. We sampled three intermediate positions while retaining all original conditions for accepting a target. One quarter of the way back toward the static position, the projected flat pose carried 0.45 to 0.47 N against the wall. Halfway and three quarters gave about 1.48 and 2.51 N. These are static sensitivity checks. The original stopped runs remain unchanged. The next decision is whether a separate virtual ending without wall contact is consistent with the rest of the model.

## Which parts transferred?

We kept the bottom equipment row in place relative to the tall drawing. The original pack puts the drive row below the brakes. The revised pack swaps those rows and moves both 10 mm toward the torso. We used the tall drawing's 160 mm rear plane, compared with 155 mm on the [short model](nine-row-motion.md). All cases carry another 30.51 kg on top of wearer mass.

We rebuilt the tall frame, used its own sole for the starting and moving models, and recomputed the upper centre and diagonal moments of inertia from the signed changes in box mass and position. The original placement reproduced the [earlier mass and standing comparison](../project/nine-pack.json). The static validation code uses the dense tall sole in place of the older check's fixed short sole. The motion solver receives the tall shape directly.

| Wearer | Original standing heel margin | Revised margin | Revised foot force at reverse reference |
| --- | ---: | ---: | ---: |
| 60 kg | 12.85 mm | 16.09 mm | 4.44 N |
| 120 kg | 21.13 mm | 24.82 mm | 7.38 N |

All four combinations yielded a stationary estimate when reversing from full line support to 99.5%. None did at full support. On the outward path at 99.5%, only the revised 120 kg case gave a stationary estimate. Its line length differed by 0.067 mm from the return at that same support fraction. The direction of travel matters even in these static comparisons.

We ran the revised layout with its own return reference at each weight. The controller used the earlier pitch estimate at 22 seconds. The comparison excludes the [contact-triggered slowdown](nine-contact.md), which has only been compared here on the short model. Time off the floor counts all interruptions after landing. Support is relative to the initial tensioned stance.

We checked 16 rigid frame segments against nine boxes throughout the observed relative pitch interval. The frame model reproduced ten archived static checks. Space is the lower distance bound less the 10 mm frame radius, rounded down. It excludes padding, flex and contact with the person. Matching a drawing does not verify the priced drive or establish fit on people across the weight range.

## Reproduce

Use the contact study environment and new output paths. The motion generator checks the published static report. The tests compare the published reports.

```shell
python -B -m scripts.nine_tall --output tmp/tall-static-repeat.json
python -B -m scripts.nine_tall_cases --folder tmp/tall-repeat
python -B -m scripts.nine_tall_motion --folder tmp/tall-repeat --output tmp/tall-motion-repeat.json
python -B -m scripts.nine_tall_gap --folder tmp/tall-repeat --output tmp/tall-gap-repeat.json
python -B -m unittest scripts.test_nine_tall scripts.test_nine_tall_gap
```
