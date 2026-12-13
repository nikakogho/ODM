# What changes when the carrier rolls?

**The closest simulated side path moves from 9.775 to 5.630 mm from a support line.** Of 1,728 displaced cases, 96 fall below the historical 10 mm gap even at zero thickness. The matched centred comparison has 32 such cases. All 96 come from the 5 kg equipment example. No zero-thickness segments intersect.

The 40 kg example gives a different warning. Its smallest separation changes from 33.589 to 26.789 mm. With a hypothetical 20 mm combined radius, 40 of 216 displaced cases fall below the 10 mm residual gap, compared with zero matched centred cases. The largest loss in any one comparison is 9.762 mm, also at 40 kg, but in a different pose.

## Matched comparison

The [local viewer](http://127.0.0.1:8765/#evidence) shows one off-centre example for each of the 72 combinations of equipment mass, anchor height and rise. Each cell selects the smallest side path distance among its off-centre cases, keeping the first within numerical tolerance for ties. The wall point button uses that same case. Switch to Centred to see the matched scene. The viewer uses the [first sliding model](contact-relative.md). The [reversed contact study](contact-face.md) stays separate.

Each displaced case is paired with the same equipment mass and original pose index at zero offset. Each of 432 centred cases therefore appears four times in the comparison, once per surrogate centre-of-mass offset (−25, −10, +10, +25 mm). The [72 centred viewer scenes](contact-clearance.md) remain a separate dataset. These counts describe cases, including repeated and reflected geometry.

| Combined radius | Displaced touch or overlap | Centred below 10 mm | Displaced below 10 mm | Newly below |
| ---: | ---: | ---: | ---: | ---: |
| 0 mm | 0 | 32 | 96 | 64 |
| 5 mm | 0 | 96 | 130 | 34 |
| 10 mm | 96 | 248 | 448 | 200 |
| 20 mm | 448 | 696 | 788 | 92 |

Each column of counts has denominator 1,728. No centred shortfall cleared its threshold after displacement. Residual gap equals centreline distance minus the sum of the hypothetical radii. Zero counts as touching. Exactly 10 mm meets the historical comparison. Checking only the ideal wall points misses every shortfall because their minimum distance is 348.845 mm.

## Scope and checks

The [calculation](../scripts/relative_clearance.py) checks the input hashes from the [relative-motion results](../work/contact-relative-v1/summary.json) and [earlier clearance results](../work/contact-clearance-v1/summary.json). The relative-motion summary stores aggregate results, so the script repeats its original solve on the same grid and branch. All cases retained their feasible static solutions. There was no new pose or layout search.

For each case the solver supplies the displaced eyes and wall points. The anchors stay fixed. The hypothetical straight paths follow the carrier's X and Y coordinates, with the same finite Z extent from −0.65 m to the wall at zero regardless of equipment mass distribution. Each of two finite lines is compared with all four points and four paths. An independent projection checks that every nearest path distance is attained inside the finite Z interval.

The [saved summary](../work/relative-clearance-v1/summary.json) includes the closest case and the largest paired loss. The closest example uses pose index 46 and a −25 mm offset. Its nearest path is on the lower row. Reflection swaps sides and preserves the distance. All 432 centred replays reproduced the archived coordinates, minima and threshold counts. The largest centred and reflected errors were each below 3 × 10⁻¹⁶ m.

**Keep the displaced cases in future virtual comparisons.** Static force balance alone does not establish physical clearance. Actual side surfaces, compliance, motion between poses and body geometry remain unknown.

Run from the repository root with NumPy and SciPy installed. The replay requires a fresh output filename. The [tests](../scripts/test_relative_clearance.py) check the carrier transform, fixed Z extent, finite projection, threshold equality, matched counts, reflection and receipt replay.

```powershell
python -B -m scripts.relative_clearance --output relative-clearance-check.tmp
python -B -m unittest scripts.test_relative_clearance
```
