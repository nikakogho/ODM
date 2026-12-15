# Getting into position is the unresolved part

**All six versions of the short 60 kg model could balance with the lines already pulling.** Two failed the normal starting calculation before it reached that point. The distinction matters because the [earlier climb replay](nine-expand.md) begins at rest with the lines already under tension.

[Results](../project/nine-preload.json) | [Source audit](nine-stance-review.md) | [Calculation](../scripts/nine_preload.py) | [All nine body drawings](nine-load.md)

## Two different questions

1. Can the existing algorithm find a starting pose? It finds the foot location at zero pull and then solves for the initial line tension. Four cases succeeded. In two, the required support was behind the heel and the solver found no angle in its one-degree search on the rear edge.
2. Can the model hold the first pose if we give it the foot position directly? We used the original control's flat foot position and the existing virtual line tension. This fixes the directions of the lines. The floor can now provide horizontal force. In the four cases that started normally, both methods agreed.

Distances show how far ahead of the virtual heel the floor must push. The second column of results includes a horizontal floor reaction of 9.50 N and no wall pressure. These values describe simulations only.

| Battery | Brake pair | Zero pull | Already under tension | Normal start |
| ---: | ---: | ---: | ---: | --- |
| 2.50 kg | 7.00 kg | +3.91 mm | +15.73 mm | Found |
| 2.50 kg | 8.46 kg | -0.60 mm | +10.58 mm | Stopped |
| 2.50 kg | 8.56 kg | -0.91 mm | +10.22 mm | Stopped |
| 1.45 kg | 7.00 kg | +7.04 mm | +19.33 mm | Found |
| 1.45 kg | 8.46 kg | +2.56 mm | +14.19 mm | Found |
| 1.45 kg | 8.56 kg | +2.25 mm | +13.84 mm | Found |

The body calculation checked both soles, gravity, joint motion and the horizontal floor reaction. An independent test summed moments about the heel. A balanced pose says nothing about how the model reaches it. Keep the two failures in the record. For a moving comparison, use the lighter pack estimate and an unchanged control that can both enter normally. Check the mass, centre and inertia passed to the moving model before comparing outcomes. The priced drive response and physical fit remain unknown.

## Reproduce

With the simulation dependencies and a fresh output path, run `python -B -m scripts.nine_preload --output tmp/preload-repeat.json` and `python -B -m unittest scripts.test_nine_preload`.
