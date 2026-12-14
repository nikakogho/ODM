# Choosing a shoulder curve while standing

**Keep the longer curve as the main motion reference and the shorter one as a fit alternative.** Shortening the inward curve over the shoulder helped some builds around the head. Using it for everyone brought back arm crossings. The [side-by-side viewer](http://127.0.0.1:8765/#shoulders) illustrates both effects. Select Arms forward with wider arms, then Less head room.

## What changed

The [earlier curve](shoulder-map.md) shifted four rows on the front of each virtual strip. We kept its first shift and tested three alternatives for the next row. All subsequent rows returned to the original shape. The row widths, chest endpoints, panels, curved belt and equipment blocks stayed the same.

| Shape | Shoulder crossings in recorded drawings | With wider arms | Survey builds with head or neck crossings | Full drawings flagged in motion |
| --- | ---: | ---: | ---: | ---: |
| Original before the shift | 443 | 1,422 | 25 | 512 |
| Longer curve, four rows | 78 | 94 | 39 | 147 |
| First row only | 438 | 1,400 | 25 | 507 |
| Half shift in second row | 148 | 970 | 25 | 217 |
| Shorter curve, two rows | 141 | 901 | 25 | 210 |

The [motion comparison](../project/shoulder-front.json) uses 662 recorded poses on 13 builds. Counts use the original wrist estimate. The wider arm check expands the arm and forearm radii by 15%. With the wrist midpoint and original arm width, the longer curve had zero shoulder crossings and the shorter had 50. Both estimates are uncertain. Compared with the original shape, the shorter curve reduced shoulder crossings from 73 to zero in the first clip and from 370 to 141 in the second.

The [survey](../project/front-survey.json) checks 5,428 sets of paired body dimensions standing and raising the right knee. At both resolutions none of the three shorter changes added a new strip-to-body pair relative to the original. Among them the two-row option performed best in the recordings. The arm and head tests answer different questions. Their counts cannot be added.

### Whole drawing and finer grid

The [complete replay](../project/front-joint.json) shows what changed relative to the longer curve. The shorter version added 63 newly flagged drawings at the original resolution and cleared none. It added a strip-to-body pair in 88 drawings, including some with existing issues. The [whole survey](../project/front-coverage.json) went the other way, clearing 12 builds and flagging none newly, from 956 to 944. The [front panel exception](panel-exception.md) is separate from the shoulder change.

At 56 points around each body ring, the shorter curve brought the number of survey builds with head or neck crossings from 42 to 25. The full survey count fell from 960 to 946. In motion, shoulder crossings increased from 78 to 146 and full drawing flags increased from 151 to 219. We found no strip folds, intersections between strips, strip intersections with connecting panels or other primary bands, or equipment overlaps for any of the five curves in the two full comparisons.

## One selection per build

The [standing choice](../project/front-choice.json) tests an idealised adjustment. Use the shorter version only when the longer one intersects the model’s head or neck at standing and the shorter one clears both. Freeze that choice on the 28-point drawing. The model has exact access to all its surfaces. A person putting on the system would need a practical way to identify the setting.

- **14 of 5,428 builds switched.** Across standing and right step, the count of builds with any harness issue went from 956 to 944. On the finer grid the same choices took it from 960 to 948. Three additional builds would have switched if sized on the finer grid.
- **The choice traded head crossings for new arm and hand crossings.** Across the 16 grouped poses, 195 drawings lost their last harness issue. None gained a first issue. But there were 13 new left arm contacts, seven right arm contacts and four left thumb contacts with the strips. The totals agreed on both grids. Only changed builds needed rescoring. These are paired differences, not overall counts of issues.
- The head and neck follow the torso rigidly. Removing a head conflict therefore repeats through many poses by construction. The [recorded replay](choice-motion.md) scored arm crossings separately and uncovered a head and torso overlap in the mannequin.

The viewer’s head example is synthetic. For clarity it reduces the middle model’s shoulder width by 8% and back length by 13%. It is excluded from the studies. The full-body viewer still uses the longer curve. The model cannot establish physical fit, material behaviour or load support. It does not test a physical adjustment mechanism.

## Repeat

The recording checks use the [same local inputs](rig-replay.md). The survey scripts verify the [same public survey](rig-profiles.md) and publish aggregates only. Use fresh destinations. The scripts compare against the checked-in controls.

```text
node --test scripts/test_shoulder_front.js
python -B -m scripts.shoulder_front --output tmp/shoulder-front-repeat.json
python -B -m scripts.front_survey --output tmp/front-survey-repeat.json
python -B -m scripts.front_joint --output tmp/front-joint-repeat.json
python -B -m scripts.front_coverage --output tmp/front-coverage-repeat.json
python -B -m scripts.front_choice --output tmp/front-choice-repeat.json
```
