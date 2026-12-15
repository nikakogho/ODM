# Did the split layout leave room for the arms?

**No.** The [front and back split](nine-groups.md) cleared 221 reference drawings but crossed arms or hands in 2,807 of 102,830 drawings from the two climbs. All 13 virtual shapes had at least one crossing. Moving the front boxes another 30 mm away from the torso increased the total to 3,617. Neither position passes the motion check.

[Dashboard](http://127.0.0.1:8765/#overview) · [Paired replay counts](../project/nine-replay.json) · [Corner sensitivity](../project/nine-core.json)

## What the reference poses missed

A drawing is one shape at one recorded instant. We count it once if any available mesh or waist estimate shows a crossing. The two clips come from one performer. We excluded 618 incomplete instants in the first and 116 in the second. The second recording has only one waist estimate.

| Recording | Drawings | Original split | All checks agree on a crossing | Front +30 mm |
| --- | ---: | ---: | ---: | ---: |
| First, two estimates | 41,912 | 618 | 615 | 1,127 |
| First, one estimate | 6,552 | 126 | 126 | 72 |
| Second, one estimate | 54,366 | 2,063 | 2,053 | 2,418 |
| Total | 102,830 | 2,807 | 2,794 | 3,617 |

The extra shift cleared 736 affected drawings and introduced 1,546 others. It retained 2,071. In the original split the brake estimates alone crossed a surface in 2,795 drawings, the battery alone in four and both in eight. No rear box crossed. The failure spans 803 recorded instants, with many adjacent observations. Adjacent observations are correlated.

## Could the square corners explain the result?

The [inventory](box-audit.md) approximates each round brake body with a square box. We replayed all original split hits with an equal-depth square prism inscribed in the 150 mm circular outline. Its width and height are 150 divided by the square root of two. We kept the centres and all other boxes fixed.

- **846 drawings still crossed a smaller brake shape**, including 333 in the first recording and 513 in the second. A filled cylinder spanning the same depth contains that prism. Its intersections cannot disappear just by rounding the square corners.
- With the unchanged battery included, 855 drawings retained a conflict. Another 1,952 are unresolved by this comparison. The smaller squares omit part of the circular cross section.
- These are geometric bounds for a filled cylinder proxy. Holes, attachments, installation space, material deformation and the actual assembly are outside this calculation.

The next comparison will put the same front group in a narrower vertical arrangement. Check the changed height of the mass centre, waist clearance and arm reach. The earlier sensitivity to the remaining 3.69 kg stays open.

## Reproduction and controls

Before replay, the [two-sided filter](../scripts/nine_split.js) recovered all four reference failures with the extra shift. It bounds each mesh separately along the three torso axes. A separating interval rules out a crossing. The original triangle check handles the remaining pairs. Results also matched an unfiltered calculation for every reference drawing, every 32nd entry within each batch and both batch endpoints. The [inner comparison](../scripts/nine_core.py) reproduced every original flagged surface pair without filtering and checked that shrinking introduced no new pairs.

Use the [recording environment](nine-clip.md). The [batch driver](../scripts/nine_split.py) keeps only validated local results, without poses. The [report](../scripts/nine_replay.py) counts paired observations by their raw recording time. Use fresh output paths.

```sh
python -B -m scripts.nine_split first
python -B -m scripts.nine_split second
python -B -m scripts.nine_replay --output tmp/nine-replay-check.json
python -B -m scripts.nine_core --output tmp/nine-core-check.json
python -B -m unittest scripts.test_nine_replay
node --test scripts/test_nine_split.js
```

The replay does not test loaded motion, the missing frame volume, the adjustment mechanism or physical safety.
