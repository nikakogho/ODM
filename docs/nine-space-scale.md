# Can a smaller volume rescue the first five placements?

**No tested size cleared the 51 poses.** A smaller supply left less line to store in the model, but even the smallest volume still interfered in 31 or more poses on each drawing and placement. A spot that looked clear while standing was a poor predictor of movement.

[Calculation](../scripts/nine_space_scale.py) | [Recorded counts](../project/nine-space-scale.json) | [Placements](nine-place.md) | [Catalogue assumptions](nine-packspace.md)

## What changed

We kept the closest face fixed and scaled all three dimensions of each envelope in proportion. Each larger envelope contains the smaller one. At each step we checked every affected part and pose from the preceding comparison. No earlier contact disappeared. The 4.239 L control reproduced the original geometry and contact summaries, including each contact label. The 15 L front cases match the independent [comparison of moving frames](nine-follow.md).

| Assumption | Litres | Lowest to highest affected pose count out of 51 | Affected across 765 checks |
| --- | ---: | ---: | ---: |
| 40 m, nominal cylinders | 3.288 | 31–40 | 546 |
| 45.72 m, nominal cylinders | 3.832 | 32–45 | 585 |
| 50 m, nominal cylinders | 4.239 | 32–46 | 601 |
| BUCKET 30 ratio | 11.635 | 36–51 | 684 |
| BUCKET 15 ratio | 14.867 | 37–51 | 701 |
| Fixed comparison | 15.000 | 37–51 | 701 |
| CMC 430205 ratio | 17.019 | 37–51 | 704 |

Each row covers three drawings, five placements and 51 sampled poses. We counted a pose once per drawing and placement if either mesh detected a crossing. The two front placements cleared standing on every drawing at every size. The three other placements failed standing on every drawing throughout. These are overlapping comparisons of the same drawings. They cannot estimate frequencies among people.

The smaller cases change only the space set aside in the geometry test. They use the [short model's length range](nine-volume.md) as a shared comparison. Actual installed volume, required inventory, mass distribution, loaded motion and physical fit are unknown. The catalogue ratios are sensitivity cases and imply no recommendation to buy or use any of the displayed examples.

## Reproduce

```shell
python -B -m scripts.nine_space_scale --output tmp/space-scale-repeat.json
python -B -m unittest scripts.test_nine_space_scale
```
