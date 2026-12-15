# What failed when we added the floor

**Neither interrupted return passed the energy check.** In the later run, the feet touched the floor and simulated line pull reached zero before the 32 Nm ceiling took effect. Changing that ceiling alone between the two previously tested values cannot change this part of the simulation. The landing force remains unknown.

[See the comparison](http://127.0.0.1:8765/#overview) · [Records including both failures](../project/floor-interrupt.json) · [Two uninterrupted states](return-clearance.md)

## Two interruptions of the same virtual descent

We used the middle drawing with a 120 kg wearer model, 30 kg of separate equipment and 7.01 kg assigned to the lower segment. The symmetric floor model uses a shared drive state for both paths. Each case starts from standing. The drive history, body rise, foot clearance, line pull, wall and floor forces and battery energy match the [active return](stance-return.md) at every saved 100 ms sample through interruption. The first run matched 161 samples and the second matched 201.

| Recorded in the model at a 0.25 ms time step | Earlier | Later |
| --- | ---: | ---: |
| Interruption time | 16 s | 20 s |
| Starting foot clearance | 257.65 mm | 10.05 mm |
| Starting line pull per side | 744.37 N | 743.25 N |
| Time observed after interruption | 3 s | 0.138 s |
| First floor reaction after interruption | None observed | 0.12675 s |
| Minimum horizontal wall force | 128.33 N | 117.87 N |
| First reach of the 32 Nm ceiling | 0.230 s | Never reached |
| Maximum absolute body energy error | 0.00735 J | 0.01933 J |
| Existing [floor return check](../scripts/test_floor_return.py) | Failed | Failed |

In the earlier case, the model remained above the floor. In the later case the calculation stopped on its traction check at 20.138 s. It reached only 12.34 Nm of simulated braking capacity per side. The comparison uses an available torque bound. Actual work depends on shaft motion. Neither case substitutes physical hardware.

Only 11.25 ms of steps after the first floor reaction were available in the later run. This is too short for the 50 ms impulse comparison used in the [landing study](floor-return.md). The complete impulse is left empty. The raw peak is a time-step-dependent reaction in a rigid contact model. It cannot be interpreted as a physical force. The uninterrupted reference reaches the floor 1.396 s after the same 20 s point.

## Checking the two energy accounts

The [drive model](../scripts/floor_interrupt_cases.py) sets simulated current requests to zero at the interruption. Actual current evolves in the existing model. The electrical bus stays active. We use the [earlier interruption](lower-stop.md) response with the same 5 ms control period and 0.75 s request curve. We count the brake work once in total drive losses and check individual rotor steps. The drive error stays below 0.0000001 J in both runs. The body and line energy check is separate, with the original 0.003 J bound.

The [independent calculation](../scripts/floor_interrupt_audit.py) reproduced both traces exactly with the original step size. It reconstructs body work using successive paid lengths and compares the change in line length with the change predicted from the speed at the start of each step. Maximum energy error before interruption was below 0.00078 J in both cases.

- In the earlier case, the first threshold crossing came 234.25 ms after interruption. No foot contact occurred. The floor impact cannot explain this error.
- In the later case, the first contact state was still inside the bound at −0.00276 J. The first crossing followed 1.75 ms later. From first contact to termination, the signed error changed by about 0.0221 J. Over those same steps the accumulated travel correction changed by only 0.00014 J. That term alone cannot account for the post-contact change.

**Next decision.** Separate time-step error from contact and line unloading. Compare the same intervals with a finer virtual step and unchanged work checks. Keep the failed runs, and leave the missing impulse empty. Do not pursue more brake prices on the basis of these runs.

## Reproduce

Use fresh paths. The second command repeats both cases with independent observation of the body work terms. It requires the original records and traces to match. The unit tests use only tracked summaries.

```sh
python -B -m scripts.floor_interrupt_cases --folder tmp/check-floor-interrupt
python -B -m scripts.floor_interrupt_audit --original tmp/check-floor-interrupt --folder tmp/check-floor-audit
python -B -m scripts.floor_interrupt --folder tmp/check-floor-interrupt --diagnostics tmp/check-floor-audit --output tmp/check-interrupt.json
python -B -m unittest scripts.test_floor_interrupt scripts.test_return_clearance scripts.test_lower_stop
```
