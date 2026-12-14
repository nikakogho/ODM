# The model stopped tipping but still struggled to settle

**Four of sixteen disturbed climbs passed.** All four used the 120 kg wearer and a shared command to two separate drives. The 60 kg model reached the target but kept twisting during the hold. [Longer observations](twist-response.md) showed the lighter model reached a full second of steady hold after about 27.5 seconds. The original runs still missed their 14 second deadline.

[Dashboard curves](http://127.0.0.1:8765/#overview) | [Simulation results](../project/high-response.json) | [Earlier 10 cm comparison](raised-response.md) | [Startup](high-start.md)

## What changed

We kept the original half-metre climb, fixed wall setup, two drives, pulse and hypothetical 40 kg gear distribution. We changed the points where the two lines pull, using the [45 cm starting geometry](end-routes.md). The two candidate support paths end at the same points. The dynamics cannot tell them apart and omit the mass and flex of those supports.

| Wearer | Commands | Peak tilt in disturbed runs | Passed | Outcome |
|---|---|---:|---:|---|
| 60 kg | Separate | 0.0475 rad | 0 / 4 | Still moving sideways at the target |
| 120 kg | Separate | 0.0536 rad | 0 / 4 | Still moving sideways at the target |
| 60 kg | Shared | 0.0378 rad | 0 / 4 | Still twisting during the hold |
| 120 kg | Shared | 0.0467 rad | 4 / 4 | Finished at 10.57 s |

All eight straight controls passed. All sixteen disturbed runs stayed below 0.054 rad, about 3.1 degrees. The earlier 10 cm geometry hit the 0.2 rad model limit in all sixteen. Avoiding that fault alone did not complete the mission. Twelve runs reached the time limit. Both integration steps agreed on outcomes and all numerical checks passed. The largest difference in tilt at paired controller readings was under 0.000020 rad.

## Where the motion persists

- With separate commands, the model needed 0.75 continuous seconds at the target with speed at most 0.015 m/s and other conditions met. The sideways component alone exceeded that limit often enough that the longest possible uninterrupted interval was at most 0.74 s at 60 kg and 0.60 s at 120 kg.
- With shared commands, both wearer models entered the hold. At 60 kg the twist rate about the vertical axis reached about 0.050 rad/s in the final second. The limit on total angular speed for either segment is 0.030 rad/s for one continuous second. The longest interval without an observed twist violation was at most 0.56 s. The last reading alone was below the limit.
- At 120 kg with shared commands, the final second stayed below the speed and rotation limits in the recorded samples and the solver confirmed completion. A shared request still requires two driven axes in this comparison. There is no demonstrated saving in mass or cost.

The [solver](../simulation/src/odm_sim/stage12a2_owned_kernel.py) checks the conditions every 5 ms. To identify a reason for failure, we used individual observed violations from the 20 ms recordings. The upper bound is the longest gap between violations, counting up to one extra frame at phase entry and one extra control period at the end. Missing violations can shorten that interval. Repeated terminal samples with identical motion are counted once.

## Scope and checks

Each group includes both signs of the one-second disturbance starting at 1.5 s and both 0.5 and 0.25 ms integration steps. We checked the settled starts, all 76 pre-disturbance frames against matched quiet controls, the pulse integral, command histories, numerical limits and terminal checks. The dashboard plots the positive direction at the finer step. The separate angular momentum diagnostic uses [corrected line ends](endpoint-review.md). Its largest discrepancy from integrating recorded line moments after release was under 0.027 N·m·s. We used the simulator's motion and completion records for the decision.

The comparison covers only two wearer masses, one virtual load distribution and one pulse profile. It gives no physical clearance, safe use or full-range assurance. The two support drawings still come within a centimetre of an arm.

## Reproduction

Use the local inputs for the [original roll study](roll-response.md) and a fresh output folder. The full comparison runs 24 unoccupied simulations. The summary tests use the committed files.

```sh
python -B -m scripts.high_cases --original tmp/roll-cases-299 --folder tmp/check-high
python -B -m scripts.high_response --folder tmp/check-high --output tmp/check-high.json
python -B -m unittest scripts.test_high_response
```
