# Faster braking did not prevent loss of tension during the final descent

**Both simulations touched down and ended before the model could show a stable return to standing.** Faster braking delayed the exit by 9.5 ms in the recorded traces. Both energy checks had already failed while the lines still carried over 500 N each. The times describe model behavior on one grid.

[Dashboard](http://127.0.0.1:8765/#overview) · [Paired results](../project/late-floor.json) · [Simulation](../scripts/late_floor_cases.py) · [Analysis](../scripts/late_floor.py)

## Why the earlier result changed

During the [near pause at 20 seconds](floor-ramp.md), the faster response kept the feet off the floor for three seconds. The model had 10.05 mm of clearance and very little vertical motion. At 21 seconds it had 5.13 mm of clearance and the centre of mass had descended at an average of 18.66 mm/s over the preceding 100 ms. Both speed and clearance changed. These cases cannot establish a minimum stopping distance.

We interrupted the same 120 kg middle drawing with 30 kg of assumed gear. Electrical power remained available. Both responses began immediately at interruption. The faster one used half the rise time of the original. Neither reached the simulated braking ceiling before the run ended.

| Time since the interruption | Original | Faster |
| --- | ---: | ---: |
| First step with floor reaction | 73.75 ms | 76.00 ms |
| First energy error above 0.003 J | 77.75 ms | 82.25 ms |
| Zero line pull and end of trace | 88.50 ms | 98.00 ms |
| Time recorded from first floor reaction | 14.75 ms | 22.00 ms |

The [uninterrupted return](../project/second-reading.json) still had 3.24 mm of clearance after 100 ms. It first reached the floor after 396.25 ms. Its much slower approach cannot substitute for the missing end of either interruption.

## What the exit means

At the last shared sample, 88.5 ms, the original model showed zero pull and the faster one showed 289 N per line. The latter fell to zero 9.5 ms later. Neither completed the 50 ms observation after floor contact. The final observation has no outgoing step. Its predicted floor reaction contributes no impulse.

| Diagnostic | Original | Faster |
| --- | ---: | ---: |
| Pull per line when the energy check first failed | 502 N | 522 N |
| Largest absolute energy error | 0.01646 J | 0.01287 J |
| Payout speed at each exit | 119 mm/s | 75 mm/s |
| Rate of increase in line endpoint distance at exit | 16 mm/s | 17 mm/s |
| Remaining extension at exit | 0.080 mm | 0.055 mm |

The floor was already reacting and the shaft was still feeding out line. At each exit the model's negative damping term cancelled the elastic pull with positive extension remaining. The [line force study](floor-line.md) explains this distinction. Zero modeled pull does not establish physical slack or actual slip. The energy discrepancy began before the traction exit. The available records cannot establish a landing force or successful recovery.

## What can be reused

The [older one-dimensional slip code](../simulation/src/odm_sim/stage04_dynamics.py) changes rope speed when the requested tension exceeds its upper capacity. This interruption crosses the **lower** traction bound instead. The [hybrid contact reference](r13-hybrid-traction-reference.md) distinguishes rotor arrest from rope slip. Its [articulated extension](r13-articulated-hybrid.md) carries material and contact states missing from this reduced restart. Neither result establishes the transition through this floor contact.

**Next decision.** Separate the energy discrepancy immediately after contact from the later traction exit. Check what the earlier contact models can contribute before changing braking times again. Retain the failed runs, the original stopping rule and the energy limit.

## Reproduce

The original run starts from standing and matches all 211 active samples through the interruption, including the battery energy history. The ascent also matches its 481 saved samples. A local state captured at 21 seconds reproduces every column of the 355 original samples. The first changed request is at 5 ms. Both runs use a 0.25 ms step. The recorded mechanical observations and energy errors agree through the first request change.

Run with the [existing study prerequisites](floor-interrupt.md#reproduce) and a fresh local folder. The approach, snapshot and raw traces stay local.

```sh
python -B -m scripts.late_floor_cases --folder tmp/check-late-floor
python -B -m scripts.late_floor --folder tmp/check-late-floor --output tmp/check-late-floor/result.json
python -B -m unittest scripts.test_late_floor scripts.test_floor_ramp scripts.test_floor_line
```
