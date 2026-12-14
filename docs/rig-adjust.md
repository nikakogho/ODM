# Does a custom standing reference help through a step?

**It removes the standing discrepancy by construction. Movement gives a mixed answer.** Across 208 matched drawings, replacing the shared reference with each body's own standing shape reduced the largest percentage error in 64 cases, increased it in 128 and left 16 unchanged. All ties are the example used as the shared reference. Keep both comparisons when judging movement.

## What changed

The [13 profiles](rig-profiles.md) each get a standing pose and the same [16 pooled poses](../project/rig-poses.json). Each case counts once. Only the target distances between mesh points change. The six continuous panels keep their end rows pinned to the same locations on the same posed drawing in all three comparisons.

- **Shared** uses the standing distances of the middle-height example throughout.
- **Thigh only** updates that example's thigh circumference relative to stature. Upper and pelvic proportions retain the shared values.
- **Individual** uses every panel distance from that profile's own standing drawing. It is an ideal mathematical reset, with no demonstrated adjustment mechanism.

Each reference stays fixed across poses. The model scales each body by its own stature, so this compares proportions. It cannot represent a single fixed-size physical object or measure adjustment travel.

## What the mesh shows

For each drawing, the error is the largest absolute percentage change from a reference edge length, including diagonals and pinned edges. Both shortening and lengthening count.

| Reference | Standing median | Moving median | Moving 95th percentile | Moving maximum | Drawings with a panel crossing the body |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared | 8.44% | 35.15% | 78.38% | 108.41% | 164 / 208 |
| Thigh only | 7.54% | 35.15% | 78.38% | 108.41% | 164 / 208 |
| Individual | 0% | 43.14% | 70.83% | 81.60% | 156 / 208 |

Changing only the thigh improved the overall peak in five moving cases. The lower panels' median peak fell from 10.03% to 9.84%. The upper panels stayed unchanged. The individual reference removed body crossings in 13 cases and introduced five new ones. No panel crossed the body at standing. The audit covers panel surfaces against the body, themselves and each other. It does not test intersections among body parts.

Changing the reference changes the denominator. Rechecking absolute edge differences in the model's normalized coordinates gave the same 64/128/16 counts. The median increased from 3.72 to 4.36 drawing units and the maximum fell from 11.47 to 8.92.

## Reliability and scope

The [comparison](../scripts/rig_adjust.js) uses the continuous layout, depth-to-width ratio 1.2, surface resolution 28 and 48 relaxation passes. Repeating with 96 passes preserved the paired error counts. Four shared-reference crossing flags changed, raising the count to 168. All 156 individual-reference crossings persisted. The shared peak error moved by up to 4.16 percentage points in one case. These differences limit the precision of the result.

The [aggregate results](../project/rig-adjust.json) describe synthetic poses drawn from two clips of one performer. They are separate static projections with no time integration. The errors cannot predict material response, ease of adjustment, contact pressure, fit or protection.

```powershell
node scripts/rig_adjust.js
node --test scripts/test_rig_adjust.js scripts/test_rig_audit.js
```
