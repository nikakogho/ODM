# Does reshaping the lower edge help?

**Use the hip-based version for the visual study.** Its waist surfaces missed the illustrated torso in all 5,428 drawings. Across the whole vest, 314 drawings still showed crossings. This includes 311 at the shoulders and 17 at the lower back pad, with 14 at both. Those parts stayed unchanged.

| Lower edge | Any torso contact | Waist contact | No detected contact |
| --- | ---: | ---: | ---: |
| Straight | 1,535 | 1,314 | 3,893 |
| Fixed flare | 669 | 392 | 4,759 |
| Hip-based flare | 314 | 0 | 5,114 |

The [paired results](../work/fit-flare-v1/summary.json) reproduce the [straight reference](fit-sweep.md) exactly. All 5,428 inputs were valid in every version, with no processing errors. The fixed flare eliminated all torso contact in 866 previously affected drawings. The hip-based version cleared another 355, for a total of 1,221 compared with straight. No previously clear drawing gained contact in any of the three comparisons. In 93 drawings the waist crossing disappeared relative to straight but another crossing remained.

## What changed

The [protocol](../work/fit-flare-v1/protocol.json) holds the torso, independent waist width and depth, shoulder pieces, back and front panels fixed. The [visual variant](../desk/fit-flare.js) widens the elliptical bands only below the waist. It inserts a ring at waist level where needed to preserve the upper outline. The upper binding lies entirely above that level.

At a slice 44 mm below the waist, the fixed version adds 5 mm to the horizontal radius of each band. The hip version adds 0.1797427363 times the positive difference between hip and waist widths. Both changes scale with distance below the waist. The hip coefficient comes from the [earlier section comparison](fit-profile.md) and equalises mean added ellipse area at that slice across the survey. It leaves the area change free to vary between drawings. It does not equalise volume, local gaps or material.

The drawing itself uses hip width to interpolate the torso. Hip depth and the shape between landmarks are synthetic. A better match to this surface cannot establish body clearance or a fitting method. The [surface test](../desk/fit-intersections.js) counts crossings, touches and coplanar overlaps against the torso group. It can miss fully enclosed parts and omits contact between vest pieces.

## Checking the result

The [coordinator](../scripts/fit_flare.py) verifies the earlier sources, survey hashes and grid. Six [workers](../scripts/fit_flare.js) share the torso and unchanged surfaces within each three-way comparison. Each worker returns counts only. The [worker tests](../scripts/test_fit_flare.js) compare this shortcut against three separate full checks on synthetic forms. The [aggregate tests](../scripts/test_fit_flare.py) verify the original counts, paired totals and decision rule.

The first two commands run offline. The third fetches the pinned survey into memory and requires a fresh output path.

```powershell
node --test scripts/test_fit_flare.js
python -B -m unittest scripts.test_fit_flare
python -B -m scripts.fit_flare --output tmp/fit-flare-check.json
```
