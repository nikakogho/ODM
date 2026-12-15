# Can we split the brakes between the torso and pelvis?

**The weight can balance, but the upper brake still overlaps the battery.** On the short virtual body, the recorded movements leave at most 38 mm from any surviving brake centre to the fixed battery rectangle. A 75 mm radius needs 75 mm. That rules out the current front arrangement wherever the lower brake goes.

[Dashboard](http://127.0.0.1:8765/#overview) | [Calculations](../project/nine-divide.json) | [Previous two-brake test](nine-pair.md)

## Where weight alone worked

Keep the battery in front, six boxes behind and 3.69 kg of other upper mass including the frame. Put one 3.5 kg brake estimate on each segment. The model assigns 19.49 kg of equipment above the joint and 10.51 kg below. The separate heavier listing already exceeds the 30 kg comparison before the harness.

Each row covers three virtual shapes crossed with 60, 90 and 120 kg wearers. The counts show how many cases reached static balance before the lower brake hit the wall. The last column shows common depths for the lower brake centre 100 mm below the joint, with the other upper mass centred. Values are rounded. The far boundary touches the wall.

| Upper centre height and extra forward shift in mm | Centred | Rearward | Forward | Common depth in model mm |
| --- | ---: | ---: | ---: | ---: |
| 340 and 0 | 9 | 7 | 9 | 203 to 433 |
| 353.4 and 0 | 9 | 7 | 9 | 202 to 433 |
| 340 and 30 | 9 | 9 | 9 | 156 to 434 |
| 353.4 and 30 | 9 | 9 | 9 | 154 to 434 |

The [balance calculation](../scripts/nine_divide.py) reproduced all 27 previous [two-lower-brake windows](nine-pelvis.md). It then recomputed the upper mass centre and searched 129 inclinations per case, refining the wall limit. The lines carry the vertical load, each wall row carries at least 10% of wall force and both soles remain at floor height. We checked 636 endpoint and height combinations after translating the lower frame to its new mass centre. The largest residual accelerations were below 3e-11 in m/s² and rad/s². This checks arithmetic in the model. It omits lateral balance and movement under load.

## Could the battery move?

The [clearance check](../scripts/nine_divide.js) allows the brake to move anywhere within the previous 303 by 418.4 mm front drawing, including positions outside the four balance samples. Each inner face can shift forward by up to 30 mm. Both solids are deeper than that, so their front views must clear each other. One placement must work across all movements.

| Battery assumption | Recorded movements alone | Also requiring the reflected movements |
| --- | --- | --- |
| Fixed upright in the original position | At most 38 mm, excluded | Already excluded |
| Any upright position | Upper bound 79.8 to 80.2 mm, open | At most 26.75 mm, excluded |
| Any sideways position | Upper bound 132.8 to 134.7 mm, open | No common battery position |

We repeated the [original and reflected checks](nine-pair.md) with two meshes and two waist estimates. All eight earlier separation bounds reproduced. The original data cover 7,910 moments from one person and 17 reference poses. Reflection is a synthetic challenge. It does not add another performer.

The screen removes regions where a surface point would penetrate the solid throughout the region. It then drops depth and takes the largest possible distance from the brake centre to the battery box over each pair of remaining strips. The cache only contains witnesses through 84.9 mm, while the moved battery can extend to 101.12 mm. Missing witnesses can enlarge the remaining space. A bound above 75 mm therefore leaves a question open. It provides no example of a clear position.

## Next decision

Both [all-rear layouts](nine-regression.md) cleared the recorded movements across 13 shapes but [failed static balance](nine-balance.md). Revisit the assumed line forces before searching more front positions. Test whether shifting where the two lines act in the virtual model can recover balance and whether that change conflicts with the earlier body geometry. Keep lower battery placement as another option. The split test did not establish any lower placement, transmission path, fit or safe use.

Run with the [existing replay inputs](nine-pair.md) and an unused output path.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_divide --output tmp/divide-repeat.json
python -B -m unittest scripts.test_nine_divide
node --test scripts/test_nine_divide.js
```
