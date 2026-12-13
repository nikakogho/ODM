# Can one contact spacing carry through a simulated climb?

**Yes at all seven prepared starts.** One shared pair completed the simulated half-metre ascent, stop and hold after a different initial adjustment at each mass. Both contacts stayed loaded. The 60 kg case came closest to the 575 mm peak rise limit. At 120 kg the less loaded contact carried as little as 15.08% of total normal force, above the 10% screen.

| Simulated person | Final rise | Peak rise | Lowest share of either contact | Highest utilization |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 495.5 mm | 569.2 mm | 42.72% | 7.35% |
| 70 kg | 496.1 mm | 566.2 mm | 45.58% | 12.44% |
| 80 kg | 496.5 mm | 563.6 mm | 43.89% | 18.79% |
| 90 kg | 496.9 mm | 561.3 mm | 37.74% | 26.83% |
| 100 kg | 497.2 mm | 559.3 mm | 29.85% | 37.16% |
| 110 kg | 497.5 mm | 557.6 mm | 19.83% | 50.35% |
| 120 kg | 497.7 mm | 555.8 mm | 15.08% | 56.71% |

The table uses a 0.5 ms timestep. Utilization is the largest of either contact's force relative to its cap and the combined force's horizontal or vertical offset relative to the corresponding model limit. Every case missed the separate feet-only screen.

## What changed

The [earlier two-contact comparison](contact-rows.md) calibrated two virtual tips independently for each person mass. This run starts with the 90 kg case's pair. The [seven stored adjustments](../work/contact-span-v1/summary.json) rotate that pair about its midpoint and shift it toward or away from the wall at the prepared starting pose. Each adjustment uses the known initial balance. The 66.743 kg equipment estimate stays separate from the simulated person mass.

The [solver](../scripts/span_motion.py) uses those adjustments verbatim. It fixes both free tips to the lower body before integration. The original 3D body dynamics, climb controller, brakes and two unilateral contact reactions then determine the motion. The wall force distribution can change as the points compress. Spacing means the straight-line distance between the undeformed tips. Their vertical separation on the wall can vary as the lower body turns.

The [protocol](../work/span-motion-v1/protocol.json) was published in `579c96b5` before the nine runs. The [saved results](../work/span-motion-v1/summary.json) include input and starting-state comparisons, initial force and moment errors, contact checks at every force evaluation, energy discrepancies, and hashes of the full frames and sensor samples. The [offline controls](../scripts/test_span_motion.py) independently reconstruct each starting pose and load, then check that deliberately corrupted audits fail.

## Checks and limits

All nine runs passed the declared checks. Halving the timestep to 0.25 ms at 60 and 120 kg changed final rise by 0.00867 and 0.01053 mm and peak tension by 0.00239 and 0.203 N respectively. The limits were 2 mm and 2 N. Interior masses have just one resolution each.

- The inputs, initial state and equilibrium preparation matched the archived starts. The largest initial force or moment discrepancy was below 8.73 × 10⁻¹¹ in SI units.
- Across 1,159,409 contact evaluations, the largest deviation from the reference spacing was 6.67 × 10⁻¹⁶ m or less. The largest difference between summed tip power and combined wall force and torque power was below 2.64 × 10⁻¹⁶ W.
- Body, rotor and interface energy discrepancies stayed below 0.0000144 J, 1.66 × 10⁻¹¹ J and 0.00335 J respectively. These checks assess numerical consistency.

At 90 kg the recorded adjustment has zero rotation and a translation of −7.69 × 10⁻¹⁷ m. Applying it changed the local tip positions by at most 5.60 × 10⁻¹⁷ m. The sensor trajectory hash differs from the earlier run. Final rise differed by 2.93 × 10⁻¹⁴ m and peak tension by 0.0001054 N. The maximum left–right tension difference changed from 0.000716 N to 0.000477 N. The terminal outcome and all declared checks agreed.

The settings assume each starting posture and load distribution are known. These results cover seven centred, preattached cases. They leave open whether one person can find the correct adjustment, whether two people of the same mass need different settings, and how the model handles faults. The comparison establishes neither continuous coverage nor physical fit or suitability for human use.

## Reproduction

The first command checks the published results without running new trajectories. The second reproduces the nine cases with fresh output paths.

```powershell
python -B -m unittest scripts.test_span_motion scripts.test_contact_rows
python -B -m scripts.span_motion --output tmp/span-repeat.json --traces tmp/span-repeat
```
