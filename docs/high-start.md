# Both virtual wearer models settle with the higher pull points

**[Four of sixteen disturbed runs subsequently passed](high-response.md).** The virtual models at 60 and 120 kg both settled with the 45 cm pull points. The earlier 10 cm comparison also settled, then failed all sixteen [disturbed climbs](raised-response.md). Static balance alone cannot answer the moving question.

[Startup records](../project/high-start.json) | [Two support routes](end-routes.md) | [Earlier controls](rear-start.md)

| Wearer | Assumed gear | Settling step | Result at 4 seconds | Larger displacement of the two points from the reference |
|---|---:|---:|---|---:|
| 60 kg | 40 kg | 1 and 0.5 ms | Both passed | 0.095 mm |
| 120 kg | 40 kg | 1 and 0.5 ms | Both passed | 0.136 mm |

We reproduced the 30 cm controls exactly. For the 45 cm cases we moved the points along the lines to the [corrected ends](endpoint-review.md) in the original upright reference. We verified the coordinates against the drawing and checked the static force and moment. We then let the model settle with the new positions fixed to the lower segment. The simulator recomputed the starting tensions. Both wall contact loads remained positive at startup. Halving the step changed each starting wall load by less than 0.000001 N.

The model holds the hypothetical 16 kg lower and 24 kg upper gear distribution fixed. It does not add the long supports to mass or inertia. Both routes have the same points of force application, so the result cannot choose between them. It does not establish a usable harness, lateral stability, an occupied test or a real equipment weight.

With the [archived roll controls](roll-response.md), run `python -B -m scripts.high_start --original tmp/roll-cases-299 --output tmp/check-start.json`. The 0.25 ms source label refers to the earlier motion case. The settling steps are separate. Use `python -B -m unittest scripts.test_end_routes` to check the published summaries.
