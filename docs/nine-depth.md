# Moving the carried equipment changes the starting stance

**On the short 60 kg drawing, moving the boxes back 10 mm removed the flat start.** The original position was 155 mm behind the torso reference. At 160 mm the required point of floor support was still 0.50 mm ahead of the heel. At 165 mm it was behind the heel.

[Dashboard](http://127.0.0.1:8765/#overview) | [Balance results](../project/nine-depth.json) | [Frame gaps](../project/nine-depth-frame.json) | [Effect of the heel drawing](nine-foot.md)

## One body, seven settings

The [13 earlier drawings](nine-shift.md) use seven different positions to make room for the body and harness. We applied each position to **one** short model, holding its feet and lower frame fixed. The 19.81 kg in the nine upper boxes moved together. The 30.51 kg equipment total stayed unchanged. This deliberately separates adjustment from body shape. A setting from a different drawing need not fit this one.

| Rear position | Margin at zero pull | Margin with tension | Smallest frame gap at the two loaded poses |
| ---: | ---: | ---: | ---: |
| 140 mm | +7.52 mm | +19.62 mm | 32.46 mm |
| 145 mm | +5.76 mm | +17.69 mm | 32.27 mm |
| 150 mm | +4.00 mm | +15.76 mm | 32.04 mm |
| 155 mm | +2.25 mm | +13.84 mm | 31.75 mm |
| 160 mm | +0.50 mm | +11.92 mm | 31.42 mm |
| 165 mm | −1.24 mm | +10.00 mm | 31.03 mm |
| 175 mm | −4.72 mm | +6.18 mm | 30.11 mm |

The two negative margins are failed entries. Giving the model the [initial tensioned pose](nine-stance.md) directly produced balance in all seven cases. The separate fully supported poses also balanced, with the less loaded row taking at least 40.4% of the wall reaction. Those checks do not demonstrate a way to get into position.

The [frame calculation](../scripts/nine_depth_frame.py) first reproduced the five earlier poses at 30 kg. We measured all 16 frame centreline segments against all nine boxes at the tensioned start and full support for each new setting. The smallest distance exceeded the earlier 10 mm comparison radius. These are endpoint checks. They leave the intervening motion, contact with the body and harness, and physical fit open. The [foot outline](nine-foot.md) is also synthetic.

The useful next comparison is a fixed setting versus a setting chosen while standing on additional body shapes. A larger spacing can clear a drawing and still cost standing balance.

## Reproduce

Use existing simulation dependencies and unused output paths. The frame calculation checks the committed depth results.

```shell
python -B -m scripts.nine_depth --output tmp/depth-repeat.json
python -B -m scripts.nine_depth_frame --output tmp/depth-frame-repeat.json
python -B -m unittest scripts.test_nine_depth
```
