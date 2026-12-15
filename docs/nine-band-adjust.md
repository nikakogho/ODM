# Does adjustment recover usable space in the drawing?

**Allowing a different height on each of the three drawings increases the combined volume from 1.236 L to 1.501 L.** Allowing all three position coordinates to change gives no further gain on this grid. The new pair exceeds only the lowest of three catalogue estimates for the short trip. Change in drawing volume alone cannot establish that the contents will pack, that someone can select the right position when putting it on, or that it will clear new movements.

[Stored result](../project/nine-band-adjust.json) · [Solver](../scripts/nine_band_adjust.py) · [Independent checks](../scripts/test_nine_band_adjust.py) · [Shared control](nine-band-pair.md)

## Same size, different position

Keep the left and right boxes mirrored across the pelvis. Both boxes have the same dimensions across the three drawings. Each drawing must keep its chosen position for all 741 poses, including the seven [earlier thigh-band crossings](nine-offset-guard.md). The checks exclude whole cells touched by the harness, body or other equipment, plus uncertain body interiors.

| Allowed differences between drawings | Combined cells | Combined litres | Earlier 10 m projections within volume |
| --- | ---: | ---: | ---: |
| None | 504 | 1.236 | 0 of 3 |
| Height only | 612 | 1.501 | 1 of 3 |
| Any position | 612 | 1.501 | 1 of 3 |

The heights do not follow a simple order by stature. From lowest to highest the selected positions belong to the tall, short and middle drawings. They were selected with advance knowledge of the recorded movements. The [larger survey](nine-band-survey.md) checks how well choices carry over to other body shapes. Wearer mass is not an input to the geometry search.

The per-side space of about 751 mL is below both of the [smaller catalogue projections](nine-small-catalogue.md) for the same 10 m comparison. The earlier [capacity comparisons](nine-stock-scope.md) use the covered portions of the simulated trips and leave missing data in the stopped returns. Neither the 10 m total nor any catalogue ratio is a validated requirement.

## Check the search

A bit marks an available starting cell only if it and its reflected partner are both open. Intersecting these bits with shifted copies finds starts that remain open across each successive dimension. Boundary masks stop runs wrapping into the next row or layer. For a fixed setting all drawings need the same starting cell. The height comparison allows each drawing to choose any vertical start while sharing the other two coordinates. The final case only requires one available start per drawing for the same box dimensions.

The independent test checks small grids by enumeration and verifies that the tall drawing alone limits a mirrored pair to 612 cells. Moving a boundary inside a cell, changing orientation or allowing a different size could change this comparison. The [full movement replay](nine-band-replay.md) checks the selected volumes directly.

Run `python -B -m scripts.nine_band_adjust --output tmp/adjust-repeat.json` with a fresh path. Verify with `python -B -m unittest scripts.test_nine_band_adjust`.
