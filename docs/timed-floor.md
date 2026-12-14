# First timed lift from the floor

**The virtual feet cleared the floor in all three examples.** The previous half-metre climb began with the body supported above the floor. Here the model started at rest with its full weight on its feet. We prescribed the length of each line directly. The motor, controller and battery have yet to reproduce the transfer.

## What changed

At the length where a [static calculation](slip-path.md) allowed zero floor force, all three moving examples still had weight on their feet. They stayed in contact throughout the first pause. With further shortening the feet briefly slid and then cleared the floor. They did not touch again before the simulation ended at three seconds.

| Wearer | Floor load after first pause | First step without floor force | Foot clearance at end |
| --- | ---: | ---: | ---: |
| 60 kg | 116 N | 1.614 s | 10.11 mm |
| 90 kg | 151 N | 1.627 s | 10.11 mm |
| 120 kg | 245 N | 1.663 s | 10.08 mm |

All examples use the same middle body drawing, a separate 30 kg of assumed equipment, a friction coefficient of 0.3 and the same compliant wall model. Values above use the finer time step. The first unloaded step is an estimate from the force history. The [recorded samples](../project/timed-floor.json) show positive clearance every 25 ms from 1.7 s through 3 s at both resolutions.

## Virtual experiment

1. Start at the unloaded-line stance in the [balance model](posture-path.md). In one second smoothly reduce each line's paid length to the value at the earlier study's zero-floor-force endpoint for that mass. The amount varies with mass. Pause for half a second.
2. Smoothly shorten each line by a further 10 mm over one second and pause for half a second. Both ramps have zero first and second derivatives at their ends. This arbitrary second motion makes separation visible. The feet unload before the second ramp ends. This experiment does not estimate a minimum take-up or prescribe a drive command.
3. Evolve both segments continuously, with gravity, joint stiffness and damping, air drag, the existing four wall contacts and two elastic lines. At each step solve for the inelastic floor impulses that keep the predicted sole edges out of the floor. Include sticking, sliding in either direction and release. Floor forces are step averages. Check sole height against both dense foot drawings and re-evaluate the accelerations with those reactions in the three-dimensional body equations.

The wall begins unloaded. At 0.5 s one row is still unloaded in all six runs. A controller designed to stop on missing wall or unexpected ground contact would need separate examination. No such controller ran here.

## Numerical checks

- Halving the step from 0.50 to 0.25 ms changed the estimated release times by at most 0.25 ms. At common 25 ms samples, floor loads differed by less than 0.52 N and clearance differed by less than 0.0005 mm. Numerical agreement cannot bound errors in the geometry, friction or material assumptions.
- The largest acceleration discrepancy after applying the floor reactions was below 0.0000001 in m/s² or rad/s². Maximum penetration was below 0.000001 mm.
- The ledger includes gravitational, kinetic, joint, wall and line energy, line boundary work and moving material, dissipative losses and floor work. Peak absolute imbalance fell from at most 0.00725 J to 0.00363 J across the two resolutions. Net floor work was negative. Small positive numerical increments totalled less than 0.0000003 J per run.
- The comparison is symmetric and unoccupied, with rigid soles. It cannot establish physical fit, reliability, cost, safe use or the ability to land. The next decision is whether a model with finite drive response can reproduce the initial support transfer without resetting the body state.

## Reproduce

Use the [balance study dependencies](posture-path.md) and a fresh output path.

```sh
python -B -m scripts.timed_transfer --output tmp/check-timed-floor.json
python -B -m unittest scripts.test_timed_floor scripts.test_foot_response
```
