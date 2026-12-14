# Less gear reduced late twisting but increased peak tilt

**Taking 10 kg out of the model changed none of the pass or fail results.** After a sideways disturbance, the 60 kg model still missed the 14 second deadline. The 120 kg model still completed the climb and hold. All straight controls passed. Pause further weight trials and use the recorded motion to investigate the turn.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/light-pulse-response.json) | [40 kg comparison](high-response.md) | [Mass accounting](system-screen.md)

## What changed?

We kept the same two virtual drives and shared command, the same local force points on the lower body and the same upper allocation of 24 kg. We cut the lower allowance from 16 to 6 kg as in the [earlier static comparison](light-balance.md). No actual part was removed. The 30 kg case is optimistic. One [partial estimate](system-screen.md) for separate drives, harness, 40 m of rope, frame and rollers is already 31.93 to 32.27 kg.

| Wearer | Assumed gear | Straight finish | Disturbed outcome | Peak disturbed tilt |
|---|---|---|---|---|
| 60 kg | 40 kg | 11.315 s | Hold incomplete at 14 s | 0.03775 rad |
| 60 kg | 30 kg | 11.530 s | Hold incomplete at 14 s | 0.04255 rad |
| 120 kg | 40 kg | 10.570 to 10.575 s | Finished at 10.570 s | 0.04666 rad |
| 120 kg | 30 kg | 10.655 s | Finished at 10.630 s | 0.05028 rad |

The disturbance was a one-second turning moment from 1.5 to 2.5 seconds, scaled to wearer mass. We compared both directions at 0.5 and 0.25 ms integration steps. The two steps agreed on all outcomes. In the twelve new runs the largest paired difference in tilt at matching controller times was below 0.000016 rad. The largest difference in line tension at matching integration times was under 0.79 N. All runs stayed below the model's 0.2 rad tilt limit.

## Why did the lighter wearer still miss?

At 60 kg, full braking first appeared in the saved frames 0.32 seconds later with less gear. We compared equal periods from that observation. Each entry is the maximum absolute angular velocity about the vertical axis of either body segment in 50 successive samples at 20 ms intervals.

| Assumed gear | First full brake | First second | Seconds 1 to 2 | Seconds 2 to 3 |
|---|---|---|---|---|
| 40 kg | 10.30 s | 0.0541 rad/s | 0.0519 rad/s | 0.0498 rad/s |
| 30 kg | 10.62 s | 0.0443 rad/s | 0.0429 rad/s | 0.0396 rad/s |

The 30 kg case had smaller peaks throughout those three windows. The final second before the deadline also showed about 21% less peak twist. Total angular speed still had to remain at or below 0.030 rad/s for one continuous second, alongside the other conditions. Observed vertical rotation alone limited the longest possible clear interval to 0.72 s with 30 kg and 0.56 s with 40 kg. These are upper bounds from [sampled violations](high-response.md). The simulation checked every 5 ms. The [later finish at 27.525 seconds](twist-response.md) applies only to the 40 kg case.

## What this leaves open

We verified that only the two equipment fields changed in the configuration for each wearer. The solver recalculated inertia, equilibrium and contact positions. The world positions of the pull points changed by 32.34 mm at 60 kg and 18.58 mm at 120 kg. The local contact tips shifted by up to 3.45 mm. Both contacts started loaded. This comparison bundles those effects with the change in mass. The model omits the actual bulk, inertia and flex of the [two proposed support paths](end-routes.md). No single layout has established motion, full-body clearance and a complete budget together.

Before changing the controller or support geometry, compare the vertical angular momentum with the integrated line moments. Check whether the remaining moment can be accounted for by the wall model. An unexplained difference cannot identify a cause. This remains an unoccupied virtual study.

[The follow-up](wide-contact.md) compared the recorded turning moments and tested four wall contacts with the same assumed gear.

## Reproduce

Use the [original quiet archive and 40 kg runs](high-response.md) and fresh output paths. The report checks the start, unchanged configuration fields, 76 matching frames before the pulse, delivered moment, command history, numerical checks and outcome for each case. Tests use committed data only.

```sh
python -B -m scripts.light_pulse_cases --original tmp/roll-cases-299 --folder tmp/check-light
python -B -m scripts.light_pulse_response --folder tmp/check-light --previous tmp/check-high --output tmp/check-light.json
python -B -m unittest scripts.test_light_pulse_response
```
