# What happens when the floor pushes back?

**All eight standing returns stopped when the feet began to load the virtual floor.** At both wearer weights, the controller still expects the model to be supported entirely away from the ground. It flags unexpected support before reaching the final hold. This identifies a missing transition in the simulation. It does not tell us whether a landing would be stable.

| Wearer | Time step | First contact bracket in seconds | Stop at 10 kN/m per foot | Stop at 50 kN/m per foot |
|---|---|---|---|---|
| 60 kg | 0.5 ms | 17.99400 to 17.99450 | 18.000 s | 17.995 s |
| 60 kg | 0.25 ms | 17.99450 to 17.99475 | 18.000 s | 18.000 s |
| 120 kg | 0.5 ms | 17.32650 to 17.32700 | 17.330 s | 17.330 s |
| 120 kg | 0.25 ms | 17.32700 to 17.32725 | 17.330 s | 17.330 s |

The time of first contact is bracketed by the last clear and first loaded state. Both stiffnesses give the same bracket within each run pair. At 60 kg with the stiffer floor, changing the integration step shifts the stop by one controller tick. The force seen by the controller changes from 1.57 to 19.90 N. The outcome repeats, but the force at the stop is sensitive to timing.

All four zero-force runs reproduced the earlier return. Holding the left step left about 12 mm of clearance at 60 kg and 19 mm at 120 kg. Those eight runs also reproduced the earlier motion because the floor never carried any load. All four wall points remained loaded. The spring work and stored energy agreed to within 0.000001 J through the last recorded state.

**Keep the current model for supported travel only.** More changes to assumed floor stiffness cannot supply the missing transition. A future landing model would need leg motion, a separate contact phase and a check on how load transfers between supports. Until then, keep the original stop rule and leave landing and recovery open.

## How we checked it

The [earlier replay](sole-return.md) put all standing feet above the original ground. We kept the [30 kg trip](return-trip.md) and set a hypothetical horizontal plane at the initial standing sole height of the middle drawing for each wearer. The two mass cases therefore use different world heights. Each starts supported, with the lines already attached. The floor is active only during the return. We did not simulate leaving the ground.

The [virtual floor](../scripts/floor_cases.py) uses a spring under the lowest vertex of each foot. At every force evaluation we rotate the dense foot meshes with the lower segment, project their vertices onto the vertical and calculate the signed gap. The normal load on each foot is `k * max(0, -gap)`. It acts upward through the lowest vertex, including its moment about the lower segment. These are two arbitrary stiffnesses for comparison. There is no floor friction, damping, leg compliance or deliberate weight shift. The held step changes geometry only. It does not move the simulated centre of mass.

The [original supervisor](../simulation/src/odm_sim/stage12a2_owned_kernel.py) checks the previous evaluation on a 5 ms clock. It treats more than 1 N of ground reaction during target settling as unexpected support. This is a condition of the earlier suspended-motion simulation. It has no interpretation as a human threshold. We kept the fault and the runner's stop on the first detected event. The solver still finishes that integration step. The last state, previous reading and peak within the last step are separate in the [saved results](../project/floor-response.json). None measures peak landing force.

The [comparison](../scripts/floor_response.py) checks the original frame, sensor and controller record hashes in the four zero-force controls and the eight held-step controls. For the standing cases it compares all recorded states and integration traces before the first step with a floor reaction. We verify force and moment power against vertex velocity, then compare accumulated work from the four Runge-Kutta stages against the change in stored spring energy. An initial development run rejected a NumPy scalar in the energy accounting. We converted the plane coordinate to a Python float and reran the complete grid without relaxing the checks.

## Reproduce

Use the original reference and the return folder from the [return instructions](return-trip.md). Use new paths for the simulation and report. The tests work from the tracked results.

```sh
python -B -m scripts.floor_cases --original tmp/roll-cases-299 --archive tmp/check-return --folder tmp/check-floor
python -B -m scripts.floor_response --folder tmp/check-floor --output tmp/check-floor.json
python -B -m unittest scripts.test_floor_response scripts.test_sole_return desk.test_server
```
