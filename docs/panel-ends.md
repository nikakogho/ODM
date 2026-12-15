# Can the resized panels line up at both ends?

**Only the middle reference drawing matched exactly.** With separate width and length settings, the largest endpoint miss after alignment fell from 12.92 to 3.38 drawing mm across 13 upright drawings. The broad-chest example went the other way. Keep both choices for a comparison that preserves the waist join.

[Select a drawing on the desk](http://127.0.0.1:8765/#overview) · [All panel results](../project/panel-ends.json) · [Earlier length comparison](panel-proportions.md)

## Which points have to meet?

The [existing drawing](../desk/belt-curve.js) joins the bottom five vertices of each upper panel to a [shared waist rim](../desk/waist-rims.js). At the top, the panels **overlap** the chest band. The [edge-to-edge chest join](chest-rim.md) is a different experiment. We kept the original geometry and compared the five upper panel points with their original positions. They are reference points, not a verified seam.

We reproduced the earlier upright edge errors from both sets of resized vertices. Each of the four panels per drawing could rotate and translate independently. We preserved the order of the ten endpoints and found the placement minimising their sum of squared distances from the corresponding points on each drawing. We then checked the other 35 vertices per panel without using them to choose the placement.

| Largest value across the drawings | One scale | Separate width and length |
| --- | ---: | ---: |
| Root mean square over 40 endpoints per drawing | 11.14 mm | 1.96 mm |
| Largest endpoint miss after placement | 12.92 mm | 3.38 mm |
| Largest interior miss in that placement | 10.22 mm | 2.84 mm |
| Proven lower bound on the largest endpoint miss | 11.14 mm | 2.26 mm |

The largest endpoint miss fell on 11 drawings. The short drawing set the largest miss for one scale. The broad-hip drawing set it for two. On the **broad-chest drawing**, one scale achieved 1.54 mm. With two scales, at least 2.25 mm is unavoidable under rigid placement, and the least-squares placement gave 2.69 mm. The middle drawing uses the same reference vertices, so its exact agreement serves as a control.

## Why another rotation cannot close the gap

A rigid placement preserves distances between points. If two reference points are 4 mm farther apart than their counterparts on the resized panel, at least one endpoint must miss by 2 mm or more. We compared all 45 pairs of endpoints per panel. The largest absolute distance difference divided by two gives a lower bound on the maximum miss. A least-squares placement gives an achievable result. It need not minimise the single largest miss.

Both strategies had positive bounds on every panel outside the middle drawing. With two scales, every such panel had a bound of at least 0.44 mm. The distances within the waist row alone also differed. On eight drawings at least one adjacent pair of waist points was farther apart than the corresponding resized edge length. The largest shortfall was 1.07 mm. This check keeps the point correspondence fixed.

## What to try next

Hold the five shared waist points at their original positions. Keep the upper overlap free to move. Compare how much this changes the target lengths and the earlier advantage in upright and moving poses. Check the broad-chest case separately.

These distances use the drawing's stature conversion. The calculation assumes rigid panels, excludes material behaviour and tests no physical fit tolerance. An exact mismatch in the drawing does not establish that a flexible harness would fail. The calculation cannot authorise use.

## Reproduce

The [vertex reconstruction](../scripts/panel_ends.js) uses the same upright settings as the [earlier comparison](panel-proportions.md). Use Node, the simulation environment and a fresh destination.

```sh
python -B -m scripts.panel_ends --output tmp/check-panel-ends.json
python -B -m unittest scripts.test_panel_ends
```
