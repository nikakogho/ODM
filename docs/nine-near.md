# All four approaches finished the virtual return

**All 16 runs finished. Every run still lost foot contact twice after first landing.** The successful short 60 kg return was repeatable across these four nearby requests. We do not know how wide the usable range is, or whether any of these small differences could be achieved by the priced equipment.

[Dashboard](http://127.0.0.1:8765/#overview) | [Recorded comparisons](../project/nine-near.json) | [Earlier attempts](nine-return-review.md) | [Prior successful return](nine-reverse.md)

## Which settings did we compare?

We kept the original 30 kg and revised 30.51 kg equipment models, both time steps and the same foot position estimate. Each test used the length of a static pose reached by taking a single step back from full vertical line support. We varied the size of that step, always starting from the same pose. This selected a line length for the moving model. It did not prescribe the force on the feet.

| Added request, rounded | Finished | Foot load at 22 s | Lowest support in last second | Total time off floor after touchdown |
| ---: | ---: | ---: | ---: | ---: |
| None, earlier comparison | 0/4 | 0.15–0.20 N | Unknown | Unknown in stopped runs |
| 0.014 mm | 4/4 | 6.94–7.13 N | 88.08% | 36.50–38.25 ms |
| 0.028 mm | 4/4 | 9.53–9.64 N | 88.14% | 32.00–33.75 ms |
| 0.042 mm | 4/4 | 11.75–11.84 N | 88.20% | 26.50–28.50 ms |
| 0.056 mm | 4/4 | 13.99–14.06 N | 88.25% | 21.00–23.25 ms |

All four previous successful control runs reproduced exactly, including the complete saved trace. The four [unchanged approaches](nine-weighted.md) remain recorded as stops. In the successful runs the simulated length at the reading exceeded the requested length by 0.0060–0.0062 mm. All 16 had stationary contact at that instant.

Final foot force was within 0.03% of starting force in every completed run. Earlier in the last second the lightest support was about 91% with original equipment and 88% with revised equipment. Doubling the original change shortened the interruptions but did little to improve that minimum. These settings are samples, not a physical tolerance. Keep the [unresolved landing peaks](nine-reverse.md) visible. The next question is whether [adjusting the equipment](nine-depth.md) compromises the starting stance.

## Reproduce

Use the raw folder from the [weight comparison](nine-weighted.md#reproduce) and unused output paths. The case generator replays motion from the start and checks the saved ascent and the existing full controls. The report records every contact change and counts time without support on the solver grid.

```shell
python -B -m scripts.nine_near_cases --weighted tmp/weighted-repeat --folder tmp/near-repeat
python -B -m scripts.nine_near --folder tmp/near-repeat --output tmp/near-repeat.json
python -B -m unittest scripts.test_nine_near
```
