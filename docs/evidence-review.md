# What carries forward

**Follow-up on 13 December** · [Two finer numerical comparisons](contact-convergence.md) now pass for the specified 120 kg fault. The original coarse failure below remains part of the record.

Reviewed 13 December 2026 for contact-assisted climbing. **Adjustability at donning remains unproven.** The project has varied the mass of a simulated person. It has yet to demonstrate that the same equipment accommodates different bodies, including people of equal mass with different proportions.

## Keep

| Evidence | Useful result | Limit |
| --- | --- | --- |
| [Editable body and harness geometry](stage-09a.md) · [scenario](../simulation/scenarios/stage_09a_harness_geometry_3d.json) | Torso and pelvis frames, landmarks and route lengths can change independently. Reuse their measurement fields and geometry tests. | Provisional dimensions, separate from the contact fixture. Changing the mass or height label alone does not resize the geometry. |
| [Two-body static calculation](../work/contact-fixture-v2/summary.json) · [assumptions](contact-fixture-contract-2026-10-23.md) | Fixed rollers passed 61 integer masses, 16 sensitivity cases and nine static positions. At the one nominal geometry, forces vary linearly with mass plus a constant, so positive endpoint forces cover 60–120 kg. | No measured load sharing, slip, passive stability or fit. The 66.743 kg equipment load is a comparison input, separate from the person. |
| [Saved motion results](../work/contact-first-report-v1/summary.json) · [interpretation](contact-first-decision-2026-10-23.md) | Seven of seven sampled masses completed the nominal half-metre ascent on an ideal controlled pad. Both endpoint step-size comparisons passed. | Zero of seven met the foot-contact screen. The model moves the contact point by command. It never ran the fixed rollers through that motion. |

## Stop or defer

- **Reject the tested shortcuts.** All six forward-pickup attempts failed to settle. In the separate [feet comparison](contact-fixture-test-plan-2026-10-23.md), the adjusted 60 kg case needs a strap to push. These results reject those configurations only.
- **Keep the 120 kg power-loss failure visible.** The coarse result breached the energy tolerance. Peak tension differed by 3.299 N between step sizes against a [2 N limit](contact-first-contract-2026-10-23.md). The fine run alone cannot clear the comparison.
- **Park [free suspension](n11-coupled-suspension.md).** The 73.135 kg candidate still lacks accepted local dynamics. The continuous mission never ran. Reopen if the goal requires free suspension. Neither historical mass is a purchasing requirement.

## Next evidence worth collecting

Separate mass coverage from fit coverage. Compare different torso lengths, breadths and circumferences at the same mass, with each measurement sourced or explicitly unknown. Record which adjustments a single design allows at donning, which geometry conflicts remain and which body profiles have no evidence. [Existing body-data notes](r19-body-data-source-boundary.md) explain the gaps. Keep any future physical measurements distinct from predictions.

## Recheck

From the repository root, 29 focused tests passed (7 motion checks, 8 fixture checks, 14 geometry checks).

```powershell
.\.venv-contact-dev\Scripts\python.exe -B -m unittest scripts.test_contact_assisted_screen scripts.test_contact_fixture_design simulation.tests.test_stage09a_harness_geometry_3d
```

Using `.venv-reports` with fresh temporary output directories, [recomputing statics](../scripts/contact_fixture_design.py) and [reaggregating 20 saved motion attempts](../scripts/report_contact_first.py) reproduced both linked JSON summaries byte for byte. No trajectory was re-simulated. All eight motion campaigns' physics source hashes match the current files. The observer script has since changed, and the first two campaigns predate the contract addendum. The [decision record](contact-first-decision-2026-10-23.md) describes the fault classification correction. This review covers the local checkout, including uncommitted October evidence.
