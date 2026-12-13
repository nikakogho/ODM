# Does the climb depend on moving the wall reaction?

**Yes, in this comparison.** All five original runs completed the half-metre ascent and hold. Holding the height of the wall force at its initial offset above the moving centre of mass triggered the body tilt limit during every ascent. The 60 kg case repeated that failure at both timesteps with good numerical agreement.

At 90 kg the two models had climbed almost the same distance at 3.86 s. The original had risen 250 mm and was still climbing. The fixed-height version had risen 248 mm and was already stopping for excessive tilt. Watching height alone would miss the difference.

## Matched runs

The [original controller](../simulation/src/odm_sim/integration_i2_supported_transition_3d.py) counters pitch by moving where the wall pushes. Its turning moment depends on the wall force times the vertical offset. The [comparison](../scripts/contact_passive.py) keeps the normal force law and holds that offset constant. It recomputes both moments before the equations of motion and energy accounting. The normal force can still change.

| Person | Original offset range | Fixed offset | First saved tilt fault | Rise at that sample | Original final rise |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 12.8–43.8 mm | 42.2 mm | 4.42 s | 320 mm | 495 mm |
| 90 kg | 104.6–160.1 mm | 157.0 mm | 3.86 s | 248 mm | 497 mm |
| 120 kg | 267.3–340.1 mm | 339.9 mm | 3.58 s | 217 mm | 498 mm |

The table uses 0.5 ms integration and 20 ms output samples. The displayed times are the first samples reporting the fault. The [scenario](../simulation/scenarios/integration_i2_supported_ascent_3d.json) checks the angular departure from the reference pose against 0.20 rad. The 120 kg coarse result has a numerical failure detailed below.

All five fixed-height runs ended with a brake-held status. Every one exceeded the original terminal speed and angular speed limits. Both 120 kg runs also lost wall contact. A brake status alone cannot establish a settled stop.

## How much confidence to place in the result

The [protocol](../work/contact-passive-v1/protocol.json) was committed in `c85d824b` before running. Each fixed-height run matched the original inputs, equilibrium preparation and initial frame exactly. All used the same 66.743 kg equipment comparison mass. The original 90 kg control was also rerun, reproducing its output sample hash, summary and energy ledger. The applied offset stayed within 6 × 10⁻¹⁷ m of its initial value under load.

- **60 kg.** Halving the step from 0.5 to 0.25 ms changed final rise by 0.064 mm and peak tension by 0.153 N, within the [2 mm and 2 N budgets](contact-first-contract-2026-10-23.md). Both runs passed the energy checks. Both failed the climb.
- **90 kg.** The 0.5 ms case passed the energy checks. This was a single-step-size diagnostic.
- **120 kg.** Both resolutions reported the same fault at the same saved time. Final rise differed by 0.056 mm and peak tension by 0.051 N. The coarse interface mismatch reached **0.028405 J**, above the 0.02 J limit. The finer value was 0.013948 J. The pair remains unaccepted.

**Decision.** Retain the earlier motion as a reference conditional on its ideal wall controller. Separate static equilibria do not establish that a fixed contact can follow the ascent. The test addresses only one initial offset per mass. A constant offset follows the moving centre of mass, so this is neither a fixed point in space nor a physical contact attached to a rotating body. It cannot rule out other contact laws or establish a requirement for powered adjustment. All cases still miss the feet-only screen. No physical or human-use claim follows.

## Reproduce

The [saved summary](../work/contact-passive-v1/summary.json) contains the source and trajectory hashes, sampled phase changes, individual checks and paired comparisons. The [controls](../scripts/test_contact_passive.py) verify torque, translation, replay and the distinction between numerical agreement and a successful mission. From the repository root, use fresh local output paths. The six simulations run concurrently.

```powershell
python -B -m scripts.contact_passive --output tmp/passive-replay.json --traces tmp/passive-replay
python -B -m unittest scripts.test_contact_passive
```
