# What changed with 25 kg of gear?

**Removing 5 kg from the simulation reduced peak line torque by about 0.75 Nm per side.** At 120 kg the peak fell from 22.05 to 21.30 Nm. With either weight distribution the demand still exceeded 20 Nm for at least 89% of the line travel during take-up. That makes the cheaper drive examples an unresolved comparison. The simulation still uses the original virtual drives.

[Interactive comparison](http://127.0.0.1:8765/#budget) | [Recorded results](../project/light-gear.json) | [Catalogue estimates](geared-screen.md) | [Original four-contact climb](wide-contact.md)

## What the 24 new runs show

Both 60 and 120 kg models completed the half-metre target and one-second hold on all straight and sideways runs. The new contact solutions kept all four points loaded. The smallest point reaction was 10.19 N. Final rises ranged from 492.8 to 493.1 mm at 60 kg and 497.1 to 497.2 mm at 120 kg. The comparison starts with supported models, two attached lines and no ground force.

| Simulated wearer | Carried gear | Lower gear share in kg | Highest line torque | Mean weighted by line travel | Travel over 20 Nm |
|---|---|---:|---:|---:|---:|
| 60 kg | 30 kg | 6.00 | 12.71 Nm | 12.22 to 12.23 Nm | 0% |
| 60 kg | 25 kg | 5.00 | 11.97 Nm | 11.47 to 11.48 Nm | 0% |
| 60 kg | 25 kg | 6.19 | 11.97 Nm | 11.47 to 11.49 Nm | 0% |
| 120 kg | 30 kg | 6.00 | 22.05 Nm | 21.18 to 21.19 Nm | 100% |
| 120 kg | 25 kg | 5.00 | 21.30 Nm | 20.43 to 20.44 Nm | 89 to 100% |
| 120 kg | 25 kg | 6.19 | 21.30 Nm | 20.43 to 20.44 Nm | 89 to 100% |

The peak is the largest value on either side across runs. The other two columns show the range across individual sides and runs. We use the [previous line calculation](geared-screen.md) at every integration step with take-up faster than 1 mm/s. For the final column, divide the distance above 20 Nm by all counted distance on that side. The 20 Nm mark comes from one approximate listing. It is neither a measured operating limit nor a full estimate of drive torque. Inertia, braking and losses are separate.

## Why test two distributions?

The first trial changes only the mass input. Keeping 20% below assigns 5 kg to the lower body and 20 kg above. The [earlier layout](light-balance.md) counted the harness and line below. With the new full rope inventory, **2.11 kg of harness plus 3.28 kg of line exceeds 5 kg by 0.39 kg** before any other lower mass.

As a sensitivity check, keep all drive items and the frame above, and count the harness and 0.8 kg roller allowance below. No physical location is implied. The line mass charged below must lie in the following intervals for the two segment totals to work. Any remaining line mass stays on the upper segment.

| Inventory example | Lower line mass allowed | Remaining mass for all gaps |
|---|---:|---:|
| Robokits | 1.72 to 2.09 kg | 0.37 kg |
| Xrobo | 1.80 to 2.09 kg | 0.29 kg |
| Robodo | 1.00 to 2.09 kg | 1.09 kg |

Allowing the frame to be split instead gives the same interval for the combined lower portions of line and frame. These bounds are simple mass balances. Unknown items consume the remaining space. No placement or adequate allowance has been established.

The second trial assigns all the harness, line and roller mass below, totaling 6.19 kg. This leaves 18.81 kg above for the drive group, frame and remaining allowance. This comparison removes the arithmetic conflict. The nearly identical peak line demand does not establish identical body motion, contact forces or fit. The model still concentrates mass into two segments and holds their radii of gyration fixed.

## Verification

- The original 12 movement traces reproduce the prior recorded line statistics. Reinstating 30 kg and the original split reproduces the input hashes. Each new case starts from a fresh settlement and contact calculation. Compared with the reference, initial pull points shifted by up to 15.9 mm and contact tips by up to 6.6 mm.
- Each distribution covers two wearer masses, three disturbance cases and two integration steps, 0.5 and 0.25 ms. All twelve time-step pairs agreed on the outcome. The largest rise difference was under 0.011 mm and the largest peak tension difference under 0.25 N.
- All eight 120 kg sideways runs exceeded the previous 0.003 N m s regression check when reconstructing vertical angular momentum from frames recorded every 20 ms. The maximum error was 0.00329 N m s. This separate diagnostic is sensitive to the recording interval. On common endpoints, taking every other frame increased the maximum to 0.02974 N m s. Simpson integration of the recorded frames also increased it. The original errors remain in the results.
- To separate recording error from a dynamics error, we reran those eight turns. Every replay reproduced the original frame and sensor hashes. Integrating the two line moments and the wall moment about the moving centre of mass at all four solver stages reduced the maximum discrepancy to less than 0.000000000001 N m s. This accounts for the mismatch in the sparse reconstruction. The full-rate line load calculation above does not use the reconstruction.

These are unoccupied virtual comparisons only. None of these runs tested the compact motor listings, the complete cost, a physical harness, a 25 kg return trip, landing or recovery.

The [speed and torque comparison](drive-window.md) checks simultaneous mechanical power and whether one reduction could cover the recorded take-up. It also measures reverse line work during the ascent.

## Reproduce

Start from the [earlier runs](wide-contact.md#reproduce) and use fresh output paths. The regression tests use only public files.

```sh
python -B -m scripts.light_gear_cases --original tmp/roll-cases-299 --folder tmp/check-light-gear
python -B -m scripts.allocated_cases --original tmp/roll-cases-299 --folder tmp/check-allocated
python -B -m scripts.gear_yaw --original tmp/roll-cases-299 --folder tmp/check-yaw
python -B -m scripts.light_gear --folder tmp/check-light-gear --previous tmp/check-wide --allocated tmp/check-allocated --yaw tmp/check-yaw --output tmp/check-light-gear.json
python -B -m unittest scripts.test_light_gear scripts.test_geared_screen desk.test_server
```
