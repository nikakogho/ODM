# Five starts missed contact before reaching the final hold

**All six virtual cases reached the hold. Only one kept all four points loaded with enough force on both rows from the beginning.** At 120 kg with 30 kg of gear, both rows already carried enough load. The other five missed the original requirement during the first 165 ms. Preserve those failures when comparing designs.

[Dashboard](http://127.0.0.1:8765/#overview) | [Recorded traces and checks](../project/contact-entry.json) | [Source](../scripts/contact_entry.py)

## Why starting position matters

Earlier holds began after an active wall model had already balanced the body. This time we used the same four virtual contacts from the first instant of the four-second preparation. We kept the [shared adjustment](shared-depth.md) at both ends of the mass range and the [frozen prediction](midpoint.md) for 90 kg. No contact position changed during a run.

| Wearer | Gear | First wall force | Both rows meet the rule | Peak on one row | Weakest row in the last second |
| --- | --- | --- | --- | --- | --- |
| 60 kg | 30 kg | 74.25 ms | 162.75 ms | 278.5 N | 30.5% |
| 60 kg | 25 kg B | 75.25 ms | 164.25 ms | 280.9 N | 26.5% |
| 90 kg | 30 kg | 42 ms | 44.5 ms | 188.8 N | 35.9% |
| 90 kg | 25 kg B | 53.5 ms | 90 ms | 221.6 N | 30.8% |
| 120 kg | 30 kg | 0 ms | 0 ms | 80.5 N | 46.7% |
| 120 kg | 25 kg B | 0 ms | 7 ms | 90.5 N | 38.6% |

The first two time columns use accepted states. A row meets the rule when both points are loaded, the row carries at least 10% of the total wall force and the contact model is below saturation. We also checked intermediate solver stages. No case dropped below the rule again after the first accepted state meeting it.

The 60 and 90 kg cases began with both rows clear of the wall. At 60 kg with 25 kg of gear, the upper row was 15.32 mm clear. The 120 kg model with 25 kg of gear touched on its lower row only. The table uses the finest step. The largest accepted force on a row at that step was 280.9 N. The dashboard draws every 5 ms for the first half second. That sample interval can miss a short peak, so the reported peak uses every accepted state over four seconds.

## What the comparison leaves open

- The starting orientations come from the earlier reference model. Input adaptation resets the two body segments around the prescribed centre of mass with zero velocity and computes both initial line lengths for the load. The lines start attached and under tension. This is a reconstructed start. It does not model putting on the harness, taking weight from the ground or entering from arbitrary poses.
- The virtual frame uses half the original contact stiffness. Line attachment positions still vary slightly with wearer mass. We have no measured frame mass, compliance, physical adjustment limits or body fit. A simulated force is not a load rating.
- The active preparation previously used to obtain the balanced starts is absent from these four seconds. No floor or brace reacts. We changed no contact rule and kept the failed initial evaluations. A separate diagnostic checks contact throughout the final second plus final speed, rotation, acceleration and joint closure. All six passed this later check. This does not clear any failed start for ascent.
- At 1, 0.5 and 0.25 ms steps each run checks the accepted state and all four Runge-Kutta stages per step, then the final state. The 13 further initialization audit calls stay outside that count. The first qualifying times agreed within 1 ms. The force spike is more sensitive. At 60 kg with 25 kg of gear, the largest accepted row force rose from 260.4 to 270.7 to 280.9 N as the step shrank. Intermediate stage maxima were 282.7, 282.1 and 282.1 N. The accepted peak is not converged.

The [distance comparison](entry-distance.md) retained the failures above as controls. Changing the starting position and resetting the lines kept all four points in contact. The [fixed frame test](fixed-entry.md) then removed the mass-specific frame and attachment adjustments.

## Reproduce

Use the [midpoint inputs](midpoint.md#reproduce), the original endpoint trajectories and a fresh output path. Tests read the public results.

```sh
python -B -m scripts.contact_entry --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-contact-entry.json
python -B -m unittest scripts.test_contact_entry scripts.test_midpoint desk.test_server
```
