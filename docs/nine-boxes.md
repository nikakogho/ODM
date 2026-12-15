# Where can the nine boxes sit?

**Choosing the rear position once while standing reduced crossings to one of 221 drawings in both layouts.** The same left turn still put the waist belt through a box. Keep both alternatives for recorded motion. The flat one sticks out less. The stack is narrower.

[Compare the drawings on the dashboard](http://127.0.0.1:8765/#budget) · [All counts and geometry](../project/nine-boxes.json) · [Which nine boxes?](box-audit.md)

## Two arrangements, one adjustment

We drew the nine rectangular estimates entirely behind the torso. The flat arrangement spreads them across three rows. The stack puts the limiter and electronics estimates behind the brakes and drives. Both have a 10 mm starting height above the torso reference and 3 mm nominal spacing between neighbouring boxes. These are drawing assumptions. Each dimension stays fixed in millimetres across the 13 synthetic shapes.

| Virtual arrangement | Width | Height | Depth | Box pairs crossing | Fixed position | Adjusted at standing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Flat | 429 mm | 418.4 mm | 80 mm | 0 of 36 | 55 of 221 | 1 of 221 |
| Stack | 303 mm | 352.2 mm | 137.9 mm | 0 of 36 | 71 of 221 | 1 of 221 |

The fixed position puts the nearest box faces 145 mm behind the torso origin on every drawing. This comes from the middle shape. The adjusted position uses the furthest rear vertex of the upright body and harness at 28 points per ring, adds 2 mm, then rounds up to a 5 mm increment. It ranges from 130 to 165 mm. Both arrangements use the same value for each shape, held fixed relative to the torso through all poses and on both meshes. The calculation uses the lower bands to choose this position. It is an idealised shape measurement. No physical adjustment method has been demonstrated.

## What failed?

We recovered all earlier [eleven-box results](light-balance.md), including the 12 affected shapes on both grids. That used the previous harness geometry. The new comparison uses the [shared chest edge](chest-turn.md) and compares the [standing thigh rule and lower setting](band-turn.md). The two thigh settings produced identical equipment crossings. Existing harness and body conflicts remain separate.

Each of 13 shapes appears standing and in 16 representative poses. A sample counts once if a box intersects the body or harness, even if multiple parts cross it. The affected samples matched on the 28 and 56 point meshes, though some individual surface pairs differed.

- With the fixed position, five shapes had conflicts. The body crossed boxes in 17 samples per layout. Every flagged sample also had a harness crossing.
- The standing adjustment removed 54 flagged samples for Flat and 70 for Stack. It added none. Both cleared all 13 standing drawings and all sampled body surfaces.
- On the upper mass subgroup drawing during the left turn, the waist belt still crossed the right limiter box in Flat and the right brake box in Stack. Both meshes showed this. These are synthetic subgroup medians. Wearer mass alone does not select a setting.

## What the extra depth costs

We put each box’s assigned mass at its geometric centre. The table measures the centre of those nine masses behind their common front plane. Electronics retain the old 0.8 and 1.2 kg split, so the symmetric shapes need not have equal left and right weights.

| Brake mass source | Nine boxes | Flat | Stack | Extra rear offset in Stack |
| --- | ---: | ---: | ---: | ---: |
| Catalogue | 19.30 kg | 32.07 mm | 53.07 mm | 20.99 mm |
| Seller | 24.30 kg | 31.12 mm | 47.79 mm | 16.67 mm |

This excludes 7.56 kg for the frame, rollers and line, plus the full-body harness of unknown mass. The seller case already exceeds the 30 kg simulation assumption before a harness. The [mass ledger](layout-split.md) keeps those estimates separate. The positions here do not establish balance, loaded movement, access to the equipment or a usable connection between parts.

## Next test

Use the [earlier missed shoulder crossings](pack-frames.md) as controls. Replay recorded motion with the same adjustment and no frame-by-frame tuning. Keep the sampled left-turn failure visible even if the recorded turns differ. These unoccupied checks detect surface crossings. Complete enclosure, motion between samples, material thickness and human fit remain open. They cannot authorise use.

## Reproduce

Run the [driver](../scripts/nine_boxes.py) and [geometry checks](../scripts/nine_boxes.js) offline with Python, Node and a fresh output path.

```sh
python -B -m scripts.nine_boxes --output tmp/nine-boxes-check.json
python -B -m unittest scripts.test_nine_boxes
node --test scripts/test_nine_boxes.js
```
