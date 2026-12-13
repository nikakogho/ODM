# What if two loads of the same weight need different balance?

**Weight alone misses the change in this test.** We held each starting pose and mass fixed, then applied a turning effect in either direction. Both contacts still pushed with the original settings. The difference was in the turning moment. Readjusting the pair recovered 12 of 14 changed starts under the existing checks.

| Case | Original setting | After readjustment |
| --- | --- | --- |
| 7 unchanged controls | 7 balanced | 7 balanced |
| 7 negative pitch changes | 0 balanced | 7 balanced |
| 7 positive pitch changes | 0 balanced | 5 balanced |

A positive change asks the wall to push higher. The **110 kg** case could balance, but the smaller share fell to **2.09%**, below the 10% study margin. At **120 kg** the required height was **482.4 mm** above the centre of mass. The highest point the pair could reach even with a perfectly vertical orientation was **453.5 mm**. The required height also exceeded the model's separate 480 mm limit. Moving the pair along the wall normal cannot resolve either height constraint.

These are frozen poses. The model might move to a different balance during an ascent. This test does not predict a fall, prove a device unsafe or measure variation between real people.

## How to interpret the experiment

The [plan](../work/span-sensitivity-v1/protocol.json) was committed in `fe811fba`. We borrowed a ±25 mm sensitivity scale from an [earlier static comparison](contact-fixture-contract-2026-10-23.md). The external moment is the simulated wearer mass times gravity times this signed offset. The 66.743 kg equipment estimate is separate. We applied a pure couple and left the mass distribution, pose, normal force and other loads unchanged. This does not move a body segment or assign a centre of mass to a survey participant.

With force fixed, freezing the pair necessarily leaves the added couple uncompensated. The discriminating check is whether a new adjustment can recover the reference balance. The [same solver](contact-span.md) searches only over angle and wall-normal translation. For an independent bound, a pair of span L can place its combined force at most L/2 from its midpoint in height. With both shares at least 10%, that distance falls to 0.4 L. The 120 kg case exceeds even the first bound, independently of solver convergence.

## Decision

Keep this separate from the nominal climb result. Test how the moving model responds to a change in pitch demand before treating the held-pose result as a motion failure. Real contact positions and forces remain unmeasured.

[Recorded checks](../work/span-sensitivity-v1/summary.json) · [Source](../scripts/span_sensitivity.py) · Run `python -B -m unittest scripts.test_span_sensitivity` to regenerate and verify all 21 starts.
