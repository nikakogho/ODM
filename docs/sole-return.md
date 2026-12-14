# Where would the feet meet the floor?

**The simulated return ended in the air.** With the waist at the virtual joint, every standing drawing cleared the original ground by at least 64.8 mm over the whole [30 kg return trip](return-trip.md). The dashboard lets you compare a different question. If the floor were level with the standing soles at the start, would the feet cross it on the way down?

| Wearer | First crossing on return | Lowest standing soles | Time of low point | End of hold | Lowest with left step held |
|---|---|---|---|---|---|
| 60 kg | 17.98 to 18.00 s | -14.0 mm | 18.82 s | -3.0 mm | +11.9 mm |
| 120 kg | 17.32 to 17.34 s | -7.1 mm | 18.04 s | -6.7 mm | +18.7 mm |

The table uses the middle drawing, the finer simulation step and a hypothetical floor through its starting standing soles. Positive means clear. Both simulation steps and all 13 drawings give the same crossing intervals with standing legs. The held step clears that level in all 13. No floor force acted in the simulation. A negative distance identifies where the recorded motion would conflict with a floor. We cannot infer a landing, impact load or how the legs would move.

## Why the choice of floor matters

- **Original ground.** At the shared joint the starting soles sit 79 to 265 mm above ground at 60 kg and 107 to 292 mm at 120 kg. Body dimensions vary separately from wearer mass. Each drawing follows the same recorded motion at a given mass and time step.
- **Earlier waist alignment.** Moving the drawing down to the old waist pull points changes which feet reach the original ground. Only the tallest drawing crosses on return. At 60 kg it already starts 26.9 mm below ground. At 120 kg it starts about 0.95 mm above. This is a conflict between the [two ways of aligning the drawing](guided-fit.md) and the ground reference.
- **Starting soles.** For each drawing, alignment and run, subtract the initial height of its lowest standing foot. This removes the initial gap. Both alignments give the same standing return brackets. The centre of mass also crosses its starting level in those intervals, but that agreement depends on the leg positions.

We then kept the joint alignment and the standing floor fixed and tried the leg positions from [16 representative poses](rig-poses.md) during descent. Each pose was held still relative to the lower segment. The foot axes stay fixed in the drawing. At 60 kg, 53 of 208 combinations crossed the floor. At 120 kg, 13 of 208 did. Counts agree at both steps. One crossing is only about 0.07 mm deep. These poses come from a single performer and the counts describe this set only. The altered leg directions do not change the simulated mass distribution.

## What was checked

The [analysis](../scripts/sole_return.py) matches hashes for the archived inputs, sensor records and full body frames. It reconstructs the lower segment transform and checks both pull points before projecting [both foot meshes](../scripts/sole_mesh.js). A triangle's lowest point along the ground normal is at a vertex. For the standing drawing, doubling the number of points per ring from 32 to 64 changed the sampled minimum by less than 0.000001 mm in these straight runs.

The [results](../project/sole-return.json) cover 4,126 saved times in four runs. Simulation steps are 0.5 and 0.25 ms. Body samples are up to 20 ms apart. The largest difference between steps in the minimum clearance for the held poses was under 0.028 mm. We do not interpolate between samples. The field `firstBelowS` includes tiny drift before ascent of less than 0.0000031 mm. Use `crossS` for the first positive to nonpositive return bracket and `groundCrossS` for the original ground.

Next, compare two hypothetical floor stiffnesses against the existing unoccupied return. The [earlier ground option](../simulation/src/odm_sim/integration_i2_supported_transition_3d.py) allocates force from a requested acceleration. A new comparison needs to check foot clearance first, apply only upward contact forces, and account for their work. The held step gives a case where the solver should leave the motion unchanged.

## Reproduce

Use the original quiet archive and the fresh return folder from [the return instructions](return-trip.md). The tests use tracked files only.

```sh
python -B -m scripts.sole_return --original tmp/roll-cases-299 --folder tmp/check-return --output tmp/check-sole.json
node scripts/test_sole_mesh.js
python -B -m unittest scripts.test_sole_return desk.test_server
```
