# Bending the support cleared most of the arm crossings

**[Revised comparison](fixed-bends.md)**. The earlier replay below reset the support geometry between intervals. The wider waist-fixed check changed the ranking.

**Earlier results.** The earlier [rear layout](rear-start.md) moved the pull back and failed startup. Here we moved just the bend between the belt and each pull point. The most promising drawing had 22 and 31 flagged scenes. None of the 12 options cleared the whole comparison.

[Compare on the dashboard](http://127.0.0.1:8765/#overview) | [Results for all twelve options](../project/bent-support.json) | [Corrected line ends](endpoint-review.md)

## Which part still crosses the arms?

Each side runs from the rear quarter of the virtual belt through a bend to the elevated point. The line from there stays fixed relative to the previous comparison in every scene. We moved the bend relative to the original lower outer point in the waist drawing. Each route stays the same on both sides throughout the replay.

| Bend in the virtual drawing | 60 kg start, out of 15,175 scenes | 120 kg start, out of 15,913 scenes |
|---|---:|---:|
| Original lower point | 10,740 | 11,176 |
| Back 20 cm | 401 | 437 |
| Back 30 cm | 101 | 131 |
| Back 30 cm, up 15 cm | 43 | 56 |
| Back 30 cm, up 30 cm | **22** | **31** |
| Same, also 12 cm farther out | 138 | 153 |

We tested all combinations of the two rear distances, three heights and two outward offsets. The numbers are virtual comparisons only. The lowest count occurred at the edge of the grid. Widening at that point moved the problem back to the first segment. No option lost any previously matched scenes. Even if the bend could change between frames, 6 and 11 scenes respectively had no clear option.

In the best comparison, every remaining crossing involved the second segment and an upper arm. One scene at each mass also flagged a forearm. Neither the first segment nor the free line had a recorded crossing. The flags affected 8 and 9 of the 13 shapes but came from just 3 and 4 distinct recorded frames. **No flagged scene was flagged by all three shoulder models.** A fixed set of 16 poses by itself missed the problem entirely in its retained drawings.

## What we still need to know

Check the flagged frames against the measured arm markers and the estimated shoulder positions. Look for the space available around the second segment and for missed contacts between samples. Do this before selecting another path from a wider search.

This is the same filtered [movement sample](waist-route.md) from one performer. The lines have zero thickness. The comparison holds the 30 cm rise and zero rearward pull offset from the successful startup calculation. It preserves the drawn geometry and does not replay the simulated settling motion. The support itself has no stiffness, weight or volume in this model. We cannot infer real balance, fit, cost or safety. The existing 40 kg equipment allowance is hypothetical.

With the earlier local traces and movement dependencies, run `python -B -m scripts.bent_support --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/new-bends.json`. Check the published results with `python -B -m unittest scripts.test_bent_support` and the geometry with `node scripts/test_bent_support.js`.
