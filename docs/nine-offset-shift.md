# Does the 1.90 L side pair preserve the 10 m return model?

**The mass properties change.** At the 22 second reading the lower centre moves 0.630 mm rearward and the combined centre moves 0.313 mm rearward under the uniform-load assumption. These are centre-of-mass shifts. They cannot be subtracted from the [foot's wall-contact margin](nine-stock-return.md). No return with these shifted properties has been simulated here.

[Pair and crossing checks](../project/nine-lower-offset.json) | [Mass snapshots](../project/nine-offset-shift.json) | [Calculation](../scripts/nine_offset_shift.py) | [Independent checks](../scripts/test_nine_offset_shift.py)

## What moves

Only the stored part of the [10 m inventory](nine-lower-shift.md) moves in this comparison. We split its mass equally and uniformly across two virtual 0.95 L envelopes. The deployed portion stays at the original mass point. Together they still contribute 0.82 kg once. The tall 120 kg case retains 27.2315 kg of equipment and 73.2168 kg in the lower segment including the wearer's share.

The two centres reconstructed from the [pelvis-fixed map](nine-lower-map.md) are at opposite lateral offsets of 262.983 mm. Their common centre in the standing drawing is 280.478 mm below and 159.867 mm behind the hinge. Compared with the original line point this is 13.486 mm higher and 141.606 mm farther back. We used the unrounded mass point from the archived lower model. Shrinking the guarded volumes about their own centres does not move that midpoint.

## Three snapshots

The two time steps agree at the precision shown. Positive changes are upward and forward. Minimum and maximum refer to stored mass over the recorded trip. The total pitch inertia change includes the spread of the contents.

| Stored mass case | Stored kg | Height moment change, kg·m | Depth moment change, kg·m | Uniform spread, kg·m² | Total pitch inertia change, kg·m² |
| --- | ---: | ---: | ---: | ---: | ---: |
| Minimum | 0.32460 | +0.00438 | −0.04596 | 0.001212 | +0.007809 |
| Maximum | 0.40751 | +0.00550 | −0.05771 | 0.001522 | +0.009794 |
| At 22 s | 0.32550 | +0.00439 | −0.04609 | 0.001216 | +0.007830 |

At 22 seconds the point transfer adds 0.006615 kg·m² around the recentered lower pitch axis. Uniform spread adds another 0.001216 kg·m², taking the original 6.492968 to 6.500798 kg·m². Totals use the unrounded components. Spread is stored mass times the sum of squared half-height and squared half-depth divided by three. Lateral separation does not enter pitch inertia. Other axes remain untested.

The envelopes only define a sensitivity. Actual packing density and centre, the mass of any enclosure, transfer during motion and the distribution of deployed line remain unknown. No allowance for a new enclosure has been added.

## First virtual comparison

The [extra body check](../project/nine-lower-offset.json) found no crossings across 7,178 additional frames on three drawings. The [later harness and equipment check](nine-offset-guard.md) rejected this placement. The [return comparison](nine-offset-motion.md) below isolates the mass change.

Compare the existing tall 120 kg, 10 m return with one change. Freeze the stored mass at each time step's archived 22 second reading and transfer it to the uniform pair throughout that virtual run. Keep the segment-relative landmarks fixed to the same hinge, include the new pitch inertia, and preserve the original return criteria at both steps. This isolates a fixed change of mass distribution. It cannot establish how moving contents behave.

Run `python -B -m scripts.nine_offset_shift --output tmp/offset-shift-repeat.json` using a fresh path. Check with `python -B -m unittest scripts.test_nine_offset_shift`.
