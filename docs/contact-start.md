# Can the same settings reproduce the starting balance?

**The three simplifications missed at least one prepared start.** In the [two-contact climbs](contact-rows.md), each mass began with an individually calibrated pair of virtual contact points. Moving both points together can recover the total push. It leaves a turning moment that the original balanced state did not have.

The [protocol](../work/contact-start-v1/protocol.json) was published in `997610a8`. Every comparison uses the same initial pose and velocities as its archived climb, plus the 66.743 kg equipment assumption. We reconstructed all seven calibrated starts and checked the three available forward calibrations to within 10⁻¹² m in the lower body's coordinates.

| Wearer in model | Contacts missing with unchanged 90 kg pair | Pitch moment error after a shared shift | Wall force error with a linear mass scale |
| ---: | ---: | ---: | ---: |
| 60 kg | 0 | −17.15 N·m | 0 N |
| 70 kg | 0 | −13.43 N·m | +74.11 N |
| 80 kg | 0 | −7.96 N·m | +122.43 N |
| 90 kg | 0 | 0 N·m | +134.74 N |
| 100 kg | 1 | +11.47 N·m | +97.03 N |
| 110 kg | 2 | +27.69 N·m | −6.28 N |
| 120 kg | 2 | +39.55 N·m | 0 N |

The columns describe separate tests. Errors are model output minus the original reference.

- **Unchanged 90 kg settings.** Keep the same two coordinates on the rotating lower body. At 110 and 120 kg neither point reaches the wall in the corresponding recorded pose.
- **Shared shift.** Let both points move the same distance along the wall normal for each mass. The change in compression is equal at both points. With equal stiffness it restores the sum of the forces but cannot independently choose how the force divides. All seven normal errors are below 0.0000001 N. Six pitch errors exceed 7 N·m.
- **Linear mass scale.** Interpolate the two local coordinates from the 60 and 120 kg settings. The two endpoints match by construction. None of the five intermediate cases recovers the reference forces and moments.

This is a numerical comparison at time zero. The [original tolerance](../work/contact-rows-v1/protocol.json) for reproducing the initial force and moment is a software consistency check. It says nothing about manufacturing accuracy. Other poses, a nonlinear adjustment or an independently adjustable pressure split remain open. The results cannot establish a failed climb or the minimum number of physical controls. No participant input or physical testing was involved.

Run `python -B -m scripts.contact_start` for the [full comparison](../work/contact-start-v1/summary.json) and `python -B -m unittest scripts.test_contact_start` for the [checks](../scripts/test_contact_start.py). The [calculation](../scripts/contact_start.py) reads the original full-precision states and reuses the two-contact law.
