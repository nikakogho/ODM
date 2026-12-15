# What happened with the smaller brake ratings?

**Both lower ceilings missed the model's 150 mm drop limit in less than 0.6 seconds.** Keep the 32 Nm case as the comparison for the next layout. Neither smaller example currently justifies changing the equipment drawing on the strength of a lower price or weight.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results and failure records](../project/small-stop.json) | [Why these values](small-brake.md)

## The same first 600 milliseconds

| Virtual ceiling on each side | First limit action | Centre of mass drop at 0.60 s | Vertical speed at 0.60 s | First sample past 150 mm |
| --- | ---: | ---: | ---: | ---: |
| 32 Nm | 230 ms | 96.0 mm | 0.009 m/s upward | None |
| 20 Nm | 180 ms | 162.7 mm | 0.269 m/s downward | 553.5 ms |
| 16 Nm | 160 ms | 190.9 mm | 0.400 m/s downward | 495 ms |

The window ends before any run returns through its original support height or fails an energy check. We chose it after inspecting the traces. Threshold crossings use every 0.25 ms step. The chart samples every 25 ms. We did not substitute either catalogue brake into the simulation.

## Why the terminal status alone is misleading

- **32 Nm** reproduced the [earlier result](lower-stop.md). The full three-second drop peaked at 96.11 mm.
- **20 Nm** completed its numerical checks and reported a held state, but the body was still descending at approximately 0.05 m/s at the end. It failed the earlier motion, descent and settling criteria. The model has no floor here, so later travel through the original support height does not predict a landing.
- **16 Nm** crossed 150 mm before the first interface energy error over 0.02 J at 1.3425 s. The run later exhausted its simulated line inventory and aborted. Only the early comparison is used. Final drop, final speed and complete work are unavailable. The unfinished step requested a response but has no completed energy record.

These are rejections on a single integration grid. No minimum acceptable rating follows. A finer grid is worth revisiting if an equipment choice depends on either rejected case. The $200.41 catalogue saving does not resolve the response mismatch. The 20 Nm example also lacks a matched price.

## Scope and verification

The unoccupied comparison holds wearer mass at 120 kg and equipment at 30 kg, including 6 kg below the joint. Both drives are interrupted at 14.735 s on descent with the electrical bus still powered. Only the maximum response per side changes. This uses the earlier above-floor environment. It does not include the floor landing, the recent pelvis layout, different masses for actual products, thermal behaviour or brake timing measured on hardware.

The [review](../scripts/small_stop.py) checks the same approach against the original energy archive up to the first limited step. It verifies both axes, compares the work at every step with the ceiling times absolute angular motion, and rechecks the original energy and outcome tests. The 32 Nm control must reproduce the [previous trace and result](lower-stop.md). The 150 mm drop criterion belongs to the [existing model](../scripts/contact_assisted_screen.py). It cannot establish human safety.

## Reproduce

Start from the [original roll cases](roll-response.md), [energy archive](return-energy.md) and [32 Nm control](lower-stop.md). Use fresh output folders and paths.

```sh
python -B -m scripts.small_stop_cases --original tmp/roll-cases-299 --folder tmp/check-16
python -B -m scripts.twenty_stop_cases --original tmp/roll-cases-299 --folder tmp/check-20
python -B -m scripts.small_stop --small tmp/check-16 --middle tmp/check-20 --archive tmp/check-energy --control tmp/check-32 --output tmp/small-stop-check.json
python -B -m unittest scripts.test_small_stop
```
