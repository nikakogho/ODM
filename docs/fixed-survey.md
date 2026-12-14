# Does a common block size change the survey result?

**No drawing changed its overall overlap result.** Both rear layouts cleared the drawn body and harness in both poses on all 5,428 records. Side blocks overlapped the body while standing and the harness on the right step in every record. The two poses therefore give no basis to choose between the rear layouts.

The columns show counts out of 5,428. Each arrow goes from the earlier size scaled with stature to the common block size. New and cleared count changes on the same record in the same pose, considering either body or harness overlap.

| Pose | Block motion | Body | Harness | Either | New | Cleared |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Standing | Rear, pelvis | 0 → 0 | 0 → 0 | 0 → 0 | 0 | 0 |
| Standing | Rear, torso | 0 → 0 | 0 → 0 | 0 → 0 | 0 | 0 |
| Standing | Sides | 5,428 → 5,428 | 5,427 → 5,424 | 5,428 → 5,428 | 0 | 0 |
| Right step | Rear, pelvis | 0 → 0 | 0 → 0 | 0 → 0 | 0 | 0 |
| Right step | Rear, torso | 0 → 0 | 0 → 0 | 0 → 0 | 0 | 0 |
| Right step | Sides | 0 → 0 | 5,428 → 5,428 | 5,428 → 5,428 | 0 | 0 |

Three standing side-block overlaps with the harness disappeared. All three still had a body overlap. These changes occurred in the group at or above the reference stature (2,733 records). The shorter group (2,695 records) had no changes. The [aggregate data](../project/fixed-survey.json) also include the union of the two poses per record. Each reporting group contains at least 30 records.

## What was held constant

The [paired survey](rig-profiles.md) retains body measurements from the same ANSUR II record within a person mass range of 60–120 kg. Each drawing uses the [closer shoulders](rig-coverage.md), standing and the same [right-step median](rig-poses.md). These are imposed poses. Neither the survey nor the motion recordings measure the blocks.

The viewer normalizes bodies by stature. The [comparison](../scripts/fixed_survey.js) changes the size argument from 1 to 1,728 divided by stature in millimetres. The reference is the middle profile. This holds each block’s dimensions constant relative to the original survey units. The existing centre placement rules and gap of 10 drawing units remain in place. Centre spacing can therefore change, and this comparison does not represent a rigid pair with fixed spacing.

The [intersection check](../desk/carried.js) counts a body or harness surface entering either block. Touching a face alone is excluded. No assessment of continuous movement, load or physical fit follows. In particular, the [earlier motion sample](carried-space.md) found rear pelvis conflicts outside this two-pose comparison. A clear block result also leaves any underlying harness crossings unresolved.

Run `python -B -m unittest scripts.test_fixed_survey` for offline checks. The [survey script](../scripts/fixed_survey.py) uses two Node workers and the pinned survey sources in memory. Run `python -B -m scripts.fixed_survey --output tmp/fixed-survey-repeat.json` with network access to reproduce the aggregates.
