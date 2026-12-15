# Do any of the five locations clear both checks?

**No.** Every placement overlaps the body, harness or other equipment in at least one sampled pose on each of the three drawings. The side and front placements clear the unloaded balance calculation across 60–120 kg. Both rear placements also lose balance on the short drawing at 60 kg. None of these five warrants a loaded replay.

[Pose study](nine-place.md) | [Side control](nine-reserve-moment.md) | [Saved comparison](../project/nine-placebalance.json) | [Calculation](../scripts/nine_placebalance.py) | [Tests](../scripts/test_nine_placebalance.py)

## The same location has to pass both checks

Each row holds one placement fixed. Pose counts are the range across the short, middle and tall drawings, counting a pose once if either mesh shows an overlap. The last column is the first 0.1 kg grid point from which the **static** check holds continuously through 120 kg across all drawings, frame references and both gear estimates.

| Placement | Poses with overlap out of 51 | Drawings balanced at 60–120 kg | Short 60 kg heel margin, larger gear estimate | Static threshold |
| --- | ---: | ---: | ---: | ---: |
| Sides | 44–46 | 3/3 | 2.275 mm | 60.0 kg |
| Front compact | 32–35 | 3/3 | 12.376 mm | 60.0 kg |
| Front wide | 36–37 | 3/3 | 10.760 mm | 60.0 kg |
| Rear compact | 43 | 2/3 | −6.265 mm | 78.3 kg |
| Rear wide | 43 | 2/3 | −4.649 mm | 73.3 kg |

Heel margins use the smallest value over nine frame references. Both rear variants also fail on the short drawing with nominal gear at 60 kg. Their thresholds with that estimate alone are 68.4 and 64.2 kg respectively. The middle drawing retains only 0.138 mm on the rear compact comparison with the larger gear estimate at 60 kg.

## What the calculation establishes

The original 4.10 kg line total stays in the lower segment. We moved 3.6573 kg to the indicated centre or midpoint and kept the remaining 0.4427 kg at its earlier centre. We used the same LBD layout, 10 mm shift, 30.5115 and 31.5600 kg gear estimates, and spine-to-hinge registration as the side control. All 162 side margins reproduced. The saved comparison includes 60, 90 and 120 kg values for inspection.

The continuous result uses the [heel residual concavity proof](nine-donning.md). The relocated first moment adds a constant for each fixed placement, leaving the slope in wearer mass unchanged. The calculation rechecks the pitch bracket, norm, slope and boundary limits at the two endpoint masses. The bracket and norm ensure a unique pitch root. Concavity of the heel residual guarantees clearance between passing masses. We locate the first passing grid point through 120 kg by bisection.

The front placements can make the lower first moment positive. The pitch residual at zero is negative, so its decreasing curve crosses zero at a negative angle. The upper first moment is therefore negative. It suffices to check that the lower moment alone stays below total mass times the front reach. Both sides of this inequality are affine in wearer mass, so the endpoint checks cover the full interval. The numerical guard on heel clearance remains 0.00000001 mm.

The interval result applies only to zero line pull on these three synthetic drawings. Poses are discrete. The comparison tests overlaps involving the added volume and does not establish clearance of unrelated parts. It gives no loaded motion, physical fit or human-use result.

## Recheck

From the repository root with Node and the contact environment available, use a fresh filename.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_placebalance --output tmp/placebalance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_placebalance
```
