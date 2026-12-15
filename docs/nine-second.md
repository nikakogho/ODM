# Which boxes caught the harness in the second recording?

**Both layouts crossed the waist belt in the same 127 drawings. The bottom right box was involved every time. Changing the arrangement alone left this conflict in place.**

[Compare the highlighted boxes](http://127.0.0.1:8765/#overview) · [Paired counts and affected parts](../project/nine-second.json) · [First recording](nine-clip.md) · [Equipment assumptions](nine-boxes.md)

## What changed between samples?

The second recording has 4,298 instants. We excluded 116 with incomplete inputs. Each of the 4,182 remaining poses was replayed on 13 synthetic body shapes, giving 54,366 drawings for each arrangement. Each count below requires both ring meshes to flag the same drawing. A drawing counts once even when several parts cross.

| Selection | Instants | Drawings | Flat | Stack |
| --- | ---: | ---: | ---: | ---: |
| Every twelfth frame | 349 | 4,537 | 17 | 17 |
| Between samples | 3,833 | 49,829 | 110 | 110 |
| All complete frames | 4,182 | 54,366 | 127 | 127 |

The 127 drawings came from 73 instants and 12 of the 13 shapes. They formed 27 runs of consecutive frames on individual shapes. The longest lasted 42 frames. Checking every twelfth frame missed 12 entire runs. Incomplete frames break a run.

## Where did the boxes cross?

Both meshes found the same three pairs in each layout. The bottom right box crossed the belt in all 127 drawings and the right back panel in 17. The bottom left box also crossed the belt in ten. The boxes represent the two limiter estimates on Flat and the two brake estimates on Stack. We detected no equipment crossings with body surfaces. Independent issues between the harness and the body remain outside this count.

The upper mass subgroup drawing accounted for 73 of the 127 cases, one at every affected instant. This is a synthetic shape, and its dimensions differ from other shapes. It does not establish an effect of wearer mass.

The 28 and 56 point meshes change the sampling around the body and bands. The second recording has only one waist estimate. In the [first recording](nine-clip.md), changing the estimate removed 145 conflicts and introduced 11 others on the matched subset. Mesh agreement cannot resolve that uncertainty here.

## Controls and next decision

We checked 313 scheduled instants from the first clip and 349 from the second. The [previous scheduled results](nine-motion.md) reproduced exactly, including all 25 crossings by layout, body shape and surface counts. We kept the lower thigh position and the [upright adjustment](nine-boxes.md) fixed throughout. The baseline uses the shared chest edge and moves the boxes with the torso.

Keep the narrower Stack and the shallower Flat as alternatives. Next, compare a small upward shift with the same change in rear position on the earlier problem drawings. Check for new shoulder or body crossings. Freeze the candidate before repeating the full motion comparison. These recordings have already informed the design, so reusing them can test for regressions but cannot provide independent validation.

Both clips come from one performer. These unoccupied drawings cannot establish real fit, balance, loaded movement or safety. They omit the space needed by the frame, rollers and line, and the harness surfaces have no thickness.

## Reproduce

Use the simulation environment with Node, NumPy, ezc3d, network access to the pinned [recordings](rig-replay.md) and a fresh output path. The [driver](../scripts/nine_second.py) checks the sampling clock against the original raw frame indices. The [batch runner](../scripts/nine_batches.py) reuses validated local results and saves no poses. Only aggregates are published.

```sh
python -B -m scripts.nine_second --output tmp/nine-second-check.json
python -B -m unittest scripts.test_nine_second
```
