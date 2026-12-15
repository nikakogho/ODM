# Adjusting the equipment cleared 493 intersections in the drawings

**With one fixed position, equipment crossed the body or harness on 26 of 64 virtual builds. Choosing the position once while standing cleared every equipment crossing in this sample.** The harness still had separate conflicts on 57 builds.

[Dashboard](http://127.0.0.1:8765/#overview) | [Aggregate results](../project/nine-depth-fit.json) | [Calculation](../scripts/nine_depth_fit.py) | [Balance comparison](nine-depth.md)

## What did the adjustment change?

We reused the [64 paired survey drawings](panel-pilot.md) from 5,428 eligible records in the 60–120 kg range. Each build appeared upright, stepping with the right leg and at 25 instants of the same left turn. The comparison used the direct chest join with the [standing thigh choice](chest-turn.md). We checked both surface meshes, including poses in which the mannequin's own thighs cross. A scene means one drawing at one pose. A crossing on either mesh counts once.

| Movement | Scenes | Equipment conflicts at 155 mm | Equipment conflicts after adjustment | Other harness conflicts |
| --- | ---: | ---: | ---: | ---: |
| Standing | 64 | 17 | 0 | 9 |
| Step | 64 | 8 | 0 | 1 |
| Turn | 1,600 | 468 | 0 | 170 |
| All | 1,728 | 493 | 0 | 180 |

Both meshes agreed on all 493 equipment flags and cleared them all after adjustment. The box dimensions stayed fixed. We used the [existing standing depth rule](nine-shift.md) for the flat arrangement. The resulting 11 different positions ranged from 135 to 195 mm and remained fixed through movement. There were no missing scenes.

A single total would hide the remaining problem. Of the 493 scenes with equipment crossings, 73 already had a harness conflict. Combining both kinds of issues reduced the count from 600 to 180 scenes, but only from 58 to 57 affected body drawings. The repeated turn samples do not represent independent wearers.

## What is still unknown?

The calculation chooses a virtual position from the full standing surface. We have no demonstrated way for a wearer to set that position when putting on the rig. The separate short 60 kg model [lost its flat start at two rearward settings](nine-depth.md). We cannot assign that result to the survey drawings. Their balance is untested. The next check pairs this adjustment with the [lower thigh position](nine-depth-lower.md).

## Reproduce

Use the earlier survey and motion inputs with the contact study dependencies and Node. The generator keeps individual records in memory and writes aggregate counts.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_fit --output tmp/depth-fit-repeat.json
python -B -m unittest scripts.test_nine_depth_fit
```
