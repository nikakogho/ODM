# The energy check passes up to the traction limit

**Both revised simulations stayed within the energy limit during the recorded motion. Neither completed the return.** The model still rejected a step with zero line force just after touchdown. We have no prediction of stable foot support from these interruptions.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results](../project/free-motion.json) · [Simulation](../scripts/free_motion_cases.py) · [Checks](../scripts/free_motion.py)

## What changed

We started at the same instant in the [moving return](late-floor.md), with a 120 kg wearer, 30 kg of assumed equipment and 5.13 mm of clearance. We reproduced both [coupled controls](contact-work.md) exactly, including every trace column, energy error and rejected force. Both braking responses kept their previous settings. Electrical power remained available.

The control advanced the body using its velocity at the end of each 0.25 ms step. During free motion the revision used the mean of incoming and outgoing velocities for both position and line displacement. The line forces, support reactions and shaft travel were solved together. The first step with floor reaction and all subsequent contact steps retained the original position update.

| Result | Original braking | Faster braking |
| --- | ---: | ---: |
| Peak energy error, control | 0.003129 J | 0.003744 J |
| Peak energy error, mean velocity | 0.001912 J | 0.000568 J |
| Unchanged limit | 0.003000 J | 0.003000 J |
| First step with floor reaction, both methods | 73.75 ms | 76.25 ms |
| Time recorded after first reaction, both methods | 14.50 ms | 21.75 ms |
| Last recorded instant, both methods | 88.25 ms | 98.00 ms |
| Last pull per line, mean velocity | 5.01 N | 1.80 N |

**The result gives no evidence that the original calculation moved the feet too far down at first contact.** At the first step with floor reaction, using mean velocity actually left the feet about 0.0024 and 0.0031 mm closer to the floor. The contact solver still tests for contact using outgoing velocity. The calculation checked the resulting positions for penetration and found no violation in these traces. The grid is too coarse to infer a physical difference in touchdown timing.

## What the improvement buys

The energy discrepancy can be reduced without changing the stopping rule. In each revised case the recorded motion met the body, line, drive, rotor, depth and acceleration checks. The next proposed force was zero, below the simulated traction floor of 0.434 N per side. The model discarded that step. Neither trace includes even the first 50 ms of contact or establishes an actual landing force. The result covers one grid, one drawing and one interruption time.

We are pausing changes to the landing calculation. An extension would need a model of how the line and drive move relative to each other at low tension. The [older contact reference](contact-work.md#can-the-older-slip-simulation-continue-the-run) needs additional state. The next design question is what the [carried equipment](stop-room.md) leaves for a custom full-body harness within the cost and mass targets.

## Reproduce

Start from the [21-second restart](late-floor.md#reproduce) and [coupled controls](contact-work.md#reproduce). Use a fresh local folder. The checks independently reconstruct position changes from saved velocities, line travel from shaft rotation, and braking limits from the controller clock. Terminal observations contribute no work or extra time.

```sh
python -B -m scripts.free_motion_cases --approach tmp/check-late-floor --control tmp/check-contact-work --folder tmp/check-free-motion
python -B -m scripts.free_motion --folder tmp/check-free-motion --output tmp/check-free-motion/result.json
python -B -m unittest scripts.test_free_motion scripts.test_contact_work scripts.test_late_floor
```
