# Could pressure alone preserve the same motion?

**At 120 kg the answer is no for the tested positive change.** In 49 samples the required push would have been above the upper contact, even if it could take all the pressure. The model's separate limit on the height of the combined force still allowed that height. This distinction points to a limit of the two assumed positions along this path.

| Assumption | First exclusion at 110 kg | First exclusion at 120 kg |
| --- | --- | --- |
| Each contact carries at least 10% | 2.04 s, 132 frames | 1.86 s, 423 frames |
| Either contact can unload fully | None | 2.26 s, 49 frames |
| Allow any height within the model limit | None | None |

No exclusion appeared for the other positive cases, the seven negative changes or any unchanged trajectory. Passing this calculation only leaves a possibility open. Even at 110 kg, where permitting full unloading removed the mathematical obstruction, the [moving simulation](span-disturbance.md) tilted.

## Why this differs from the starting pose

The [static study](span-sensitivity.md) applies the entire change at the start. This calculation increases it from 1.50 to 2.50 s as the nominal forces and positions are already changing. The full change would have exceeded the height limit at the 120 kg starting pose. It stays within that limit on this timed path.

For each recorded state keep the total normal force, other loads, pose and acceleration unchanged. To oppose an extra positive turning moment M, the top contact would need M divided by the vertical separation more force. The lower contact loses the same amount. The calculation grants arbitrary instantaneous redistribution and checks force caps and pressure shares. At 120 kg the largest shortfall even with full unloading is 3.60 N·m at 2.48 s.

The [predeclared comparison](../work/span-bounds-v1/protocol.json) uses all 3,697 nominal samples in the [replay](span-replay.md). The [calculation](../scripts/span_bounds.py) checks the two extremes of the permitted split. [Independent tests](../scripts/test_span_bounds.py) solve for both forces directly. The rounding allowance is 0.001 N·m. [Saved results](../work/span-bounds-v1/summary.json) include the first exclusion and worst deficit for each mass and sign.

This is a necessary condition for retaining a particular motion. It cannot rule out a different motion or predict what a physical device would do. A different contact layout would also change compression and dynamics. No material dimensions, fit or hardware follow from this test.

The [follow-up comparison](span-offset.md) finds a mathematical interval for both force positions if ideal pressure control is available. Moving the two forces without changing their magnitudes fails the original balance.
