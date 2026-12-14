# The same line length can correspond to two support states

**The simulation cannot infer lift-off from line length alone.** In 18 of 45 static comparisons, each line had the same paid length at full support and at an earlier position with 10.2–16.6% of the weight still on the floor. Both states satisfied the balance model. Whether the system could actually move between them remains open.

[Dashboard](http://127.0.0.1:8765/#overview) · [Foot movement](../project/slip-path.json) · [Line lengths](../project/entry-length.json) · [Matched states](../project/equal-length.json)

## What changed

The [previous comparison](posture-path.md) either let the feet slide freely or placed them using the final pose. Here all nine examples start with the weight on the feet and no wall load. We raised the fraction of weight on the two lines in the static calculation. We considered five hypothetical friction coefficients using the same limit for sticking and sliding.

| Assumed coefficient | First slip, share on lines | Both wall rows meet the earlier split from | Cases with line length reversal |
| --- | ---: | ---: | ---: |
| 0 | 0.1% | 25.2–44.6% | 0 of 9 |
| 0.05 | 33.3–34.6% | 50.3–63.9% | 0 of 9 |
| 0.10 | 49.9–51.4% | 62.8–73.3% | 0 of 9 |
| 0.30 | 90.4–95.9% | 58.9–68.1% | 9 of 9 |
| 0.60 | 95.9–98.3% | 58.9–68.1% | 9 of 9 |

Each row crosses 60, 90 and 120 kg wearers with three synthetic drawings and 30 kg of assumed gear. The 0.1% observation is the very first increment. Each wall row must have at least 10% of total wall load to meet the earlier split. No example meets that condition throughout. A supported hold and a transition from the floor have different contact states.

Net slip towards the wall was 9.4–11.8 mm. Grip delayed the movement, concentrating it near the end in the higher-friction examples. Six cases also moved backwards by up to 1.82 mm, all at 120 kg with the two lowest coefficients. This is tangential slip along the sole, tracking the active edge through foot rotation. The centre of pressure and individual foot vertices can move differently.

## Why the lengths repeat

The model separates paid length, the length supplied by the drive before elastic extension, from the distance between endpoints. Tension increased at every sampled step. In the 18 reversals, each line had to lengthen locally by 0.32–0.73 mm despite shortening overall. At full support, the distance between endpoints is slightly larger than at the earlier match because tension stretches the modelled line and termination more.

The middle drawing illustrates both higher-friction cases. The earlier match precedes the first slip in each run. The feet then have different slip histories when the final length recurs.

| Wearer | Earlier share on lines | Earlier floor load | Final floor load |
| --- | ---: | ---: | ---: |
| 60 kg | 86.9% | 116 N | 0 N |
| 90 kg | 87.3% | 150 N | 0 N |
| 120 kg | 83.5% | 243 N | 0 N |

The 18 cases are nine examples repeated at two coefficients. This count is a comparison within the model and gives no frequency for people or surfaces. The small reversals depend on the assumed compliance and rigid feet. No drive was commanded. No measured friction, stable motion, detection method, real fit or safe use follows from the results.

## Checks and limits

- At each support fraction we first tried keeping the contact edge stationary. When the required horizontal force exceeded the friction limit, we solved for a new position with the force opposing slip at that limit. We enforced vertical contact, pitch and horizontal balance and verified that the floor did no positive incremental work.
- We compared 201 and 1,001 support levels. At matched samples the slip coordinate differed by at most 0.042 mm. Both grids found the six backward movements and 18 length reversals. Three coarser paths skipped a short flat interval between edge changes. Cumulative payout differed by up to 0.056 mm.
- At all 9,045 coarse states we checked both zero-speed line tensions against the existing line law and applied the corresponding forces to the three-dimensional constrained body model. Maximum line force discrepancy was below 0.000001 N. Force and torque balance alone cannot establish stability.
- We solved for the first earlier match to the terminal paid length, advancing from the preceding friction state. The repeated lengths agreed within 0.0000001 mm numerically. That numerical agreement describes the equation solve only. The two positions may be separated by an unstable part of the equilibrium curve.

Next check whether small disturbances in the model return towards these balanced poses or move away from them with line length held fixed. Keep the static results separate from any time-domain observations.

## Reproduce

Use the [balance study dependencies](posture-path.md) and fresh destinations.

```sh
python -B -m scripts.slip_path --output tmp/check-slip-path.json
python -B -m scripts.entry_length --output tmp/check-entry-length.json
python -B -m scripts.equal_length --output tmp/check-equal-length.json
python -B -m unittest scripts.test_sole_slip
```
