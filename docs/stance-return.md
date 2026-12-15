# Back on the floor with too much weight still on the lines

**All six adjusted simulations finished. The 120 kg case still fell short.** Each line started at 40 N and finished near 159 N. The feet regained only 83% of their original support. Every run still pressed against the wall at the end, unlike at the start.

[Compare returns on the dashboard](http://127.0.0.1:8765/#overview) · [Eight replays](../project/stance-return.json) · [Original failures](floor-return.md)

## What changed in the last two seconds

The motors ran continuously through standing, the half-metre rise, a pause, descent and touchdown. All runs matched the original ascent at 481 saved points and reproduced the earlier return through 22 seconds at 0.1 s intervals. The initial touchdown time and 50 ms floor impulse matched as well.

- **Original.** Reversing the request lost tension before the final pause in every case.
- **Adjusted.** At 22 s use one perfect observation of line length and tension. Infer span from the model's two elastic elements at rest. Estimate the length for 40 N if that span stays fixed. Only the final one-second ramp changes its endpoint. Hold that request for another second. The estimate ignores damping, residual movement and changes in contact.
- **Hindsight.** At 90 kg only, use the [static equilibrium](../project/return-stance.json) at the foot position from the earlier interrupted run. This gets information unavailable from one observation.

| Method | Wearer | Per line during final second | Largest floor force difference from start |
| --- | ---: | ---: | ---: |
| Adjusted | 60 kg | 41.87–41.94 N | 3.87 N |
| Adjusted | 90 kg | 42.54–42.66 N | 5.31 N |
| Adjusted | 120 kg | 158.48–158.67 N | 234.96 N |
| Hindsight | 90 kg | 40.00–40.11 N | 0.28 N |

The table uses all 4,001 points at 0.25 ms. All four comparisons also finished at 0.50 ms, with the 120 kg discrepancy reaching 235.15 N. At 120 kg the model briefly lost contact for about 56 ms after the initial touchdown window, before the correction. At 22 s the feet carried only about 4 N. That reading precedes almost the entire transfer of weight. The feet stayed loaded after 22 s. Final wall force was about 77–117 N across the adjusted cases, compared with zero initially.

Peak body energy discrepancy stayed below 0.003 J and drive discrepancy below 0.00000001 J. Both lines act symmetrically with a separate assumed tension source. This is one body shape with 30 kg of assumed equipment, ideal measurements, active motors and a rigid floor. Neither numerical agreement nor a complete trace validates physical fit, impact forces or human use.

## What if the 120 kg model knows where the feet finish?

**The feet can recover almost all their initial load in the simulation.** The [two hindsight runs](../project/heavy-return.json) kept the original motion through 22 s and changed only the last requested length. The static reference at the previously observed foot position was about 0.2665 mm longer than the single-reading estimate. Per-line tension returned to 40 N by 24 s on both grids. During the full final second, the largest floor load discrepancy fell from about 235 N to 1.30 N at 0.50 ms and 0.26 N at 0.25 ms.

This isolates the choice of endpoint in this one case. The prior observation supplied information the single-reading method lacked. The earlier loss of contact still occurred. The body still pressed on the wall with about 117 N at the end. Nothing here establishes a repeatable return to the original posture. The [separate interruption comparison](limited-stop.md) has no floor and cannot answer the landing question.

## Does a low-cost example cover this climb?

**None of the three priced examples has evidence for the full range.** The [earlier demand study](geared-screen.md) used a different motion. We checked the common ascent here, including the actual speed of line travel. On each of the two time grids there were 303 saved samples per wearer after the initial transfer with take-up above 1 mm/s. Each sample represents one instant, 25 ms apart. The largest corresponding output speed was below 37 rpm.

| Wearer | Torque from the line per side in those samples |
| --- | ---: |
| 60 kg | 12.17–12.24 Nm |
| 90 kg | 16.62–16.72 Nm |
| 120 kg | 21.07–21.20 Nm |

As before, use the line tension less the assumed 40 N tail tension, times the model's 0.03 m radius. These are simulated loads at the output, excluding drive losses and inertia. At 120 kg every counted sample exceeds both stated ratings in the [archived listings](../project/geared-inputs.json), 15 and approximately 20 Nm. The third figure has no clear rating category. Ratings at 120 rpm cannot establish low-speed performance, duration or braking. This is a gap in the evidence. It does not prove the motors would fail. No catalogue drive replaced the simulated drive.

The [50 m inventory](line-inventory.md) already counts 25.45 and 25.53 kg for the two examples with a stated rating. They leave 4.55 and 4.47 kg within the simulated 30 kg. The listed purchases would add $1,133.65 and $1,132.38 respectively, bringing the partial project cost to $1,549.94 and $1,548.67 including the $416.29 already spent. That leaves about $450 against the historical $2,000 comparison. Neither amount includes all power, control, protection, site or review costs. Mass includes placeholders for power and electronics. Neither weight nor price is complete.

**Decision.** Pause refinement of this idealised landing. The [robot joint comparison](joint-cost.md) checks published drive and power data against this motion, weight and cost. If the available evidence falls short, identify which constraint forces a redesign before extending the motion study to more body shapes and disturbances. Keep startup from slack and interrupted returns open.

## Reproduce

Use the [same dependencies](posture-path.md) and a fresh path. Tests check the tracked report against its inputs and recalculate the torque ranges from the two ascent reports.

```sh
python -B -m scripts.stance_return --output tmp/check-stance-return.json
python -B -m scripts.heavy_return --output tmp/check-heavy.json
python -B -m unittest scripts.test_stance_return scripts.test_floor_return scripts.test_line_inventory scripts.test_geared_screen
```
