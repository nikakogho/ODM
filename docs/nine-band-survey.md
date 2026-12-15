# Can these poses tell us which height a drawing needs?

**No. Each of the three existing heights cleared the storage check on all 128 survey drawings.** Choosing the nearest reference stature or selecting a height after seeing every outcome yields the same count. This short comparison does not tell us which setting to use over a full recording.

[Aggregate results](../project/nine-band-survey.json) | [Presets](../project/nine-band-adjust.json) | [Calculation](../scripts/nine_band_survey.py) | [Geometry](../scripts/nine_band_survey.js)

## Same setting across all 58 poses

| Height selection | Storage clear | Among earlier 108 |
| --- | ---: | ---: |
| Short reference for everyone | 128 | 108 |
| Middle reference for everyone | 128 | 108 |
| Tall reference for everyone | 128 | 108 |
| Nearest reference stature | 128 | 108 |
| Best available after testing | 128 | 108 |

The storage check required both boxes to clear the body, closed ends, primary harness and nine existing equipment volumes at both mesh resolutions. A possible whole-box containment also counted as a failure. We held every height fixed through standing, the step, 49 turns and seven recorded frames chosen because of the [earlier band crossings](nine-offset-guard.md). The new pair holds 1.501 L in total. Only the height changed between presets.

We applied the three pre-existing heights directly. The nearest rule compares stature in millimetres to the synthetic references 1,563, 1,728 and 1,879. Equal distances go to the shorter reference. It assigned 24, 77 and 27 drawings respectively. No outcome enters this rule. The best-available comparison looks at all results before selecting a single setting per drawing. It is a ceiling on this sample and cannot establish a donning procedure. Preset names refer to the original drawings. The vertical positions do not increase consistently with stature.

## What the earlier fit result contributes

The [108 earlier passes](nine-turn-joint.md) required the same drawing to clear 51 poses with the right hip change and pass the earlier standing checks over the wearer mass range under both equipment estimates. We retained their identities within the two original groups of 64. All 20 earlier misses remain excluded from this subset. The extra seven frames were checked separately for baseline harness and equipment crossings using the previous right hip rule. They added no conflicts. We did not rerun the standing checks with the moved mass.

The three [reference drawings](nine-fit-audit.md) are separate controls. None matches a survey drawing on all 13 dimensions. Repeating the larger 1.90 L control on those three reproduced all seven tall left thigh band crossings on both meshes. The seven frames informed the new presets, so they test recurrence of known failures. The 58 poses do not represent all recorded movement. No mass redistribution, new balance, population coverage, loaded motion or actual fit is established here.

## Repeat with the local survey and pose inputs

Use the [prior turn records](nine-turn-pair.md#reproduce) and fresh output paths. Intermediate survey drawing details stay local. The report contains aggregate counts and the three synthetic controls.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_band_survey --folder tmp/survey-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_band_survey --folder tmp/survey-repeat --turns tmp/turn-531 --output tmp/survey-repeat.json
python -B -m unittest scripts.test_nine_band_survey
```
