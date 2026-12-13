# Full-body movement comparison

**Keep the chest and thighs moving separately in the next model. The pelvis remains unresolved.** None of these layouts is ready for physical use. The step sequence is a virtual movement study, separate from the [two-segment climb](body-balance.md).

![Standing, raising one knee and bending with the pelvis fixed in the view](../concepts/full-body-motion.png)

## What changed the choice

The [plan](../work/body-motion-v1/protocol.json) compares the gaps a layout leaves as the mannequin bends. A second check asks if a band cuts through its own body region. The two tests favour different drawings.

| Layout | Largest body mismatch | Largest pelvic gap | Worst in extra bend | Scenes with a crossing / 49 |
| --- | ---: | ---: | ---: | ---: |
| One piece held at pelvis | 14.71% | 0% | 16.91% | 35 |
| Separate, follows each body part | 0% | 8.23% | 9.45% | 0 |
| Half the turn of each part | 7.73% | 4.32% | 9.07% | 35 |
| Linked by fixed rotation fractions | 6.68% | 4.91% | 7.85% | 34 |
| Refit every pose | 5.34% | 5.24% | 6.11% | 28 |

Distances are percentages of schematic standing height. The first two columns are separate maxima in the main sequence. The next column takes the worse of both errors in an extra asymmetric bend. The crossing count uses the revised drawing at the six keys, including standing twice, plus that bend on each of seven profiles. It counts a scene once if any of three outer surfaces crosses the corresponding body surface.

**A small marker error can hide a large geometry problem.** The linked option beat both extreme controls on every profile, including the extra bend. Yet it cut through a body region in 34 scenes. The separate version keeps bands aligned by construction. That leaves movement between them and the pelvis unexplained.

## How the motion works

The [model](../desk/body-motion.js) moves the torso, shoulders, elbows, hips, knees and ankles with rotations in the forward plane. It interpolates 101 frames, including a reach, high step, bend and opposite step. The pelvis stays in place for comparison. There is no floor contact, timing prediction, weight transfer or wall model. For example, both feet can be above the displayed ground during the bend.

Seven [survey group medians](body-sizes.md) change waist, thigh and back proportions relative to the middle example after normalizing for height. They all come from a middle height band. The scaling preserves drawing height and does not reconstruct actual circumferences or individual bodies. The poses, pivots and body contours are illustrative.

For each independently scored panel, one pair of markers tracks the moving segment and another pair represents the boundary with the fixed pelvis. Each pair gives a root mean square distance. The comparison retains the worse of the two, across all three panels and frames. Training and scoring use different points on the same assumed surfaces.

The linked option picks rotation fractions on the middle example in one symmetric bend. It tests fractions from zero to one in hundredths and freezes the lowest maximum training error for the torso and both thighs. The extra bend and six other profiles never participate in that choice. The per-pose option estimates a planar rotation and translation from both groups by least squares every frame. It needs the target pose in advance. This is an optimistic benchmark. A synthetic translation test confirms that simply splitting a displacement in half can improve both extremes automatically.

The [results](../project/body-motion.json) retain both errors, the worst zone and the rankings when the pelvic gap counts half or twice as much. The preferred refit changes with that priority. Among the frozen rotation rules the linked choice loses to the half turn when the gap counts twice as much. There is no measured reason to prefer one weighting.

## Follow-up checks

1. The [original drawing](body-crossings.md) failed at rest. The narrow bevels on the thigh bands went through the legs. For the viewer we extended the neighbouring ring outlines over those bevels and tested all five layouts again. Decorative parts and flat end caps are excluded.
2. In [714 sampled scenes](../project/body-panels.json) the separate version showed zero crossings against each band's own target. But the two bands touched or crossed each other in 314, and a band touched or crossed the opposite thigh in 245. The mannequin's own thigh surfaces met in 612. These are sampled surface tests. They cannot exclude complete containment, between-frame contacts or interference elsewhere.
3. We tried closing the visible transition by blending the upper and lower panel positions into the waist. Some drawn spans near the pelvis shrank to 23% of their standing length and others grew to 170%. The shoulder range was 56–146%. Those are changes in a drawing. No material response was modelled. The viewer keeps the regions separate so this deformation cannot hide the problem.
4. The [cross-section comparison](body-sections.md) shows why a circumference alone leaves inner thigh clearance uncertain. Changing an assumed shape can reverse the width result.

## What the recorded evidence adds

Two [recorded climbs](body-lateral.md) support modelling each leg's sideways movement separately. They do not include matching harness measurements. [Four distances across the torso and thighs](body-regions.md) also produced different rankings depending on the recording.

An independent [2007 harness study, Table 1](https://stacks.cdc.gov/view/cdc/186266/cdc_186266_DS1.pdf#page=7) used three-dimensional scans of participants standing and suspended. Even after selecting the best-fitting size, 24% of the overhead-style and 31% of the vest-style evaluations failed that study's fit criteria. Both were full-body harnesses. Those rates apply only to the studied products and sample. The paper cannot supply the matched moving surfaces for our step or establish performance of this concept.

The next comparison needs corresponding torso, pelvis, thigh and harness surfaces in the same poses, with measurement uncertainty. A record of a person moving without the harness cannot tell us where the harness moved. A qualified independent review of the whole activity remains outstanding.

## Reproduce with Node 22 or later

Run from the repository root with the committed aggregate profiles.

~~~sh
node scripts/body_motion.js
node scripts/body_crossings.js
node scripts/body_panels.js
node scripts/fit_preview.js --motion
node --test scripts/test_body_motion.js scripts/test_body_crossings.js
~~~

Changing the drawing cannot establish how a harness supports a person, what happens under load or how to recover after an interruption. The [whole-system questions](system-scope.md) remain open.
