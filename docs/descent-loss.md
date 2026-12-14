# Interruption on the way down

**With an immediate response in the model, the drop was about 4.5 cm at 60 kg and 7.8 cm at 120 kg.** Both virtual bodies were still above their original supported height when the simulation ended. The model kept all four wall points loaded. An actual blackout, a landing and recovery remain untested.

[Compare the two trips](http://127.0.0.1:8765/#overview) | [Saved observations](../project/descent-loss.json) | [Uninterrupted return](return-trip.md)

## What happened

The two masses refer to the wearer. Both simulations carry a separate 30 kg allowance. Each follows the half-metre climb, hold and straight descent until the fastest downward motion in the uninterrupted comparison. The 0.25 ms integration step gives these results.

| Wearer | Time of interruption | Height above start | Maximum drop | Time to lowest point | Lowest height above start |
|---|---:|---:|---:|---:|---:|
| 60 kg | 15.680 s | 24.1 cm | 4.52 cm | 0.284 s | 19.6 cm |
| 120 kg | 14.735 s | 24.6 cm | 7.84 cm | 0.435 s | 16.7 cm |

The dashed line in the interrupted view shows the uninterrupted motion. The green line ends three seconds after the interruption. The model does not attempt to finish the return. The height is that of the simulated centre of mass relative to its original position. The drawing does not establish how far a foot or the frame would be from a floor.

## What the simulation assumes

The [existing kernel](../simulation/src/odm_sim/stage12a2_owned_kernel.py) detects the injected event immediately, requests zero current from both drives and follows a preset virtual braking curve. Its electrical model continues running. The case cannot represent every way a supply might fail. All lines start attached, the wall is available throughout, and ground reaction is disabled. The earlier 60 kg [line tension discrepancy](return-trip.md) remains open.

We compared the hash of every recorded frame before the event with its matching uninterrupted run, including body, cable and energy states. We also matched height and speed at the actual interruption, checked the command history and measured the maximum drop at every integration step. The [contact checks](../scripts/contact_assisted_screen.py) retain the original 150 mm comparison limit. This is a simulation criterion only.

A terminal label alone can reflect a single observation. We also checked the last full second of the three-second window. The brake fraction stayed at full application, speed stayed at or below 0.015 m/s and both segment angular speeds stayed at or below 0.030 rad/s. No longer hold was simulated.

## Where the calculation failed

| Wearer | Integration step | Energy mismatch | Peak tension | Outcome |
|---|---:|---:|---:|---|
| 60 kg | 0.5 ms | 0.01081 J | 583.24 N | Within limits |
| 60 kg | 0.25 ms | 0.00532 J | 582.54 N | Within limits |
| 120 kg | 0.5 ms | 0.03512 J | 1040.87 N | Failed energy check |
| 120 kg | 0.25 ms | 0.01732 J | 1038.96 N | Within limits |
| 120 kg | 0.125 ms | 0.00860 J | 1038.04 N | Within limits |

The original 120 kg pair failed. The coarser run exceeded the 0.02 J energy mismatch limit 0.1385 s after interruption, before reaching its lowest point. The mismatch measures disagreement in work calculated on the body and drive sides. The failed trace remains available for diagnosis. Both runs in a pair must meet the numerical checks, agree on the outcome, and differ by at most 2 mm on final height and 2 N on peak tension.

After the coarse failure, a single additional 0.125 ms comparison at 120 kg kept the same interruption time and used its own uninterrupted control. The two finer runs agreed within 0.063 mm on maximum drop, 0.057 mm on final height and 0.92 N on peak tension. Keep this narrower result alongside the failed original comparison. Neither establishes physical stopping performance.

The [matched energy windows](return-energy.md) give brake work and battery use over the same three seconds in each trip. The electronics remained powered.

## Reproduce

Use the quiet archive from the [roll runs](roll-response.md) and fresh paths. The offline tests use the saved public summaries.

```sh
python -B -m scripts.descent_loss_cases --original tmp/roll-cases-299 --folder tmp/check-loss
python -B -m scripts.descent_refine --original tmp/roll-cases-299 --folder tmp/check-refinement
python -B -m scripts.descent_loss --folder tmp/check-loss --refinement tmp/check-refinement --output tmp/check-loss.json
python -B -m unittest scripts.test_descent_loss scripts.test_return_trip
```
