# Does the 120 kg power-loss simulation agree at finer steps?

**Both [fresh comparisons](../work/contact-convergence-v1/runs/summary.json) pass.** Halving the step from 0.25 to 0.125 ms and again to 0.0625 ms changed peak tension by **1.629 N then 0.809 N** against a 2 N limit. Final rise changed by 0.0762 then 0.0377 mm against 2 mm. Close this numerical question for the specified case. Retain the finest run for future comparisons if the model carries forward.

The [October comparison](contact-first-decision-2026-10-23.md) still fails. At 0.5 ms the body–drive interface mismatch reached 0.028760 J against 0.02 J. The peak tension changed by 3.299 N when the step halved to 0.25 ms, exceeding the 2 N limit.

| Step | Peak tension (N) | Final rise (mm) | Fault descent (mm) | Maximum interface mismatch (J) |
| --- | ---: | ---: | ---: | ---: |
| [0.5 ms, historical](../work/contact-first-power-loss-v1/contact-first-original-120kg-dual_drive_power_loss.json) | 1,199.552 | 48.091 | 21.580 | **0.028760** |
| [0.25 ms](../work/contact-convergence-v1/runs/0.25ms.json) | 1,196.253 | 48.246 | 21.438 | 0.014269 |
| [0.125 ms](../work/contact-convergence-v1/runs/0.125ms.json) | 1,194.624 | 48.322 | 21.368 | 0.007107 |
| [0.0625 ms](../work/contact-convergence-v1/runs/0.0625ms.json) | 1,193.815 | 48.360 | 21.333 | 0.003547 |

All three fresh runs started brake release at 0.750 s and ascent at 1.100 s, injected and detected the fault at 2.500 s, peaked at 2.825 s and finished held at 5.500 s. The largest body and rotor residuals were 0.000175 J or less and below 8 × 10⁻¹³ J respectively, within 0.001 J and 10⁻⁸ J. Each retained wall support and passed the 150 mm descent check. All failed the foot-region screen.

## What changed

The [prospective protocol](../work/contact-convergence-v1/protocol.json) was committed in `167af4b3` before the new runs. The same preattached E04 model uses a 120 kg person, 66.743 kg of carried load and a controlled wall pad. The timestep is the only changed model input. Each run starts from its own initialization.

The [new 0.25 ms run](../work/contact-convergence-v1/runs/0.25ms.json) reproduced all [archived](../work/contact-first-power-refined-v1/contact-first-original-120kg-dual_drive_power_loss.json) summary values, frames, samples and energy entries exactly. The added observer records timing. The corrected October assessment treats an interrupted ascent that reached the expected fault-held terminal as a completed fault scenario.

## How to read the comparison

The [runner](../scripts/contact_convergence.py) reads the model's maximum at every physics tick. Looking only at saved 20 ms samples would give 1,179.688 N at 2.820 s for the 0.25 ms run. The actual tick maximum was 1,196.253 N at 2.825 s. That sampling difference exceeds the entire 2 N comparison budget.

The [energy ledger](../simulation/src/odm_sim/stage12a2_energy_ports.py) reports the accumulated disagreement between the body integrator's tension work and explicit drive-side work. A decreasing mismatch under refinement is consistent with discretization error. It does not isolate a single cause for the peak tension difference.

This comparison cannot establish movement with feet alone, physical stopping performance, fit, or behavior across all masses and fault timings.

## Reproduction

From the repository root, use a fresh output path. The [comparison controls](../scripts/test_contact_convergence.py) also check the saved receipts. The three simulations share a 360 s wall-clock budget, so slower machines can return partial results.

```powershell
.\.venv-r39-check\Scripts\python.exe -B -m scripts.contact_convergence --output work/contact-convergence-v1/replay
.\.venv-r39-check\Scripts\python.exe -B -m unittest scripts.test_contact_convergence scripts.test_contact_assisted_screen
```
