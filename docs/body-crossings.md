# Do the original bands cross the moving mannequin?

**Yes, even at rest.** Both original thigh bands cross their corresponding leg surfaces in all seven standing profiles. The crossings disappear in that pose when we omit the two narrow bevels on each band. Moving each band with its own body segment keeps the central surfaces clear in every sampled pose. The other four layouts show additional crossings through the central surfaces during bending.

The first check keeps the bevels. The second isolates the central strip between the two outer rings. Both omit the artificial flat end caps on the bands and the mannequin. Decorative overlays are excluded throughout. Removing bevels is a diagnostic comparison only.

## Scenes with a crossing

The six key poses include the standing pose twice. Seven profiles give 42 key scenes per layout. The asymmetric bend adds seven challenge scenes. Each cell below counts scenes, regardless of how many triangle pairs crossed.

| Original layout | Chest with bevels / 42 | Chest centre / 42 | Either thigh centre / 42 | Challenge chest centre / 7 | Challenge either thigh centre / 7 |
| --- | ---: | ---: | ---: | ---: | ---: |
| One piece | 28 | 28 | 21 | 7 | 7 |
| Separate | 0 | 0 | 0 | 0 | 0 |
| Half turn | 28 | 28 | 21 | 7 | 7 |
| Linked | 27 | 21 | 21 | 7 | 7 |
| Refit each pose | 5 | 1 | 21 | 5 | 7 |

With bevels included, both thighs crossed in all 245 scenes. The complete chest band crossed in all seven asymmetric challenges except in the separate layout, where it crossed in none. On the linked layout the right thigh centre crosses at the high step, both at the bend and the left at the opposite step.

**Keep the geometry check separate from the marker score.** The linked drawing can reduce marker mismatch while its surfaces intersect. The separate comparison follows body segments by construction and leaves the pelvic interface unresolved. None of the original layouts clears both complete thigh surfaces.

## Limits and reproduction

The [scene](../desk/body-motion.js) uses normalized illustration coordinates and seven [pooled examples](../project/body-sizes.json). The [intersection test](../desk/fit-intersections.js) compares the chest band against Body, and each thigh band against the same-side upper leg. Counts exclude touching and coplanar pairs, which the [results](../project/body-crossings.json) record separately. The tolerance is 10⁻⁷ scene units. A surface fully inside another can evade this test. There is no check of containment, intervening frames, other regions, physical dimensions or wearer fit.

Run `node scripts/body_crossings.js` to regenerate the original comparison and `node --test scripts/test_body_crossings.js` to check it.
