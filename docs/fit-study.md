# Can one adjustable size cover the range?

**Keep one adjustable size as the first hypothesis.** A second size helps mainly on the measurement used to divide the groups. We do not yet know which dimension limits adjustment or what a second size would cost. Neither option has demonstrated fit at donning.

Among 17 people measured at **70.0 kg**, waist circumference ranged from **775 to 1,000 mm** and back waist length from **400 to 488 mm**. A weight setting alone would miss this variation.

The [joint comparison](size-spans.md) tests the best possible two groups across waist, thigh and back together, then compares three groups and measurement uncertainty.

## What changes with two sizes?

Each cell gives the widest observed within-group span in millimetres, calculated as maximum minus minimum. These are differences in body measurements. They cannot directly specify equipment dimensions or adjustment travel.

| Body measurement | One group | Two groups by back waist length | Two groups by waist circumference |
| --- | ---: | ---: | ---: |
| Back waist length | 212 | 122 | 199 |
| Shoulder breadth between acromia | 178 | 161 | 178 |
| Chest circumference | 506 | 494 | 462 |
| Waist circumference | 670 | 653 | 465 |
| Hip breadth | 205 | 205 | 173 |

Grouping by back waist length narrows that span by 90 mm while leaving hip breadth unchanged. Grouping by waist circumference narrows the waist span by 205 mm while leaving shoulder breadth unchanged.

## What counts as an adjustable fit

The target is a wearer who can put the same kit on and adjust it without a technician or a custom rebuild. Treat self-adjustment and a single base as design hypotheses. Consider overlapping sizes if a second size resolves a specific limitation.

1. Compare each intact profile with each candidate's documented ranges for all five body measurements, using matching landmarks and units. Check that one size can meet the measurements together. Never assemble a passing result from parts of different sizes. Count a person once if two sizes cover them.
2. Keep three results separate. A measured incompatibility excludes the profile for that candidate. A missing bound, mismatched landmark or unknown interaction stays unresolved. Passing all recorded bounds establishes only a dimensional match. Report counts by reason and show the two mass endpoints separately.
3. Treat the experience of adjusting the fit as a separate question. Record whether a wearer could reach the adjustments, identify the setting, and reproduce it after removal without assistance. A model cannot answer those questions by itself. There are no such observations yet.

**Current result** · Coverage remains unknown. The [existing geometry](stage-09a.md) exposes two box frames. Back waist length is not the height of the torso box, shoulder breadth is not its outer width, and circumferences do not uniquely determine width and depth. Standing hip breadth alone cannot set the pelvis frame. Converting the ranges above into frame settings would introduce unsupported assumptions.

As a check on the evidence available from catalogues, the [Petzl AVAO International size table](https://www.petzl.com/int/en/professional/products/rope-access-harnesses/avao-international-version/AVAO-version-internationale_PRO_a2m680000004L5SAAU.html) lists waist belt, leg loops and stature across three sizes. It gives no corresponding ranges for back waist length, shoulder breadth, hip breadth or chest circumference. Waist landmark equivalence is also unverified. This example adds stature and leg measurements to the list of questions to check for a specific candidate. The five survey fields alone cannot screen every product. No selection or suitability claim follows.

## Sample and limits

The [US Army survey](https://www.army.mil/article-amp/188601/for_good_measure_natick_releases_raw_data_from_army_wide_anthropometric_survey) released 6,068 records. The [field definitions](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx) give measured mass in tenths of a kilogram. We used `weightkg` from 600 through 1,200 inclusive, ignoring self-reported pounds. Both files in the [pinned public mirror](https://github.com/senihberkay/US-Army-ANSUR-II/tree/da756f4cf2561eb049459232f5fe376f214f8c0a) passed file digest and count checks.

The 5,428 qualifying records form one unweighted stress sample. Only five were measured at exactly 60 kg and two at exactly 120 kg. This military sample cannot establish general population coverage. Extremes can come from different people. A range is sensitive to outliers, and no combinations of marginal extremes were treated as new profiles.

For each two-size hypothesis, the smaller group includes measurements through the 60th percentile and the larger group includes measurements from the 40th percentile, using nearest ranks and including ties. This illustrative overlap was chosen for comparison. The back waist length split shares 1,192 records (457–475 mm), and the waist circumference split shares 1,108 (893–950 mm). Membership follows the whole record. Overlap counts once in the sample total. No physical adjustment, donning, contact, or motion was tested.

## Reproduce

From the repository root with Python 3.10 or later, the [script](../scripts/fit_study.py) downloads the two pinned files into memory, verifies SHA-256 and emits only [aggregate results](../project/fit.json). The two unit tests run offline.

```powershell
python -B scripts/fit_study.py --output project/fit.json
python -B -m unittest scripts.test_fit_study
```
