# Which harness conflicts matter most?

**Test the right hip panel near the middle of its outer column in the final turn sample.** Six drawings showed this crossing on the original meshes. Four of them had no other harness conflict. The panel is the strongest single candidate, but no one pair explains a majority of the 16 missed drawings. A finer check found one more drawing that the original screen missed.

[Aggregate results](../project/nine-fit-misses.json) | [Attribution](../scripts/nine_fit_misses.py) | [Adjustment comparison](nine-donning.md)

## Where the drawings failed

We kept both groups of 64 virtual bodies and all 27 poses. Every missed drawing showed a conflict in at least one of the 25 scheduled left-turn samples. Two also had conflicts standing. None failed in the right step. The original 28 and 56 meshes flagged 13 and 16 drawings respectively. Together they yielded 50 distinct named conflicts across 40 drawing and pose combinations. The last turn sample alone flagged eight drawings. The samples do not establish a continuous path.

| Crossing | First group | Second group | Sole conflict type across both groups |
| --- | ---: | ---: | ---: |
| Right hip panel and right thigh | 5 | 1 | 4 |
| Waist and forearm | 3 | 2 | 1 |
| Left hip panel and forearm, hand or thumb | 2 | 2 | 0 |
| Waist and thigh | 2 | 2 | 1 |
| Chest and arm | 0 | 3 | 3 |
| Thigh band against the opposite thigh or band | 2 | 0 | 1 |
| Waist and trunk | 0 | 1 | 1 |

Five drawings had more than one conflict type. Three combined the waist against the thigh, waist against the forearm and left hip panel against the hand or arm. One combined the two arm-related types with the right hip panel crossing. One had both that right hip crossing and a thigh band conflict. A drawing must clear every type to count as recovered.

## Which shapes were affected?

The drawing engine scales stature to 640 units. We split each dimension at its first-group median and reused that cut for the second group. For thigh circumference relative to stature, 9 of 32 above the cut failed in the first group, compared with 0 of 32 at or below. The next group recorded 6 of 25 versus 1 of 39. All six right hip crossings were above the first-group medians for both scaled thigh circumference and hip depth. They were all at or below the scaled shoulder-height median too. These are exploratory associations among correlated dimensions. They cannot isolate a cause or predict an individual's fit. Wearer and equipment weights play no part in this particular surface check.

## Why refine only the right thigh?

The six panel crossings all came from the last scheduled left-turn pose. We held the panel fixed and varied the number of points around the right thigh. The two panel sources yielded identical crossed cells. The same middle cell, strip 4 and column 3 counting from zero on an eight-by-four panel, appeared on every affected drawing. One also touched strip 5 of the same column.

| Thigh resolution | First | Second | Combined |
| ---: | ---: | ---: | ---: |
| 28 | 3 | 0 | 3 |
| 56 | 5 | 1 | 6 |
| 112 | 6 | 1 | 7 |
| 224 | 6 | 1 | 7 |

The last two resolutions flagged exactly the same drawings. One was absent from the original set of 16 harness misses. Retain that case as a control for any contour change. These two extra checks cover just this pair in this pose. The prior count of 112 drawings clearing the geometry screen applies only to its original meshes. No claim about physical fit, load or motion follows.

## Reproduce

The default command replays the previous geometry worker on the pinned survey sample and checks a digest of all its flags before the added panel comparison. A local cache can replace the full replay only if the sample digest, source hashes and complete flag digest match. No individual survey rows are published.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_fit_misses --output tmp/misses-repeat.json
python -B -m unittest scripts.test_nine_fit_misses
```
