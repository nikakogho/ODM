# Can the simulated feet take the weight back?

**With two readings from the same return, the feet regained nearly all their starting support at 60, 90 and 120 kg.** At 120 kg the share rose from 83% to 99.9% at the end. This comparison uses the middle drawing with 30 kg of assumed gear, an active drive and ideal observations.

[Compare returns on the dashboard](http://127.0.0.1:8765/#overview) · [Two readings](../project/second-reading.json) · [Earlier replays](../project/stance-return.json) · [Original failures](floor-return.md)

## Does the return depend on foot geometry?

At **120 kg**, a single reading left the feet carrying 91.9%, 83.1% and 72.8% of their initial support at the end on the shorter, middle and taller drawings respectively. With two readings all three ended near 99.9%. This changes the comparison most for the taller drawing. The largest error during the pause there fell from 379.0 N to 2.2 N at the finer step.

[120 kg cases](../project/shape-return.json) · [60 kg cases](../project/shape-return-light.json) · [Prepared ascents](continuous-climb.md)

The values below are the worst floor force differences from the start over the **entire final second**, in newtons. The last column gives wall force at 24 s with two readings on the finer grid.

| Wearer | Drawing | One, 0.50 ms | Two, 0.50 ms | One, 0.25 ms | Two, 0.25 ms | Final wall force |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 120 kg | Shorter | 112.48 | 1.17 | 112.31 | 1.27 | 123 N |
| 120 kg | Middle | 235.15 | 1.13 | 234.96 | 1.70 | 117 N |
| 120 kg | Taller | 379.18 | 1.41 | 378.99 | 2.16 | 110 N |
| 60 kg | Shorter | 0.62 | 0.70 | 0.62 | 0.71 | 79 N |
| 60 kg | Middle | 3.71 | 0.82 | 3.87 | 0.99 | 77 N |
| 60 kg | Taller | 8.60 | 1.07 | 9.00 | 1.49 | 76 N |

**The second reading did slightly worse on the shorter 60 kg drawing.** The difference grew by less than 0.09 N on each grid. That case already had less than 1 N of error. All other drawing and endpoint mass pairs improved. At 60 kg no case lost floor contact after the initial 50 ms window.

At 120 kg all three geometries still lost floor contact for a total of 55–57 ms after the first 50 ms of touchdown, with the largest subsequent gap below 0.009 mm. The simulated feet ended about 9–10 mm from their original horizontal position. All runs ended with wall pressure. Small gaps and individual force peaks are sensitive to contact modelling.

Each of the 16 new runs reproduced its own ascent at all 481 saved points. Each pair shared 229 recorded points up to the second reading. Both observations followed first touchdown. We reused the middle runs. Only sole geometry changes in the body model at each mass. The simulation assumes a separately prepared starting pose and length for every case, 30 kg of gear and perfect measurements. None establishes fit under load or safe operation.

**Run limits.** Running both batches together exhausted both ten-minute timers before a report was saved. The comparison still mattered because matching ascent height could conceal different landings. We ran one mass at a time and saved completed cases individually, keeping the same time limit, equations and resolution.

## One reading versus two on the middle drawing

At 22 s estimate the new target as before. At 22.8 s take another perfect reading of current line length and tension. Use the same static estimate again, even though the line is still moving. Add the difference between the two targets smoothly over the remaining 0.2 s. This leaves the original 23–24 s pause intact. Both readings come from the ongoing run. No prior landing position enters the request.

We checked all 229 recorded points through the second reading against the single-reading run for each mass and time step. At 120 kg the floor carried about 4 N at 22 s and over 1,060 N by 22.8 s, compared with 1,392 N initially. The later reading sees more of the transfer. The earlier loss of floor contact still lasts about 56 ms. At the end the body still presses against the wall. Regaining vertical support alone does not restore the starting posture.

The table compares the **largest absolute difference from starting floor force** over every step of the last second, including both endpoints. The last column gives the range of tension per line over the same period. The lines started at 40 N each.

| Wearer | Time step | One reading | Two readings | Hindsight | Two readings, per line |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 0.50 ms | 3.71 N | 0.82 N | — | 40.14–40.41 N |
| 60 kg | 0.25 ms | 3.87 N | 0.99 N | — | 40.41–40.48 N |
| 90 kg | 0.50 ms | 5.05 N | 1.16 N | 0.53 N | 40.23–40.57 N |
| 90 kg | 0.25 ms | 5.31 N | 1.44 N | 0.28 N | 40.58–40.70 N |
| 120 kg | 0.50 ms | 235.15 N | 1.13 N | 1.30 N | 39.51–40.56 N |
| 120 kg | 0.25 ms | 234.96 N | 1.70 N | 0.26 N | 40.40–40.83 N |

There was no hindsight run at 60 kg. At 120 kg the extra reading added about 0.265 mm to the request. Its final floor force was within 1.2 N of the starting value on both grids, but the worst difference over the pause increased on the finer grid. The feet had moved about 9.8 mm along the floor and the wall still carried about 117 N horizontally. The earlier gap was below 0.008 mm. The rigid contact model cannot establish whether real feet would leave the floor.

**Next comparison.** The [ascents](continuous-climb.md) exposed an early change in support at 60 kg. Test whether a single initial take-up measured from the tensioned start can replace the separate lookup for each case. Keep the same model limits and check the first pause separately from final clearance. Measurement error, fit under load and recovery remain open.

## Original single-reading comparison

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

**Earlier cost decision.** We paused work on this idealised landing to check the drive assumptions. The [robot joint comparison](joint-cost.md) checks published drive and power data against this motion, weight and cost. If the available evidence falls short, identify which constraint forces a redesign before extending the motion study to more body shapes and disturbances. Keep startup from slack and interrupted returns open.

## Reproduce

Use the [same dependencies](posture-path.md) and a fresh path. Tests check the tracked report against its inputs and recalculate the torque ranges from the two ascent reports.

```sh
python -B -m scripts.stance_return --output tmp/check-stance-return.json
python -B -m scripts.heavy_return --output tmp/check-heavy.json
python -B -m scripts.second_reading --output tmp/check-second-reading.json
python -B -m scripts.shape_return --kg 120 --output tmp/check-heavy-shapes.json --cache tmp/heavy-shapes
python -B -m scripts.shape_return --kg 60 --output tmp/check-light-shapes.json --cache tmp/light-shapes
python -B -m unittest scripts.test_shape_return scripts.test_second_reading scripts.test_stance_return scripts.test_floor_return scripts.test_line_inventory scripts.test_geared_screen
```
