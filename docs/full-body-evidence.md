# What did the earlier full-body work establish?

**Keep full-body fit and stability open.** The archive contains an editable whole-body drawing and several motion models. No run demonstrates that one adjustable harness fits different people from 60 to 120 kg and remains stable as they move.

| Evidence worth keeping | Limit on the conclusion |
| --- | --- |
| [Stage 9A](stage-09a.md) preserved the earlier pose. Its 81 variations checked landmark geometry and force balance. | The head and limbs moved with two rigid bodies. Dimensions were provisional. Changing the mass label did not resize the body. |
| [9B-0](stage-09b0.md) exposed a 7.39% force imbalance in the original physical interpretation. [9B-1](stage-09b1.md) balanced a different static model across 27 variations. | The original drawing failed that interpretation. The replacement tested assumed surfaces and scaled landmarks, without measured anatomy or motion. |
| [9B-3](stage-09b3.md) repeated the supported climb after changing geometry and mass distribution. Rise barely changed, but peak angular speed more than doubled. | This used a 120 kg person and 40 kg equipment allowance. The [later solver](stage-12a2.md) still reduced the body to two segments. Neither tracked webbing moving across a person. |
| Later experiments tested [joint motion](r19-articulated-tree-reference.md), [surface contact](r17-articulated-surface-contact.md) and [strap motion](r20-frictionless-routed-strap.md). | These provide software checks. Their assumed shapes and pressure calculations cannot establish fit. A [separate comparison](r20-four-point-support-candidate.md) found no settling improvement. |
| [N11](n11-coupled-suspension.md) found static equilibria in a separate free-suspension model. | Local motion checks remained unresolved. The continuous mission never ran. |

## Current decision

Compare full-body options by documented size and adjustment evidence. Keep the [vest drawing](fit-flare.md) separate. Its [mannequin](fit-perimeter.md) understated waist circumference by 49.6 mm at the median. The [seven prepared climbs](span-motion.md) used a different equipment estimate of 66.743 kg. Both [changed-balance cases](span-refine.md) still tilted at 110 and 120 kg. The [recording discrepancy](phase-boundary.md) concerned the timing of a label. The angle already exceeded the model limit.

I checked the stored [9A](../simulation/results/stage_09a/candidate_parameterized_harness_3d/summary.json), [9B-0](../simulation/results/stage_09b0/candidate_component_benchmarks/summary.json), [9B-1](../simulation/results/stage_09b1/candidate_bilateral_pelvic_yoke_3d/summary.json), [9B-2](../simulation/results/stage_09b2/candidate_demountable_s355_yoke_static_hardware_3d/summary.json) and [9B-3](../simulation/results/stage_09b3/candidate_changed_yoke_supported_motion_3d/summary.json) summaries. All ten direct model and scenario hashes matched this checkout. All five summaries record passing development checks and explicitly exclude hardware prediction. No simulations were rerun.
