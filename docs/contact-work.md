# Where the return simulation stops

**The revised calculation still cannot show stable foot support after the drive is interrupted.** Both runs crossed the energy limit. Later, both rejected a proposed step with zero pull. Their last recorded states still had positive tension.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results](../project/contact-work.json) · [Paired replays](../scripts/contact_work_cases.py) · [Energy analysis](../scripts/contact_work.py)

## What changed

We replayed the [two interruptions during the final descent](late-floor.md). The virtual 120 kg wearer had 30 kg of assumed equipment, 5.13 mm underfoot and electrical power available. We reproduced the original 355 and 393 samples, including the energy histories, before trying the [coupled line calculation](floor-line.md) at both braking speeds. It applies forces to the moving body and shaft using their displacement over each step. The original uses initial line pull throughout the step.

| Largest absolute energy error | Original braking | Faster braking |
| --- | ---: | ---: |
| Initial line pull throughout each step | 0.01646 J | 0.01287 J |
| Coupled line calculation | 0.00313 J | 0.00374 J |
| Unchanged limit | 0.00300 J | 0.00300 J |

The revised runs had different error histories. With original braking the error exceeded the bound at 57.75 ms, **16 ms before the first floor reaction**. With faster braking the error exceeded the bound at 87.25 ms, 11 ms after first reaction. Attributing all of the remaining error to touchdown would miss the first case.

## What happened to the line forces

| Coupled simulation | Original braking | Faster braking |
| --- | ---: | ---: |
| First floor reaction | 73.75 ms | 76.25 ms |
| Last recorded state after interruption | 88.25 ms | 98.00 ms |
| Pull per line at that state | 3.81 N | 1.28 N |
| Proposed pull for next step | 0 N | 0 N |
| Lower traction bound | 0.434 N | 0.434 N |

The first attempt raised an exception when the proposed force fell below the traction bound. We captured that rejected proposal, replayed the accepted steps up to it and checked every observed line state for equality. The rejected step contributes no time, motion, work or impulse. The earlier controls reached zero *instantaneous* pull. The coupled runs rejected zero *step* pull. Neither establishes what a real line would do next.

## Separating the energy changes

For each control we calculated the signed change in energy error from first floor reaction to exit. The line contribution is the change in stored energy and damping loss, less the moving-length flux and the work of initial tension over the actual change in length. It uses both endpoints and actual shaft travel. The remainder includes the effects of body motion and contact.

| Control after first floor reaction | Line | Remainder | Total |
| --- | ---: | ---: | ---: |
| Original braking | +0.01827 J | −0.00005 J | +0.01822 J |
| Faster braking | +0.01584 J | −0.00201 J | +0.01384 J |

The terms partly cancel. In each coupled replay the sum of absolute cable work discrepancies after first reaction was bounded by 0.0000000002 J, using the largest accepted discrepancy per step times the number of steps. The body and line energy check still uses the full error from standing. These figures cover one time grid and incomplete returns. No physical landing force can be inferred.

## Can the older slip simulation continue the run?

The [articulated model](../simulation/src/odm_sim/r13_articulated_hybrid.py) keeps distributed material coordinates, additional rotor states, friction modes and event history. Its [short reference](r13-articulated-hybrid.md) shows rope motion continuing after rotor arrest. Our reduced restart has body position and rates, paid length, a shared drive, battery and work totals. Those quantities cannot reconstruct the earlier model's complete contact and material history. The [one-dimensional alternative](../simulation/src/odm_sim/stage04_dynamics.py) handles an upper traction limit. The failed step here crosses the lower limit. Neither supplies a verified continuation of this floor return.

**Next decision.** Test whether using the average body velocity during free motion reduces the error already present before touchdown. Keep the contact and traction checks, and retain each failed control.

## Reproduce

Use the [local 21-second approach](late-floor.md#reproduce) with a new output folder. The histories and rejected-step diagnostics stay local apart from the tracked summary.

```sh
python -B -m scripts.contact_work_cases --approach tmp/check-late-floor --folder tmp/check-contact-work
python -B -m scripts.contact_work --folder tmp/check-contact-work --output tmp/check-contact-work/result.json
python -B -m unittest scripts.test_contact_work scripts.test_late_floor scripts.test_floor_line
```
