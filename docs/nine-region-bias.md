# Could the moving contents cancel the model's side bias?

**No, under the current equal-share assumptions.** We allowed the stored contents on either side to move anywhere inside their half of the [teal region](nine-region.md). Even at peak storage the available mass is too small to cancel the estimated 65.8 kg mm first moment of the electronics. This is a conditional result about the drawing. No installed centre of mass has been measured.

[Results](../project/nine-region-bias.json) | [Calculation](../scripts/nine_region_bias.py) | [Independent checks](../scripts/test_nine_region_bias.py) | [Four returns](nine-region-motion.md)

## A deliberately generous limit

The [original first moment](nine-lateral.md) assumes the nine box centres represent their masses. We keep the wearer, active line and empty enclosures symmetric. For each new 10 m return, the stored mass on one side never exceeds half the combined peak. The two sides are reflections. Each extends from the centreline to 310.185 mm, including the outer faces of the cells.

The most favourable correction is bounded by half the peak mass times that width. This even permits concentrating the contents of one half at its farthest face and the other at the centreline. Any actual distribution under the same assumptions can only do as well or worse. Both time steps agree to the precision shown.

| Drawing and wearer | Peak stored pair | Maximum correction | Remaining first moment, at least |
| --- | ---: | ---: | ---: |
| Short, 60 kg | 376.90 g | 58.46 kg mm | 7.34 kg mm |
| Tall, 120 kg | 407.50 g | 63.20 kg mm | 2.60 kg mm |

The [fixed-pose test](nine-lateral-split.md) translates these residuals into a difference in vertical force if that reaction alone balances the bias. This is an algebraic requirement. It does not predict the actual force distribution. The two-dimensional return did not allow side motion. Unequal inventory, other offsets, movement of the body and the actual storage shape can all change the result.

Run `python -B -m scripts.nine_region_bias --output tmp/region-bias-repeat.json` with a new path. Run `python -B -m unittest scripts.test_nine_region_bias` to reproduce the independent checks.
