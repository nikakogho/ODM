# The virtual climb starts on the floor

**The simulation carried one evolving state from standing to about half a metre above its initial height.** Both lines already carried some load when it started. The motors stayed active through the final pause. The [original return](floor-return.md) reached the floor but stopped early. The [revised returns](stance-return.md) change the final two seconds.

[Explore the climb](http://127.0.0.1:8765/#overview) · [90 kg simulation](../project/continuous-climb.json) · [60 and 120 kg simulations](../project/climb-range.json)

## Does changing the feet change the climb?

**All eight additional ascents finished.** With the same mass and different sole positions, the final rise varied by less than 0.8 mm. This assumes each drawing starts at its own balance point. The requested lengths at the end of the initial transfer differ by about 184 mm between the outer drawings. The simulation looks these lengths up in the [entry study](../project/entry-length.json). It leaves open how to find them when putting the rig on.

| Wearer | Shorter drawing | Middle drawing | Taller drawing |
| --- | ---: | ---: | ---: |
| 60 kg | 505.93 mm | 506.30 mm | 506.67 mm |
| 120 kg | 505.48 mm | 505.87 mm | 506.27 mm |

These are final rises at 0.25 ms. We reused the middle runs. Across all six combinations at the common 25 ms samples, changing the step from 0.50 to 0.25 ms changed rise by less than 0.005 mm, clearance by less than 0.007 mm and line tension by less than 1.57 N. The weaker wall contact row carried at least 24.1% of the wall load after release on both grids.

In the [underlying body model](../project/posture-path.json), the sole endpoints are the only fields that change between drawings at a given mass. Their vertical offset in the local frame ranges from about 919 to 1,104 mm in magnitude. The torso, inertia, attachment locations and frame stay fixed. These [extra runs](../project/shape-climb.json) end at the top. The [full returns](stance-return.md) check each ascent against its matching reference. They cannot establish full-body fit or population coverage.

## The first pause exposed a difference

At 60 kg the shorter drawing first lost floor force at 0.877–0.879 s during the first ramp. For all five other combinations of drawing and endpoint mass, the floor still carried more than 100 N at 1.5 s. The shorter example had just 0.021 mm of clearance then. At 25 ms sampling intervals all six first reached at least 5 mm at 2.025 s on both time grids. First loss of force and clear separation are different events.

The absolute lengths above vary with starting height. Measuring take-up **relative to each tensioned start** gives a smaller range. The first request at 60 kg took up 1.809–1.818 mm across drawings, versus 2.673–2.887 mm at 120 kg. The 90 kg middle reference used 2.349 mm. This suggests a direct test of whether the model needs the separate lookup for this phase. A near match in final height alone could hide a different transfer of load.

## Original middle drawing

The body model has two moving segments and one set of dimensions. The wearer masses are separate from 30 kg of assumed gear, distributed as 7.01 kg below and 22.99 kg above. Each run begins with the feet supporting most of the weight and with tension in both lines. The first three seconds follow the [short drive comparison](drive-transfer.md). At 90 kg we checked the full set of 121 recorded samples and cumulative energy values at three seconds against that earlier run at each resolution.

We then asked for another 490 mm of line travel over eight seconds, followed by one second with a constant length request. This changes the request alone. The simulation continues to evolve body position, velocity, line stretch, motor current, shaft speed and battery charge. The body can rise by a different amount from the length taken in. The table reports the finer 0.25 ms calculation, with rise measured at the combined centre of mass and clearance at the lowest point of either foot.

| Wearer | First step with no floor force | Final rise | Final foot clearance | Minimum weaker wall row share after release |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 1.625 s | 506.30 mm | 506.30 mm | 24.8% |
| 90 kg | 1.639 s | 506.28 mm | 506.25 mm | 30.2% |
| 120 kg | 1.675 s | 505.87 mm | 505.63 mm | 40.6% |

## What we checked

- All three cases completed 12 seconds at both 0.50 and 0.25 ms time steps. The feet briefly slid, then left the floor and stayed clear. A step with zero floor force is a contact event. The separate clearance measurement checks actual separation.
- After release the weaker wall row carried at least 24.7% of the total wall load across the six runs. At the 25 ms recorded samples without floor force, total wall load was at least 57.7 N and the weaker row carried at least 21.8 N. These sampled force minima can miss events between samples.
- The simulated centre of mass rose roughly 6 mm farther than half a metre. During the one-second pause, its sampled height varied by less than 0.09 mm. The motors were still active. The recorded peak vertical speed during this pause is for the lower segment only.
- At common sample times the maximum discrepancy between time steps was under 0.004 mm for body rise and foot clearance, and under 1.28 N per line. The largest line length tracking error across all steps was below 0.11 mm. The peak mechanical energy discrepancy fell with the smaller step, from at most 0.00156 J to under 0.00078 J.
- The simulated battery supplied about 1.16, 1.73 and 2.41 kJ respectively on the finer grid. These numbers depend on the drive assumptions and exclude the separate source of tail tension.

## What remains open

- Both drives share a symmetric motion, with perfect measurements and an assumed floor friction coefficient of 0.3. These examples do not test sideways motion, changes of posture, fit under load or a population of different body shapes.
- The lines start tensioned. The drive also assumes constant tension on the loose end of each line. That adds about 40 J across both drives during the run. The model tracks this contribution separately. The mechanism, mass, price and energy needed to provide it on a wearable rig remain unresolved.
- The [earlier half-metre simulation](lower-ascent.md) used a different supervisor and initial state. Its completion criteria do not transfer to this experiment. A one-second pause with active motors gives no evidence for holding with the brake, handling a power loss or human use.
- The subsequent simulation tests the transfer back onto the feet. The [earlier return](return-trip.md) reached the starting height without modelling the floor.

## Reproduce

Use the [balance study dependencies](posture-path.md) and fresh output paths. The endpoint runs check the committed 90 kg result and its inputs before starting.

```sh
python -B -m scripts.continuous_climb --output tmp/check-continuous-climb.json
python -B -m scripts.climb_range --output tmp/check-climb-range.json
python -B -m scripts.shape_climb --output tmp/check-shape-climb.json
python -B -m unittest scripts.test_second_reading.ShapeClimb scripts.test_continuous_climb scripts.test_drive_transfer
```
