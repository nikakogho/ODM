# Can a slower climb reduce overshoot?

**Use the 12 cm/s request for the next virtual comparison.** Peak rise fell by 9.93 to 14.41 mm across all twelve runs. The smallest gap below the 575 mm simulation limit grew from 0.78 to 15.19 mm. Every run finished within 11.74 seconds against a 14 second deadline.

[Compare the curves](http://127.0.0.1:8765/#overview) | [Original grid](fixed-ascent.md) | [Paired results](../project/slower-climb.json) | [Line inventory](line-inventory.md)

## What changed

The original request was 13.5 cm/s. The table uses the finer step and tracks the centre of mass relative to its prepared height. Completion includes the top hold. Peak and final rise both matter. The model aims for 500 mm and must finish within 10 mm of that target.

| Wearer | Assumed gear | Original peak (mm) | Slower peak (mm) | Slower finish (mm) | Time (s) | Extra time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 25 kg B | 574.18 | 559.79 | 494.17 | 11.740 | 0.085 |
| 90 kg | 25 kg B | 561.03 | 549.24 | 496.59 | 11.190 | 0.130 |
| 120 kg | 25 kg B | 553.29 | 543.17 | 497.91 | 10.860 | 0.155 |
| 60 kg | 30 kg | 571.43 | 557.54 | 494.71 | 11.625 | 0.095 |
| 90 kg | 30 kg | 559.51 | 548.04 | 496.87 | 11.125 | 0.135 |
| 120 kg | 30 kg | 552.36 | 542.43 | 498.08 | 10.820 | 0.165 |

The lightest model entered the recorded settling phase near 491 mm in both runs. Its upward speed at that point fell from 124.4 to 113.0 mm/s. It kept rising for about 1.22 seconds after the switch at the slower request, compared with 1.34 seconds previously. The changed request affects the whole climb. Actual speed can exceed the request.

## Checks and limits

- We tested the lightest case first at 0.5 and 0.25 ms. Both steps had to pass and reduce peak rise before we expanded the grid. Every pair matched the original prepared body, full initial frame and four initial contact forces exactly.
- We checked recorded speed requests, compared the solver peaks against saved heights, and reconstructed contact forces and centres of pressure at 6,758 saved frames. The largest differences between steps were under 0.008 mm in final rise and 0.046 N in peak line tension. The weaker contact row retained at least 26.9% of the total wall force.
- These straight virtual climbs start with both lines attached. The [body overlay](frame-fit.md) covers only the original speed. These runs establish no physical clearance, installed weight, fault response or human use. The separate inventory check changes which mass distribution we should study next.

## Reproduce

Start with the [original runs](fixed-ascent.md#reproduce) and fresh output paths. The raw runs stay local. The public tests use the saved reports.

```sh
python -B -m scripts.slower_climb --folder tmp/check-slower
python -B -m scripts.slower_climb --folder tmp/check-slower --remaining
python -B -m scripts.slower_report --original tmp/check-fixed-climb --folder tmp/check-slower --output tmp/check-speed.json
python -B -m unittest scripts.test_slower_climb scripts.test_fixed_ascent desk.test_server
```
