# Why the simulation lost tension after touchdown

**The drive kept feeding out line after the feet touched the floor.** At the last sample the distance between the line ends was growing by about 19 mm/s. The drive was feeding out 136 mm/s. In the model, this rapid unloading cancelled the pull even though the line was still stretched by about 0.11 mm.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results](../project/floor-line.json) · [Earlier time step comparison](floor-refine.md)

## What changed

We replayed the [near-floor interruption](floor-interrupt.md) from 20 seconds, with 10.05 mm of clearance, the middle drawing, a 120 kg wearer and 30 kg of assumed gear. Both virtual runs used a 0.25 ms step and the same floor, drive, electrical supply, interruption and stopping checks. The original used the tension at the beginning of each step. The trial solved for a force consistent with the motion of the body and shaft over that step.

| From interruption | Original | Revised |
| --- | ---: | ---: |
| First energy error above 0.003 J | 128.50 ms | 59.00 ms |
| Start of first floor impulse | 126.75 ms | 126.75 ms |
| Pull per line at that instant | 665.11 N | 665.43 N |
| First sampled zero pull and stop | 138.00 ms | 138.00 ms |
| Extension left at exit | 0.1084 mm | 0.1090 mm |
| Largest absolute energy error | 0.01933 J | 0.00454 J |
| Signed error at exit | +0.01933 J | +0.00007 J |

**Both calculations failed.** The revised error crossed the bound earlier. Its peak came just before applying the first floor impulse. Looking only at the final error would hide the earlier discrepancy. Each trace covers just 11.25 ms on the floor, short of the 50 ms observation window. This comparison cannot establish actual landing forces, hardware performance or a physical failure time.

The [instantaneous line law](../simulation/src/odm_sim/stage10b_guides_terminations_capstan_storage.py) adds an elastic term to a damping term and clips negative pull to zero. At exit those terms were +48.25 and −50.58 N in the original and +48.52 and −50.51 N in the trial. The simulation stopped there. Neither trace shows the line reaching zero extension. The force used over the preceding step was still positive in both runs.

## How we checked the comparison

The [restart capture](../scripts/floor_restart.py) reproduced the full approach, saved the body, drive, battery and cumulative energy at the event and checked the trace against the original hash. The [replay](../scripts/floor_line.py) recreated all 553 samples across 18 columns exactly before changing forces. Its accumulated energy history agreed with the independent reconstruction to within 0.00000001 J. The comparison retained the energy error already present at interruption.

The [new integration](../scripts/floor_line_step.py) uses both endpoint distances and actual shaft travel. It splits the change in spring energy between extension and changing stiffness. At positive extension the elastic force is the mean stiffness times the mean extension. Damping uses the change in extension over the step. The body receives forces and moments computed from the displacement of each line end, including rotation. The shaft receives the same line pull, with the original tail term. Trial states are discarded between iterations.

The solve needed at most four iterations per step. The largest difference between applied and initial pull was 64.29 N. The absolute cable work discrepancies summed over both lines stayed below 0.0000000001 J in each step. This local check leaves the body integration and contact errors in the overall energy test. Only the later event has been tested with the new calculation, on one grid. The earlier interruption remains unresolved.

**Next decision.** Test a faster simulated braking response against the original from the same state. Neither run reached the existing braking ceiling. Check whether line payout slows before contact and whether the model retains tension or stops above the floor. Keep the energy bound and all early exits.

## Reproduce

Run from the repository root with the [original study prerequisites](floor-interrupt.md#reproduce) and a fresh local directory. The snapshot and traces stay local. The scripts have no hardware interface.

```sh
python -B -m scripts.floor_restart --folder tmp/check-line
python -B -m scripts.floor_line --folder tmp/check-line --output tmp/check-line/result.json
python -B -m unittest scripts.test_floor_line scripts.test_floor_refine scripts.test_floor_interrupt
```
