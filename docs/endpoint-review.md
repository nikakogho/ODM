# What changed when we corrected the line ends?

**The clearance decision held up. One explanation of the tipping motion changed.** The simulated forces acted 10 cm from the fixture centres shown in earlier drawings. Correcting that difference explains nearly all the gap between the calculated turning effect and the recorded change in angular momentum. The tilt faults remain.

[Corrected paths](../project/endpoint-clearance.json) | [Corrected forces and travel](../project/endpoint-effects.json) | [Startup diagnosis](rear-start.md) | [New support comparison](bent-support.md)

## Where do the arms cross?

We kept the drawn waist, outer points, raised points, body poses and shoulders fixed. We changed only the far end of each free line, transforming the displacement into each pose. The old comparison reproduced exactly. The wall masks stayed identical. A scene is a body drawing and recorded frame. A crossing in any of the three shoulder models flags the scene.

Across five paths, there were **zero added and zero removed flagged scenes** at either mass, both for the complete path and for the free line alone. Individual shoulder predictions can differ. On the rear belt route with no pull point setback, the free line had no observed crossings. At 60 kg, 6,411 of the 10,740 flagged scenes involved only the first support segment. The remaining 4,329 involved the second. At 120 kg the split was 6,650 and 4,526. Both segments need attention.

This check covers the matched [waist replay](waist-route.md). It does not revise every earlier marker or shoulder study. The earlier drawings of those alternatives remain historical.

## What went wrong in the force calculation?

We checked that the same two corrected endpoints reproduce the starting wall loads of seven earlier straight reference cases to within 0.001 N. We then reconstructed directions for the archived tensions, leaving body states, measured travel, controllers and fault times untouched.

In all 16 raised disturbance runs we compared the change in the two body segments' angular momentum with the integral of the two line moments about their combined centre of mass, along the disturbance axis. From release to the last saved pre-fault sample, the maximum absolute discrepancy across all times and runs fell from **0.15815 to 0.00202 N·m·s**. The remaining difference is unresolved. We used a trapezoidal integral at 20 ms intervals.

For the four raised 60 kg runs with separate drive commands, the estimated total line impulse over that interval changed sign. It went from about −0.026 to +0.030 N·m·s. A positive sign means acting in the direction of the disturbance. The lines briefly opposed rotation, but the combined angular momentum never reversed. In the finer positive 60 kg shared run the lines opposed the turn in 46 of 133 samples, previously reported as 51.

Holding the original poses and tensions frozen, the same 100 mm rise still reversed the moment in all 560 sampled frames. That comparison preserves the drawn offsets. It no longer assumes the raised points lie exactly on the simulated line at startup. The [actual moving simulation](raised-response.md) still failed all 16 disturbances.

## Which simplifications still fail?

| Measure | Earlier | Corrected |
|---|---:|---:|
| Equal movement, median peak error per side | 43.1 mm | 42.5 mm |
| Fitted ratio and offset per window, median peak error per side | 22.3 mm | 23.2 mm |
| One force at its best point, equal tensions, median peak missing moment per kN | 18.4 N·m | 18.7 N·m |
| Largest moment missed by equalizing tensions during a sideways disturbance | 30.41 N·m | 30.40 N·m |

The first three comparisons use the same 16 overlapping turn windows from one climber, applied to the older 90 kg starting geometry. They are geometric comparisons. The last uses recorded forces before a fault in the 40 kg virtual equipment study. Keep two force points and independent travel in the simulator. The motor count remains open.

## Reproduction

Use the recorded movement dependencies and local case archives described in the original studies. From the project root run the following commands with the pose study dependencies available.

```
python -B -m scripts.endpoint_clearance --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/new-endpoint-clearance.json
python -B -m scripts.endpoint_effects --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --pulse tmp/pulse-cases-302 --common tmp/common-cases-301 --output tmp/new-endpoint-effects.json
python -B -m unittest scripts.test_endpoint_review
```

The second command checks the committed clearance report. Both outputs are summaries. No raw movement files or local histories are included.
