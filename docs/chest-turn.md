# What still crossed during a step or turn?

**The shared chest edge cleared the upper panels’ chest crossings on 64 survey drawings. Other parts still crossed the body.** With the mannequin’s thighs apart on both meshes, 90 turn samples had problems on both. In 45 of those, the right thigh band crossed the pelvis.

[Dashboard](http://127.0.0.1:8765/#overview) · [Aggregate results](../project/chest-turn.json) · [Earlier entry study](chest-entry.md)

## What changed with the chest join?

We compared the overlapping upper panels against the Direct edge-to-edge join on the same resampled chest band. The belt, thigh bands, lower panels and body stayed fixed between alternatives. The [standing rule](hip-origin.md) moved the thigh bands to the lower of two positions on two of the 64 drawings. We held that choice for a right step and 25 scheduled left-turn samples.

The table includes only poses where the mannequin’s thighs stayed apart on both meshes. A drawing counts once per pose even if it has several issues. We count panel crossings at the chest beyond the last row of triangles, using the [earlier convention](chest-rim.md). The other checks cover upper and lower panels against the belt, panel folds and mutual crossings, thigh band against thigh band, and panels and primary bands against the body.

| Movement | Ring points | Drawings | Chest, overlap → Direct | Any issue, overlap → Direct | Body crossings, either join |
| --- | ---: | ---: | ---: | ---: | ---: |
| Right step | 28 | 59 | 30 → 0 | 30 → 0 | 0 |
| Right step | 56 | 59 | 30 → 0 | 30 → 0 | 0 |
| Left turns | 28 | 1,428 | 1,119 → 0 | 1,146 → 90 | 85 |
| Left turns | 56 | 1,428 | 1,119 → 0 | 1,149 → 96 | 90 |

On both meshes, Direct cleared all counted issues in the same 1,053 turn samples. Of the samples still flagged on both meshes, 85 shared at least one named body crossing. On the 28-point mesh the remaining five had crossing thigh bands. The 90 samples came from 49 distinct body drawings. Changing the chest join neither introduced nor removed a named body crossing. No upper panel crossed the belt in this sample.

## What a small sample missed

We separately repeated the original right step on **all 5,428 drawings** with the earlier thigh position and the 28-point mesh. The overlap control reproduced the one drawing with front belt crossings and a right-front fold. Direct removed the fold, retained those belt crossings and added a right-front belt crossing on two other drawings. These exceptions keep the overlap control relevant. A [separate belt shape study](belt-front.md) investigated the three cases.

We also recovered the four [historical hip cases](turn-check.md) at the last scheduled turn sample. Those checks use the earlier examples and settings. They do not add four failures to this sample.

## Limits and next test

Of 64 steps, the mannequin thighs crossed on both meshes in two and disagreed in three. Of 1,600 turn samples, 163 had crossing thighs on both meshes and nine disagreed. The results retain all groups separately. The finer mesh changes ring sampling while preserving the panel grid. Agreement does not establish physical fit. The motion source covers one performer. This check excludes equipment, load transfer and motion between samples.

Next, hold the lower thigh-band position fixed through the same poses and check for both removed and newly introduced conflicts. A standing choice based on the bands crossing each other may miss a band crossing the pelvis in motion.

## Reproduce

The [driver](../scripts/chest_turn.py) checks the earlier controls before the [paired geometry screen](../scripts/chest_turn.js). Use Node and the simulation environment with the pinned survey and motion inputs, network access and a fresh output path. Only aggregates are saved.

```sh
python -B -m scripts.chest_turn --output tmp/check-chest-turn.json
python -B -m unittest scripts.test_chest_turn
node --test scripts/test_chest_turn.js
```
