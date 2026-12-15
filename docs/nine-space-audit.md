# Does the wall change the storage comparison?

**Both front blocks still conflict with the drawing in poses that stay on the wearer’s side of the wall.** This extra check keeps all 51 original poses in the [placement comparison](../project/nine-place.json). It asks how much overlap remains if the body’s joint stays at the initial position in the wall model.

| Drawing | Poses with body past wall | Poses within plane | Compact hits within plane | Wide hits within plane | Original compact / wide hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 27 | 24 | 9 | 11 | 35 / 37 |
| Tall | 40 | 11 | 6 | 6 | 32 / 36 |

The [calculation](../scripts/nine_space_audit.py) placed the wall about 470.44 mm forward of the joint. Standing cleared it. During the free-space turns, the furthest body vertices reached about 769 mm forward on the short drawing and 920 mm on the tall one. The tall drawing also extended the left foot and shin beyond the plane in some poses. We intersected the original conflict indices with the indices that kept every body vertex within the plane. Both meshes and both wearer weights gave the same counts. The replay does not prescribe these turns. The overlay cannot predict actual wall contacts.

## What else could a surface test miss?

The original body tubes have open ends. Closing both end rings on all 18 parts added no new body-hit poses for any of the five equal-volume placements on the three drawings. When no surface intersected a block, each individual body part was too small or too far away along at least one axis to contain that entire block. No block crossed a thigh, shin or foot surface. This check covers the sampled body meshes only. Harness surfaces still have no thickness.

The blocks use 4.2386 litres in total, scaled from 640 drawing units per stature. Their coordinates are relative to the spine origin at drawing height 57. In a separate check, we rotated those offsets with the lower segment from its flat angle and tested the box corners against the floor and wall. Across the short and tall 60 and 120 kg models, the nearest wall gap was 135.25 mm and the nearest floor gap was 847.58 mm. Each comparison used the tensioned stance and 201 static support samples with the previous mass distribution. The middle drawing has no plane result here. These samples cannot establish continuous clearance, loaded movement with storage, or physical fit.

## Reproduce

Use the contact study environment with the archived turn inputs. [Saved results](../project/nine-space-audit.json) include separate counts for each mesh and weight.

```shell
python -B -m scripts.nine_space_audit --output tmp/space-repeat.json
python -B -m unittest scripts.test_nine_space_audit
```
