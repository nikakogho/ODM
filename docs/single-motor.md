# Would one motor save enough to matter?

**Keep two motors in the baseline simulation.** One equivalent motor completed all 12 short virtual climbs, but used about 24% more battery energy at 60 kg and 44% more at 120 kg. The work delivered to the two mechanical paths changed by less than 0.01 J. Most of the extra energy went into winding heat.

Both motors are already included in the [past purchase](../project/budget.json). Leaving one unused saves no new cash. Even crediting half the [2.8 kg motor allowance](traction-ledger.md) in isolation would remove just 1.4 kg before counting any new parts. The [earlier mass comparison](system-screen.md) with a different harness, full rope, frame and rollers starts at 31.93 kg. Neither a lighter assembly nor a lower price has been demonstrated. The [matched inventory comparison](basket-limits.md) checks how far changing those component pairs could get us. Leave actual spending unchanged.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/single-motor.json) | [Equal travel](equal-motion.md) | [Price examples](drive-prices.md)

## Same motion, different energy bill

The unoccupied model starts supported, rises half a metre and holds for a second. Both cases constrain the two sides to travel together. The assumed gear stays at 30 kg. Each row uses the finer time step of 0.25 ms. The two-motor columns add both motors.

| Wearer model | Disturbance | Battery J, two | Battery J, one | Winding heat J, two | Winding heat J, one |
|---|---|---:|---:|---:|---:|
| 60 kg | None | 1,058 | 1,311 | 388 | 725 |
| 60 kg | Sideways | 1,064 | 1,320 | 393 | 733 |
| 120 kg | None | 2,014 | 2,891 | 990 | 1,908 |
| 120 kg | Sideways | 2,015 | 2,891 | 990 | 1,909 |

The opposite turn gives the same rounded results. Repeating all six cases at 0.5 ms changed the energy penalty by less than 0.01 percentage point. The underlying battery draw includes controller and battery losses. Winding heat is part of it.

## What did one channel have to supply?

The old currents add to peaks of about 30 and 47 A during sideways motion. In the new runs the controller compensates for only one motor's drag. At 60 and 120 kg respectively the new peaks were 28.4 and 45.2 A. The largest one-second root mean square currents were 26.2 and 43.5 A. Over each entire run they were 20.6 and 34.7 A. The higher demand lasts beyond a single short spike. The modeled current limit never clipped the command. During brief reversals the motor absorbed mechanical work, but power still flowed out of the battery.

Winding loss in this model scales with current squared. Sharing the effort between two motors lowers total winding heat enough to outweigh their additional drag and idle power. The [motor convention audit](r07-motor-convention-audit.md) explains why the equivalent resistance here (0.14856 ohm) cannot be swapped with a published phase value. These 10.7 to 11.7 second runs establish neither continuous capability nor real temperatures or battery life.

## How the comparison was checked

- Represent one electrical channel with two identical half-current branches. Halve current limits, no-load current, idle power and thermal capacities. Double winding and thermal resistances. Each half sees the same voltage drop. Summed winding loss is the full current squared times the original resistance.
- Retain both mechanical inertias, both braking paths, both loads and the ideal coupling. Check the summed mechanical equation at each step, including changes in direction. The per-side limiter remains in the model. Separately check combined effective torque against the original 6.5 Nm threshold. It never exceeded 3.15 Nm, so no delay interval accumulated.
- Reconstruct current lag and limits, motor work, bus power and both temperatures from the original single-channel parameters. The first attempt required exact starting temperature equality and stopped immediately. The inherited states differ by about 0.000000000005 K. The rerun records the largest difference and fails above 0.000000001 K.
- Retain the earlier completion and numerical checks. No descent, interruption, new hardware layout, wearer fit, actual equipment weight or suitability for human use follows from this comparison.

## Reproduce

Use the [previous trace prerequisites](equal-motion.md#reproduce) and fresh output paths. The regression tests use the public summaries.

```sh
python -B -m scripts.single_motor_cases --original tmp/roll-cases-299 --folder tmp/check-single
python -B -m scripts.single_motor --folder tmp/check-single --previous tmp/check-equal --output tmp/check-single.json
python -B -m unittest scripts.test_single_motor scripts.test_equal_motion desk.test_server
```
