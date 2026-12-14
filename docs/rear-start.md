# Moving the pull back stopped the model from balancing

**Drop the 30 cm rear shift from this virtual layout.** Both wearer models kept rotating before the climb began. Raising the pull points alone passed startup. Shifting them back alone failed. Next, check whether a different path around the arms can keep the balanced pull points.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results and histories](../project/rear-start.json) | [Earlier drawing study](waist-route.md)

## The tradeoff

The farther back the line pulls, the more the body tends to tip forward. To counter that, the push from the wall would have to move higher. The model permits at most **60 cm above the combined centre of mass**. We checked the original standing pose at both wearer masses, keeping the same hypothetical 40 kg equipment load in each case.

| Rear shift with a 30 cm rise | Height needed at 60 kg | Height needed at 120 kg | Earlier drawings with a crossing, 60 / 120 kg |
|---|---:|---:|---:|
| None | 11 cm below | 3 cm above | 10,740 / 11,176 |
| 10 cm | 73 cm above | 81 cm above | 3,883 / 4,056 |
| 20 cm | 123 cm above | 129 cm above | 201 / 214 |
| 30 cm | 156 cm above | 161 cm above | 0 / 0 |

The crossings are from 15,175 and 15,913 retained scenes respectively. Those drawings used a different line endpoint, described below. The balance calculation alone rules out the three nonzero shifts for this pose. A smaller shift remains unresolved.

## What actually moved

We aligned the standing drawing with the original settled model. Each virtual force point moved up along its drawn line by 300 mm vertically, then 300 mm away from the wall. We converted the change into the lower body's coordinates once. The points rotate with that body during settling. Body segments, virtual equipment split (16 kg lower and 24 kg upper), controller and wall model stayed unchanged. The simulator recalculated line lengths and initial tension. It does not model the mass or flex of the links.

At rest the two symmetric lines must carry the weight. Their total force toward the wall is N and their combined pitch moment about the centre of mass is M. A wall reaction at height h contributes −hN, so h = M/N. In the original pose, the upper limit is reached at **80.7 mm** of rear shift for 60 kg and **66.6 mm** for 120 kg. These are necessary limits on a frozen drawing. An adjustable pair of contacts still has to fit, support positive loads and keep contact in motion. A changed posture could give a different answer.

## Startup checks

We repeated the four-second supported settling procedure with no ground support, then allowed only settled cases into the two-contact initialization. The old zero-rise and 100 mm rise controls reproduced their saved starts. The 300 mm rise alone also reached two loaded contacts at both masses. The original static wall forces matched the summed simulated reactions to within 0.001 N.

| Rear shift of 30 cm with 30 cm rise | 60 kg | 120 kg |
|---|---:|---:|
| Final maximum segment angular speed, limit 0.01 rad/s | 0.430 | 0.624 |
| Final centre of mass speed, limit 0.005 m/s | 0.024 | 0.047 |
| Samples with zero wall force out of 201 | 6 | 8 |

Halving the settling step from 1 to 0.5 ms kept the failures and zero counts. Samples were 20 ms apart. Counts describe the initial virtual wall support, not individual contact losses. We did not attempt a two-contact start or climb on the failed cases. No inference about human use follows.

## An error in earlier geometry comparisons

The [frame recorder](../simulation/scripts/run_e04_campaign.py) labels a fixture centre as `anchor_m`. The line in the force model ends **100 mm away** from that centre. Pointing at the centre predicted 125 and 206 N of wall force in the original controls, while the simulator gave 100 and 165 N. Using the actual line ends resolves the discrepancy. The table keeps the drawn pull points fixed while using those actual ends for force and moment.

The simulations already used the correct line ends. The recorded tilt failures still stand. Revisit calculated moments, travel and body clearance that relied on the centre before using them to choose a path. The old frozen comparison of unchanged pull direction applies only to its drawn rays.

## Reproduce

With the [original roll case archive](roll-response.md) available, run `python -B -m scripts.rear_start --original tmp/roll-cases-299 --output tmp/new-rear-start.json`. The 0.25 ms label identifies the source motion case. The settling steps are separate. Run `python -B -m unittest scripts.test_rear_start` for offline checks against the published results.
