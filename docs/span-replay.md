# Why the wall force moves

**In the 90 kg replay, the load rises while the centre of pressure moves down relative to it.** Between 2.22 and 6.90 seconds the upper point’s push barely changes. The lower point pushes harder. The height of the combined force above the moving centre of mass drops by about 64 mm.

| Time | Lower push | Upper push | Upper share | Height above mass centre |
| ---: | ---: | ---: | ---: | ---: |
| 0.00 s | 62.8 N | 101.3 N | 61.7% | 157 mm |
| 2.22 s | 63.3 N | 104.4 N | 62.3% | 161 mm |
| 6.90 s | 90.0 N | 104.2 N | 53.7% | 97 mm |
| 10.51 s | 84.8 N | 107.2 N | 55.8% | 113 mm |

The upper share tells you how far the centre of pressure is from the lower point towards the upper one. Equal forces put the centre halfway between them. At 70 kg the lower point first carries more than half at 3.38 s. At 80 kg it takes the larger share at 5.92 s and gives it back at 7.66 s. These are the first saved frames showing each change.

In the [shared-spacing simulation](../work/span-motion-v1/summary.json), the pair starts at a different angle and position for each person mass. The distance between the two free tips stays fixed. They move with the lower rigid body, and each point’s compression and closing speed determine its force. The powered climb controller remains active. The simulation assumes a known starting balance and adds 66.743 kg of equipment to each case. It does not establish a setting from weight alone or demonstrate physical fit.

## What appears in the replay

The [data](../project/span-replay.json) follow the [original motion format](motion-replay.md). The seven runs from 60 to 120 kg in 10 kg steps contain 3,697 frames. The solver advanced in 0.5 ms steps. The replay keeps each 20 ms sample and the exact final frame. Each frame adds four fields.

| Field | Meaning |
| --- | --- |
| `low_contact`, `high_contact` | Lower and upper points projected onto the wall, in world metres |
| `low_n`, `high_n` | Magnitudes of the two simulated wall reactions, in newtons along negative Z |

`wall_n` is the logged total, and `cop` is the logged centre of pressure. The centre is a way to show how the two points share the force. There is no third contact. The projections on the wall can move closer together even when the distance between free tips stays constant. The model provides no pressure map or contact area.

## How to check it

The [exporter](../scripts/span_replay.py) checks the input, initialization, first frame, full frame history and sensor hashes against the [study results](../work/span-motion-v1/summary.json). Two samples share time zero. The first describes the original equilibrium. The second applies the new contacts to that same state. The exporter checks the handover and uses the second.

For each displayed frame it rotates the saved local tips using the original unrounded lower-body quaternion. The normal speed includes the contribution from rotation. The exporter independently computes both reactions using the [wall model](../simulation/scenarios/integration_i2_supported_transition_3d.json), then checks the total within 10⁻⁸ N and centre within 10⁻¹⁰ m before rounding. It checks compression, utilization, the recorded minimum loads and each body's contribution to combined position and velocity. The [tests](../scripts/test_span_replay.py) reconstruct the point projections and force split from the committed replay and summary.

Run the first command using committed files. The second regenerates the replay from the original local full-precision traces in `tmp/span-motion-v1`. Those traces are needed to recover the point velocities and reproduce exact output. Neither command integrates a new trajectory.

```powershell
python -B -m unittest scripts.test_span_replay
python -B -m scripts.span_replay --output tmp/span-replay.json
```
