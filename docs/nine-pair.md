# What if the battery moves out of the way?

**Two offset round shapes cleared the recorded climbs on the short virtual body. The upper one crossed the body or harness when we reversed left and right.** Even with the battery completely removed from this space, no fixed pair in the same front drawing can clear both versions of the movements.

[Dashboard](http://127.0.0.1:8765/#overview) | [Four comparisons](../project/nine-pair.json) | [Previous three-piece screen](nine-stagger.md)

## Why the second comparison matters

Both recordings come from one performer. We looked for positions using those movements and checked the result on those same drawings. An uneven arrangement can take advantage of which arm happened to pass each side. We therefore added a separate test in which every torso-relative surface is mirrored left to right while the equipment stays fixed. We added this synthetic challenge to check how strongly the result depends on which side the performer used.

| Test on the short shape | Result |
| --- | --- |
| Original side-by-side positions | Both shapes intersected a surface |
| New staggered pair | No intersection found across 7,910 recorded moments and 17 reference poses |
| Same pair enlarged by 1 mm at the radius and on each end | No intersection found |
| Same pair against reflected surfaces | Upper shape intersected a surface |
| Any fixed pair, allowing both movements | At most 105.69 mm between centres, below the 150 mm needed |

Both meshes and both waist estimates gave these outcomes. The 504 first-clip moments without a second estimate and all 4,182 second-clip moments are shared between the waist channels. The initial clips omit 734 incomplete moments. Each pair position is fixed in the torso frame during motion.

The earlier basic body estimates are 150 mm in diameter and 54.9 mm deep. We retained the [same envelope](nine-stagger.md). The two trial centres have lateral and vertical coordinates (-9, 88) and (36, 235) mm in the drawing. Their inner faces are 2 and 1 mm forward of the previous plane, respectively. The projected gap between the circular outlines is 3.73 mm. Even a small expansion can matter. The [product page and previous basic module drawing](small-brake.md) use different dimensions.

## How the searches were checked

- The [mesh export](../scripts/nine_pair_mesh.js) keeps triangles that could touch the front space. The [driver](../scripts/nine_pair_mesh.py) recovers all earlier sampled poses with their multiplicities before adding every remaining complete moment. The previous four upper bounds on centre separation reproduced exactly.
- The [surface check](../scripts/nine_pair.js) clips triangles to the cylinder end planes and measures the distance from the centre to each projected polygon. A second [prism check](../scripts/nine_pair_control.js) clips against 32 side planes before the ends. A larger enclosing prism missed the original surfaces and a smaller inscribed prism hit the reflected surfaces for the upper shape.
- To check *all* fixed pairs, we added points along mesh edges at intervals no greater than 2 mm before thinning the witnesses. Only unrounded points exclude placements. The previous 1 mm lateral strips and 2 mm depth bands retain the full height intervals. For each strip we intersect the remaining heights with those from its reflected strip at the same depth. We then allow any surviving depth. Even the largest distance between opposite corners of the remaining regions is below 106 mm in every run. The two cylinders necessarily overlap in depth, so they require at least 150 mm of separation in the front view.

This result concerns intersections with model surfaces. It leaves the other shapes, the battery location, the load path, balance and real fit unresolved. We retained the original-only trial as a comparison. Before proposing more placements, check whether putting one brake mass on each body segment could balance.

## Reproduction

Use the [recording environment](nine-clip.md) with a fresh output path. The local cache contains candidate triangles and stays outside the public report.

```sh
python -B -m scripts.nine_pair --output tmp/pair-check.json
node --test scripts/test_nine_pair.js
python -B -m unittest scripts.test_nine_pair
```
