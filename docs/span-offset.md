# Is the limitation specific to the two original positions?

**Yes in an ideal pressure model.** A single vertical shift of the two mathematical points admits a pressure split for every sampled pose, both changes in balance and the unchanged case. This requires independent control of the two forces. The existing contacts determine their forces from compression and speed. Moving the force positions alone leaves the original climb out of balance.

The [path check](span-bounds.md) ruled out reproducing the original motion under a positive change at 120 kg using the original positions. The new comparison keeps the two points' vertical separation at each frame and gives both the same vertical offset in world coordinates. It holds every other load, body pose, acceleration and total wall force fixed. It allows an arbitrary pressure split for every case and frame.

| What limits the ideal offset? | Observation |
| --- | --- |
| Lower end | 120 kg at 2.48 s, positive change |
| Upper end | 60 kg at 6.92 s, negative change |
| Unchanged pressure at the original balance | Zero offset only, outside the ideal interval |

The intersection runs from 0.09193 to 0.14906 m in the **abstract world coordinate model**. These are force application coordinates relative to the old ones. They do not specify dimensions, adjustment travel or a configuration for hardware.

## Derivation

Let F be total wall force, H the original upper force, g the vertical gap and M the added pitch moment. Relative to the original lower point, the needed height is (H × g + M) / F. For an offset d, the new upper share is (needed height − d) / g. Requiring that share to be between 10% and 90% gives an interval for d. The calculation also enforces per-point force and resultant height limits. Intersect all 11,091 intervals from the 3,697 frames and three histories.

With unchanged forces and no added moment, shifting both points changes the pitch moment by F × d. All recorded F are positive, so the only compatible shift is zero. This excludes a pure translation **with unchanged forces**. Recalibrating compression, allowing the body to move differently or changing the contact law would each change the question.

## Decision

Keep the interval as a comparison for future models. The ideal split silently assumes information and independent control the simulation does not provide. A fixed vertical shift in world coordinates also need not be a rigid shift on a rotating body. This arithmetic establishes neither dynamic stability nor a physical fit. The earlier [pressure and tilt observations](span-disturbance.md) remain diagnostic.

[Plan](../work/span-offset-v1/protocol.json) · [Results](../work/span-offset-v1/summary.json) · [Code](../scripts/span_offset.py) · [Tests](../scripts/test_span_offset.py). Run `python -B -m unittest scripts.test_span_offset` to reproduce the intersection and verify the two endpoints, midpoint and exclusions just beyond the interval using the independently logged resultant.
