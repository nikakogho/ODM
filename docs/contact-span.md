# Can one fixed spacing recover all seven starting balances?

**Yes, in the model, if the pair can shift and tilt together.** We took the same two virtual contact points from the 90 kg simulation and kept the distance between them constant. At each of the seven recorded starting poses, adjusting the position and angle of the pair recovered the original forces and moments. The 90 kg case required no change.

This is a fit to **known equilibrium states**. It does not predict the right setting from weight or show how to find balance while putting on equipment. The [earlier five climbs](contact-rows.md) used separate, individually calibrated pairs. The [follow-up study](span-motion.md) tested the shared geometry in motion and supplies the [dashboard replay](span-replay.md).

## Why the angle matters

Moving both points the same distance changes the total push. In the [previous test](contact-start.md), that alone left a turning imbalance at six of the seven poses. Tilting the pair shifts some pressure from one point to the other, changing the turning effect without requiring different spacing.

| Start model | Matched starts | What was supplied |
| --- | ---: | --- |
| Unchanged 90 kg pair | 1 / 7 | One setting |
| Shared translation | 1 / 7 | Required total push at each start |
| Straight interpolation | 2 / 7 | Both endpoint calibrations and wearer mass |
| Rigid translation and rotation | 7 / 7 | Required total push and pitch moment at each start |
| Per-case calibration | 7 / 7 | Original balance and separate contact coordinates |

The two endpoints in the interpolation are inputs. Each successful calibrated comparison uses information from the target pose. These are checks of geometric compatibility, not predictions for unseen people.

## Evidence and decision

The [protocol](../work/contact-span-v1/protocol.json) was committed in `69020c5e`. The [solver](../scripts/contact_span.py) bisects the rotation angle. At each trial angle it solves for the common shift along the wall normal using the same unilateral law as the forward simulations. Both contact forces remain positive and below the model cap at all seven solutions. The smallest share is 15.14%. Spacing errors are below 10⁻¹² m. Each force or moment component agrees to within 10⁻⁷ in SI units. Those limits test the calculation only.

**Keep one spacing as a virtual candidate.** The next physical comparison needs measured contact geometry, compliance and the body and attachment locations in a common pose. A calibrated simulation cannot supply those missing observations. No hardware, human use, buying decision or continuous mass coverage follows.

Run `python -B -m scripts.contact_span` to reproduce [the saved comparison](../work/contact-span-v1/summary.json) and `python -B -m unittest scripts.test_contact_span` for an [independent coordinate and torque check](../scripts/test_contact_span.py), the unchanged 90 kg control and a deliberately unbracketed case.
