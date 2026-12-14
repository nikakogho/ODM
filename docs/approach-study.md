# Does a slower virtual climb fix the height error?

**At 60 kg the steady climb's peak fell by 13.47 mm, enough to clear the existing height check.** At 120 kg it fell by 9.97 mm. The model aimed for 500 mm and allowed a peak of 575 mm. We changed just the requested cruise speed by 10%, kept the same limits and simulated both endpoints again.

[Compare the curves](http://127.0.0.1:8765/#carried) | [Steady runs](../project/approach-study.json) | [Disturbed runs](../project/approach-disturbance.json) | [Original failure](traction-motion.md)

## Where the extra rise appeared

At the first recorded settling sample the original 60 kg model was **1.17 mm lower** than the 120 kg model. It was still moving upward slightly faster and continued upward for about 0.28 seconds longer. Its additional rise was 89.76 mm compared with 68.96 mm. This is where the lighter model developed the higher peak.

The table uses 0.25 ms integrations with samples every 20 ms. Settling starts here at the first sample with that label. The sampled times locate the change to within the recording interval. Peak heights are the solver maxima.

| Wearer | Request | Settling sample | Height then | Upward speed then | Sampled peak time | Peak height | Final height |
|---|---|---:|---:|---:|---:|---:|---:|
| 60 kg | Original | 5.66 s | 490.42 mm | 134.59 mm/s | 7.00 s | 580.18 mm | 493.43 mm |
| 60 kg | Slower | 5.94 s | 491.40 mm | 123.35 mm/s | 7.16 s | 566.71 mm | 494.45 mm |
| 120 kg | Original | 5.48 s | 491.59 mm | 130.68 mm/s | 6.54 s | 560.55 mm | 497.01 mm |
| 120 kg | Slower | 5.76 s | 490.73 mm | 121.72 mm/s | 6.74 s | 550.58 mm | 497.63 mm |

At 60 kg the slower case reached the settling sample 0.28 seconds later but finished only 0.035 seconds later. The speed request affects the entire ascent, including the state at which settling begins. This comparison establishes that the overshoot responds to the changed request. It cannot isolate entry velocity as the only cause.

## What we tested

Both cases assume 40 kg of equipment carried with the simulated wearer, 16 kg assigned to the lower segment and 24 kg to the upper. The lower segment also contains 55% of the person's mass. The [inventory study](traction-support.md) has yet to show how real parts would fit that allocation. We changed no hardware, physical settings or purchase plans.

The [steady comparison](../scripts/approach_study.py) uses the same [motion model](../simulation/src/odm_sim/stage12a2_owned_kernel.py) with one scenario field changed in memory. The requested cruise speed was 0.150 or 0.135 m/s. The recorded command reached the intended value in every steady run. The body input hash excludes that runtime override, so the result stores the request and the sampled command separately.

The original runs exactly reproduced the earlier input, initial state, setting, frames, trajectories, motion checks and contact shares. Each slower run matched its control's body inputs and initial state. The older archive used a different load, which explains the separate false `matched_start` flag.

## Did the result hold under disturbance?

**All 12 slower runs passed the motion, contact and numerical checks.** This count covers two wearer masses, three conditions and two time steps. The [disturbance test](../scripts/approach_disturbance.py) applied the previous forward and reverse pitch disturbances and matched each to its slower steady control through the first 76 frames. It kept the same 14 second time limit.

| Wearer | Largest peak at either step | Lowest contact share | Latest finish |
|---|---:|---:|---:|
| 60 kg | 566.75 mm | 16.76% | 11.320 s |
| 120 kg | 550.61 mm | 19.25% | 10.575 s |

The original four controls and 12 slower integrations ran at 0.5 and 0.25 ms. Every pair agreed on the outcome. The largest differences in final rise and peak line tension were under 0.012 mm and 0.038 N. The [previous phase label difference](traction-motion.md) at 1.10 seconds persists. The second label difference at 5.66 seconds appears only in the original 60 kg controls here.

**Next decision.** Keep this single virtual change fixed and compare intermediate wearer masses at 10 kg intervals under both disturbance directions and steady conditions. Check for failures between the endpoints before carrying the change into the next full-body study. The test does not establish continuous coverage, a physical fit, a safe speed or a complete low-cost system.

## Reproduce

Use fresh paths for both results and checkpoints. The second comparison needs the first checkpoint and verifies the published steady report before integrating. The [offline tests](../scripts/test_approach_study.py) use only the published results and existing source files.

```sh
python -B -m scripts.approach_study --output tmp/steady.json --checkpoint tmp/steady-check.json
python -B -m scripts.approach_disturbance --quiet tmp/steady-check.json --output tmp/disturbed.json --checkpoint tmp/disturbed-check.json
python -B -m unittest scripts.test_approach_study
```
