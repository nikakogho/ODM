# Can sideways movement make room for all three front components?

**The two round brakes and the battery cannot share the current front space on the short virtual body.** All four combinations of waist estimate and mesh ruled out both battery orientations, even allowing the three solids to touch. This rules out further sliding within the same drawing.

[Dashboard](http://127.0.0.1:8765/#overview) | [All eight checks](../project/nine-stagger.json)

The two brakes alone remain an open question. The upper bounds on possible separation range from 174.8 to 178.8 mm, above the necessary 150 mm. What fails is finding space for all three at once. Battery dimensions are approximate, so the conclusion applies to this specific box.

Next, test whether virtual balance allows the brake mass to sit lower on the wearer before spending effort on another layout. Keep the battery forward, account for the full mass and check sensitivity to the unresolved frame position.

## What moved

We kept the [front drawing](nine-column.md) 303 mm wide, with local heights of 10 to 428.4 mm. Each solid can move sideways or vertically anywhere inside it and independently shift its inner face 0 to 30 mm forward of the original front plane. Placements stay fixed across movements. We dropped the symmetry requirement and allowed different heights. This gives the model more room than the earlier stacks.

We used the two filled forward-facing cylinders, 150 mm in diameter and 54.9 mm deep, and the approximate [battery box](box-audit.md), 76.2 by 152.4 mm in either orientation and 71.12 mm deep. A depth difference of at most 30 mm means every pair overlaps in depth. They must therefore fit side by side in the front view, even if one is farther forward.

## Where the motion came from

We used the short virtual shape alone. A single counterexample matters because each shape needs a setting that works across the same movements. We included standing and 16 reference poses, then sampled every third raw time index with complete input from [both recorded climbs](nine-replay.md). We also kept the 133 paired instants and 445 second-clip instants previously flagged on this shape, without duplicates. This gives 1,164 first-clip times with both waist estimates, 167 with one and 1,690 second-clip times with one. Each run uses one waist estimate throughout the paired portion. The single-estimate portions are shared. Both recordings come from one performer.

## How we ruled out placements between grid points

1. Divide the entire centre range into strips at most 1 mm wide and forward shifts into 2 mm bands. Keep the full range of heights. Use body, panel and primary harness vertices in torso coordinates.
2. Remove a height interval only if a vertex would be inside the solid at **every** sideways and depth position in that cell. For circles use the farther horizontal edge to calculate the vertical chord. For rectangles use the half-height once both horizontal edges qualify. Inset faces and radii by 0.1 mm. Union the remaining height intervals over all depths.
3. For every pair of brake regions, even two centres in the same region, bound the largest possible centre separation using opposite corners. Eliminate separations below 150 mm. For the battery, subtract its half-width and half-height from the largest coordinate differences, clamp at zero and measure the remaining distance. Less than 75 mm forces overlap with that brake.
4. If all pairs could still fit, halve the longest remaining coordinate interval and check both halves. Keep tangencies. Stop at the first unresolved branch after 36 subdivisions or after eliminating every branch. A surviving region cannot establish clearance. Missing vertex witnesses and dropping the depth coordinate can only leave extra possibilities.

The [tests](../scripts/test_nine_stagger.js) include three tangent objects, a 0.01 mm penetration and a comparison against direct point checks. Each run recovers the earlier [midline bound](../project/nine-height.json) on the same waist estimate and mesh before expanding the search.

This is a geometric rejection inside the stated limits. It leaves other equipment shapes, mounting angles, locations and the real body open. No loaded motion, transmission path, balance or human use follows from this screen.

## Reproduce

Use the [recording environment](nine-clip.md) and a fresh output path. The [driver](../scripts/nine_stagger.py) verifies the prior inputs before running the [geometry check](../scripts/nine_stagger.js).

```sh
python -B -m scripts.nine_stagger --output tmp/stagger-check.json
node --test scripts/test_nine_stagger.js
python -B -m unittest scripts.test_nine_stagger
```
