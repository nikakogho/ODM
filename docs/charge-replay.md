# Can a nearly full battery accept the returning power?

**The virtual battery could not absorb all the recorded power at 96.5%, 98% or 100% starting charge.** Both wearer masses reached this limitation. The [earlier trips](return-energy.md) started near 80% and completed their electrical accounting. Keep the extra energy destination open in the weight and cost estimate. The current model cannot establish where this energy would go.

[Try the replay](http://127.0.0.1:8765/#overview) | [Results](../project/charge-replay.json) | [Analysis](../scripts/charge_replay.py)

## First mismatch in the recorded demand

These are the two normal supported trips at the 0.25 ms step, with 30 kg of assumed gear. We applied the recorded demand from both drives together. Each replay stops at the first interval the battery model cannot match.

| Starting charge | 60 kg wearer | 120 kg wearer |
|---|---|---|
| Original 79.901%, 90% and 95% | Matched | Matched |
| 96% | Matched | 13.937 s while lowering |
| 96.5% | 7.9735 s before the return | 12.849 s while lowering |
| 98% and 100% | 7.9735 s before the return | 12.773 s while lowering |

The lighter model briefly sends energy back as it settles near the top. The heavier model draws more current on the way up and first sends energy back during the descent. All mismatches precede the [separate interruption](descent-loss.md), so the interrupted replays encounter the same first event. All integration steps agree on which starting charges match. First mismatch times differ by at most 0.5 ms.

A mismatch is a limit of a fixed power history. Changing the starting voltage could change the motion and power demand in a coupled simulation. These percentages are test inputs for this particular model. They cannot establish charging instructions or a threshold for a real battery.

## How much energy has no destination?

The first mismatched interval accounts for less than 0.000004 J in each case. That amount depends on the sampling time. To judge whether the issue could persist, we separately bounded the entire original demand without extending a failed replay.

| Starting charge | Minimum unassigned energy at 60 kg | Minimum unassigned energy at 120 kg |
|---|---:|---:|
| 96% | Matched | 9.2 J |
| 96.5% | 139.6 J | 156.4 J |
| 98% and 100% | 143.9 J | 187.1 J |

Lower bounds are rounded down to 0.1 J for the normal trips at 0.25 ms. With the two highest starts, the model cannot accept any of the returning bus energy even after allowing for the entire trip's electricity draw. The 120 kg bound at 96% ranged from 9.257 to 9.272 J across the three steps. No purchase or part selection follows from this comparison.

### Why this is a lower bound

Assume the same electrical demand at each instant, no additional loads and the same virtual battery. Add up all positive bus work after combining both drives. The lowest open-circuit voltage less the largest modeled resistive drop gives a floor on voltage while drawing power. Divide all positive work by that floor and by pack capacity in coulombs. Even ignoring incoming charge, state of charge cannot decrease by more than that fraction. Repeat once using the resulting lower charge bound to tighten the voltage floor.

The [battery model](../simulation/src/odm_sim/stage05_control.py) reduces the allowed charging current as charge rises. Its value at the lower charge bound is an upper bound on permitted incoming current. While accepting charge, open-circuit voltage is below the model's cutoff. Multiply the current bound by the cutoff voltage plus the largest corresponding resistive rise. For each recorded interval, count only returning power above this generous ceiling. The sum of those excesses times the step duration is the minimum energy that needs another destination. A zero lower bound alone is inconclusive.

## Verification

The original current and state of charge reproduced within 0.000000001 A and 0.0000000001 respectively over 764,500 intervals from five paired histories. The simulation's [energy check](../simulation/src/odm_sim/stage12a2_energy_ports.py) rejected every first mismatch. We preserved the 120 kg, 0.5 ms interruption as a failed source run because of its earlier line and body energy discrepancy. The tables use the finer 0.25 ms normal trips only.

Use the saved folder from the [energy replay](return-energy.md#reproduce) and a new output file. The tests use tracked files.

```sh
python -B -m scripts.charge_replay --folder tmp/check-energy --output tmp/check-charge.json
python -B -m unittest scripts.test_charge_replay scripts.test_return_energy desk.test_server
```
