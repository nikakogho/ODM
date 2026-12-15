# Which part of the foot leaves last?

**In motion, the last support came from the front edge for both weight distributions.** The [static model](layout-split.md) had switched to the rear when more weight was counted below the waist. That switch disappeared in all four moving runs. Keep both distributions as sensitivity cases. This gives no reason to choose one for a physical rig.

[Desk comparison](http://127.0.0.1:8765/#budget) · [Recorded reactions and angles](../project/split-motion.json) · [Calculation](../scripts/split_motion.py)

## Two adjusted starts

Use the shorter foot drawing, a 120 kg virtual wearer and the same 30 kg equipment assumption. Shift 1.03066 kg from the upper to the lower segment. Keep the wearer's allocation, drawing, floor friction of 0.30 and motion controller fixed. The drawing changes only the sole geometry in this model.

We rebuilt the moving body and static balance for each distribution. The calculated starting length remained 3,211.034 mm on both sides. The calculated length at the end of the initial weight transfer changed from 3,208.361 to 3,208.396 mm. That 0.035 mm difference is part of the comparison. Each run uses its own calculated adjustment. A wearer or controller would need a way to find it.

| Gear below | Time step | Sliding starts | Last floor force | First unloaded sample | Foot gap at 3 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 7.010 kg | 0.50 ms | 1,656.5 ms | 1.046 N | 1,674.00 ms | 10.081 mm |
| 8.041 kg | 0.50 ms | 1,654.5 ms | 1.837 N | 1,674.00 ms | 10.125 mm |
| 7.010 kg | 0.25 ms | 1,656.5 ms | 0.928 N | 1,674.00 ms | 10.080 mm |
| 8.041 kg | 0.25 ms | 1,654.5 ms | 0.485 N | 1,674.25 ms | 10.125 mm |

Sliding started 2 ms earlier on both grids when the lower segment carried more. The apparent difference in lift-off was zero on one grid and one time step on the other. The last recorded force even changed order. Neither the exact instant of release nor a lower final force follows from these samples.

## Compare at the same loads

In the static comparison with friction, the heavier lower allocation moved from front to flat to rear as the floor force fell from 7.35 to 2.94 to 1.47 N. In motion, both edges carried weight initially, then only the front stayed loaded until release. The last 25 ms of contact are saved at every integration step.

On the finer grid, samples on **both sides** of all three force levels used the front edge for both allocations. Around 1.47 N the two samples measured 2.138 and 0.928 N for the original split, 1.723 and 0.485 N for the changed split. On the coarser grid the changed split skipped straight from 1.837 N to zero. We left that bracket open at the unloaded end.

## What we checked

The original split reproduced all 121 saved samples and all contact mode changes through three seconds on each [earlier ascent](continuous-climb.md). Peak mechanical energy discrepancies fell from 0.00154 to 0.00077 J and from 0.00152 to 0.00076 J as the step halved. Acceleration discrepancies stayed below 0.0000001 in the model coordinates and penetration below 0.000001 mm. The weaker wall row took at least 37% of wall force once the feet unloaded.

The two models distribute the same total mass between rigid segments. Neither locates the gear or simulates harness deformation. The result covers the first three seconds of symmetric motion only. It says nothing about the interrupted return, human use or actual fit. The saved segment angles at 25 ms intervals let us check how much this transition changes the [upper panel geometry](ascent-panels.md) compared with a lift that started already supported.

## Reproduce

Use the simulation environment and a new destination. The tests inspect the recorded data. The first command reruns the four transfers.

```sh
python -B -m scripts.split_motion --output tmp/check-split-motion.json
python -B -m unittest scripts.test_split_motion
```
