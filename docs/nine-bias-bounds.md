# Can the equipment bias point either way?

**Yes. Keep the centred, nominal and reflected controls.** The drawn centres give a lateral first moment of +65.8 kg mm. With the same masses and the same boxes, the two electronics mass centres alone allow a range of −34.2 to +165.8 kg mm. The direction is unknown. Reversing the nominal sign to −65.8 is a separate symmetry check, outside that two-box interval.

[Results](../project/nine-bias-bounds.json) · [Calculation](../scripts/nine_bias_bounds.py) · [Independent corner checks](../scripts/test_nine_bias_bounds.py) · [Moving controls](nine-region-motion.md)

## How much uncertainty erases the sign?

The [controller and other electronics](nine-lateral.md) have nominal masses of 0.80 and 1.20 kg at −164.5 and +164.5 mm. Each drawn box is 100 mm wide. With fixed masses, shifting the two centres by signed distances a and b in millimetres changes the moment by 0.80a + 1.20b kg mm. Neither can cancel the nominal moment alone inside its box. Together they can, if each shifts 32.90 mm toward negative x. Alternatively, at fixed centres, reallocating 0.20 kg from the heavier to the lighter allowance would equalize the pair. Actual masses and offsets are unmeasured.

The table gives the smallest equal displacement limit **in mm per centre** that allows zero. A greater limit permits reversal when the boxes have room. For each group we vary only the indicated centres. We retain the same nominal masses, symmetric wearer and symmetric empty enclosures.

| Uncertain centres | Half-width, mm | Symmetric contents | Short, best-case contents | Tall, best-case contents |
| --- | ---: | ---: | ---: | ---: |
| Controller | 50 | 82.25 exceeds box | 9.18 | 3.25 |
| Other electronics | 50 | 54.83 exceeds box | 6.12 | 2.17 |
| Both electronics | 50 | 32.90 | 3.67 | 1.30 |
| Battery | 38.1 | 45.33 exceeds box | 5.06 | 1.79 |
| One limiter | 55 | 26.53 | 2.96 | 1.05 |
| One drive | 60 | 46.34 | 5.17 | 1.83 |
| One brake | 75 | 15.37 | 1.72 | 0.61 |
| All nine independently | 38.1–75 | 3.32 | 0.37 | 0.13 |

For an offset limit t, each selected mass contributes at most its mass times the smaller of t and its box half-width. Independent offsets can all point the same way. Equal masses with mirror-related offsets cancel instead. The paired examples and both signs are in the archive.

The [stored-content bound](nine-region-bias.md) allows either sign up to 58.46 kg mm on the short model and 63.20 on the tall model. The last two columns credit the most favourable extreme, leaving 7.34 and 2.60 kg mm respectively. This is an optimistic limit over each entire trip. No evidence places the contents at that extreme during the suspended hold. Both solver steps agree at the precision shown.

## Could the rest of the gear dominate?

The [unassigned upper mass](nine-ledger.md) is about 0.20 kg. It would need a net offset of 334 mm on the short model or 324 mm on the tall one to cancel the nominal bias alone. If confined to the nine boxes' overall half-span of 214.5 mm, it contributes at most 42.3 or 43.6 kg mm. Its location is unknown. With the most favourable stored-content correction, those thresholds drop to 37.24 and 12.80 mm.

The lower allowances are already counted in the 28.16 kg total. Varying their net centres individually gives nominal cancellation thresholds near 18.9 mm for the frame, 31.2 mm for the harness, 70.8 mm for the empty enclosure pair and 82.3 mm for the rollers. These are algebraic sensitivities. They require breaking the original symmetry and say nothing about whether those offsets are achievable. No measured imbalance, loaded response or physical suitability follows from these intervals.

Run `python -B -m scripts.nine_bias_bounds --output tmp/bias-bounds-repeat.json` with a fresh path, then `python -B -m unittest scripts.test_nine_bias_bounds`.
