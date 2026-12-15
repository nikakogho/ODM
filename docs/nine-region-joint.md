# Does the same drawing pass all three checks?

**89 of 128 drawings still pass when the pose sets match.** Both the storage and baseline geometry checks now cover the same 60 poses. The floor check remains separate. None of the newly checked poses eliminated another drawing. Among the 108 earlier joint passes, the fixed storage region still excludes 20.

| Check, in order | Further exclusions | Remaining |
| --- | ---: | ---: |
| Harness and existing equipment | 12 | 116 |
| Same storage region | 23 | 93 |
| Floor balance across the full wearer range | 4 | 89 |

The table counts each failed drawing only once. Considered independently, storage cleared 102 drawings and floor balance cleared 120. Of the 26 storage conflicts, three were on drawings already excluded by baseline geometry. This makes storage the largest remaining source of failures in this comparison.

## What was joined

Each drawing kept the same equipment plane and the right-hip variant. Both mesh resolutions had to clear each pose. We matched drawing identities locally and published only group totals.

- **Storage.** We retained the [ten-pose classifications](nine-region-interior.md) and checked [the remaining 50 poses](nine-region-complete.md) for the same 881 cells per side. The added right step and 49 turns had eight surface failures in the survey. Those eight were already excluded. Across the 128 survey drawings and three separate reference controls, the 70,042 flagged cell instances required 72,287 closed-tube queries. All were outside. All three controls cleared the added poses.
- **Harness and equipment.** We kept [the original 51 poses](nine-turn-pair.md), added [the seven thigh-band frames](nine-band-survey.md) and [frame 3817](nine-band-transfer.md), then ran the same baseline solver on frame 3818. The three additions flagged zero, four and two drawings respectively. These sets can overlap with one another and with existing failures.
- **Standing.** We repeated the [four frozen floor comparisons](nine-region-stance.md) for the 10 m model with 0.93 kg added. A drawing must pass all four comparisons across the full 60 to 120 kg wearer range. The original 108 were selected using the earlier balance assumptions. The larger group uses the current floor checks.

This is a comparison of survey drawings under a limited pose schedule taken from one performer plus synthetic controls. It leaves most retained motion frames untested on those drawings, as well as intervals between frames, packing, access, additional clearance, loaded motion and actual adjustment when putting the rig on. The counts cannot establish population coverage or authorise human use.

## Reproduce

[Aggregate report](../project/nine-region-joint.json) | [Comparison](../scripts/nine_region_joint.py) | [Tests](../scripts/test_nine_region_joint.py)

The tests use public records and synthetic checks. The replay uses the private mask batches, clips, survey, turn records and earlier baseline batches. Keep batches local and use fresh paths. The generation switch produces only the missing frame control and direct containment results.

```powershell
python -B -m unittest scripts.test_nine_region_joint
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_joint --folder tmp/region-complete640 --ten tmp/transfer-634 --turns tmp/turn-531 --survey tmp/band-survey --cache tmp/region-joint-repeat --generate --output tmp/region-joint-repeat.json
```
