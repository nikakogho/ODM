# Which harness changes could recover complete drawings?

**The right hip panel crossed the right thigh on nine independent drawings. At most three could pass all checks if that contact alone vanished.** Four had no other harness conflict. One of those four still failed storage or balance.

The two groups each contain 128 drawings. We kept the same trimmed storage region, corresponding floor balance calculation and 60 poses. The table counts distinct drawings.

| Result | Development | Independent |
| --- | ---: | ---: |
| Already passed all checks | 109 | 99 |
| Had at least one harness conflict | 12 | 23 |
| Had a conflict but passed storage and standing | 11 | 16 |
| Of those, exactly one contact label | 4 | 7 |
| Of those, two or more labels | 7 | 9 |

## What could one part change?

Each row gives an upper bound after requiring that storage and standing already pass. Left and right contacts from the same named group are pooled.

| Group | Development recoverable | Independent recoverable |
| --- | ---: | ---: |
| Chest | 3 | 0 |
| Hip panels | 0 | 3 |
| Thigh bands | 1 | 1 |
| Waist | 3 | 3 |
| Yokes | 0 | 1 |

The original group had three chest-only conflicts, all against the upper arms. Its three waist-only conflicts involved different body parts. We chose the chest group for a [single development comparison](nine-fit-change.md). Neither independent drawing with chest contact could pass from a chest change alone.

The independent group shows why contact frequency can mislead. Waist against the left thigh and waist against the left forearm each affected eight drawings, yet either change alone could recover at most one. Removing the right hip and thigh conflict could recover no development drawing because another contact remained.

## Counting failures once

A label identifies two intersecting parts, such as waist and left forearm. Across both meshes, both fine thigh probes and all 60 poses, repeated occurrences count once per drawing. The first named part defines a group. Left and right instances of that part are pooled. A thigh band contacting a hip panel is assigned to the first named part in that particular check.

- **Affected** counts drawings with that contact, even if other parts also conflict.
- **Isolated** counts drawings with no other label, or no other group when grouping parts.
- **Recoverable** restricts isolated drawings to those that already pass the fixed storage and standing tests. It assumes every named conflict disappears without adding another.

A group count answers what could happen if every related contact vanished. The data cannot show whether a single geometric change can do that. An upper bound on simulated drawings does not establish physical fit, adjustment, packing or behaviour under load.

## Reproduce

[Aggregate counts](../project/nine-contact-groups.json) | [Script](../scripts/nine_contact_groups.py) | [Offline tests](../scripts/test_nine_contact_groups.py)

Use the local inputs from the [development comparison](nine-region-joint.md), [updated floor check](nine-trim-stance.md) and [independent replay](nine-holdout-joint.md). The aggregate report contains no drawing-level rows. Keep all masks and paired files local.

```powershell
python -B -m unittest scripts.test_nine_contact_groups
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_contact_groups --turns tmp/turn-531 --survey tmp/band-survey --cache tmp/region-joint641 --ten tmp/trim-holdout649 --folder tmp/holdout-joint656 --paired tmp/holdout-complete655/paired.json --output tmp/contact-groups-repeat.json
```
