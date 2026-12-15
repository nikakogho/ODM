# One smaller time step for the two floor interruptions

**Halving the time step roughly halved both energy errors. Both runs still failed.** The comparison uses the same 120 kg middle drawing, 30 kg equipment assumption and simulated response as the [first floor interruptions](floor-interrupt.md). No hardware or occupied test is involved.

[Dashboard](http://127.0.0.1:8765/#overview) · [Full results](../project/floor-refine.json) · [Comparison code](../scripts/floor_refine.py)

## What changed

We halved the virtual time step from 0.25 ms to 0.125 ms. Each calculation starts from standing. The controls, floor law, simulated interruption times, contact checks and **0.003 J** energy bound stay fixed. The near-floor case starts with about 10 mm of foot clearance, while the earlier case starts with about 258 mm.

| Interrupted at | First grid error | Finer grid error | Result on both grids |
| --- | ---: | ---: | --- |
| 16 seconds | 0.00735 J | 0.00367 J | Completed three seconds without touching the floor |
| 20 seconds | 0.01933 J | 0.00939 J | Stopped when line pull reached zero |

The later run reached the floor after 127.125 ms on the finer grid. The error first exceeded the bound 3.50 ms after that. The simulation stopped at 138.25 ms, just 0.25 ms later than before. Neither run reached the 32 Nm ceiling during this near-floor comparison. This rules out changing that ceiling from 32 to 40 Nm as a fix for the observed early exit in these two traces.

The two records cover only 11.25 and 11.125 ms after first contact. Over the longest whole-step window common to both, 11 ms, the calculated floor impulses were 29.66 and 29.97 N s. We checked both trace hashes. The normal 50 ms comparison remains unavailable. The early exit and failed checks preclude a physical landing estimate.

## Was the approach comparable?

We regenerated the ascent and active return on the finer grid. Each interrupted run had to reproduce its own active reference through the event, including all 481 ascent samples and battery energy at the top. The [reversed request](../scripts/floor_return.py) through 22 seconds agrees with the active return before any endpoint adjustment. The two different grids agree within 0.002 mm on foot clearance and centre-of-mass rise, and 0.64 N on line pull, over the saved 100 ms samples up to each interruption. These comparisons leave motion between samples open.

The uninterrupted control first reached the floor at 21.39625 s on both grids. The first 50 ms of floor impulse agreed within 0.00001 N s. The largest single-step reaction within this window changed by more than a factor of two. That sensitivity is one reason to avoid using an individual step as a physical force prediction.

## Where the numerical error appears

The [observer](../scripts/floor_refine_cases.py) reconstructs the body and line energy balance from successive states. For each line, it compares the change in stored energy and damping loss, less the moving-length energy flux, with work computed from initial tension times actual change in endpoint distance minus payout. It subtracts that signed discrepancy from the total to show what remains. Opposite signs can cancel.

| Finer grid, signed change in J | Line | Remainder | Total |
| --- | ---: | ---: | ---: |
| Earlier run, from standing to maximum absolute error | +0.00195 | −0.00562 | −0.00367 |
| Later run, from first floor reaction to exit | +0.00932 | +0.00144 | +0.01077 |

The earlier run misses the bound even though the line contribution partially cancels the remainder. In the later run the line accounts for about 87% of the signed change after contact. The quadratic term from changing extension contributes +0.00956 J over that interval. Totals use unrounded values. The later row measures a change from the contact state, whose error was already −0.00138 J.

The line contribution also includes the effect of body motion. It cannot identify the line law or the floor as the sole cause. The calculation independently expands the line term into changes due to the quadratic elastic energy, stiffness, the initial rate approximation and crossing zero extension. No term is deducted from the acceptance check.

**Next decision.** Test whether an energy-consistent integration of the line and body changes the zero-pull outcome. Start with a short virtual comparison that reproduces the original force and energy histories. Reject any apparent improvement obtained only by changing the reported energy or the acceptance bound. Pause additional time-step sweeps.

## Reproduce

Use the original raw cases from the [first comparison](floor-interrupt.md#reproduce) and a fresh working directory for the refined comparison. The replay files are local. The tests use the tracked summaries.

```sh
python -B -m scripts.floor_refine_control --folder tmp/check-fine-floor
python -B -m scripts.floor_refine_cases --folder tmp/check-fine-floor
python -B -m scripts.floor_refine --folder tmp/check-fine-floor --original tmp/check-floor-interrupt --output tmp/check-fine-floor.json
python -B -m unittest scripts.test_floor_refine scripts.test_floor_interrupt scripts.test_floor_return
```
