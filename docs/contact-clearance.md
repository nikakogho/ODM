# Can the wall points hide a close approach?

**Yes.** Across all eight [mass-specific layouts](contact-centre.md), the support lines stayed at least **354.6 mm** from the ideal wall points. The closest distance to a hypothetical straight side route was just **9.775 mm**. Both minima occurred in the same scene. The nearest wall point was on the upper row, while the close approach occurred inside the lower route.

That scene used the 5 kg equipment example, 1.25 m anchor height and 0.05 m rise. Its centreline gap fell below the [October comparison's 10 mm reference](contact-fixture-test-plan-2026-10-23.md) even before allowing for any thickness. No zero-thickness segments intersected. The **40 kg example** had a minimum route separation of **33.589 mm**. Neither result establishes physical clearance.

## What the comparison represents

The [protocol](../work/contact-clearance-v1/protocol.json) was committed in `c178b4ae` before running. Each layout retained its frozen row translation. The two support lines are finite segments from the eyes to the fixed anchors. We checked each line against every wall point. We also checked a hypothetical straight segment through each point, perpendicular to the wall and extending to the nominal equipment plane shown in the October schematic. This second check is a sensitivity test. The static model specifies no physical side route or occupied volume.

The 432 cases reduce to **72 distinct scenes**. Each layout has three anchor heights and three rise offsets. The surrogate mass and centre-of-mass perturbations leave these segments unchanged. The closest scene represents eight cases. Counts describe these samples only.

| Hypothetical sum of radii | Scenes with touching or overlapping routes | Scenes below 10 mm residual gap | Cases below 10 mm residual gap |
| --- | ---: | ---: | ---: |
| 0 mm | 0 / 72 | 1 / 72 | 8 / 432 |
| 5 mm | 0 / 72 | 3 / 72 | 24 / 432 |
| 10 mm | 1 / 72 | 10 / 72 | 62 / 432 |
| 20 mm | 10 / 72 | 27 / 72 | 174 / 432 |

Each row subtracts the hypothetical sum of two radial envelopes from the closest centreline separation. Contact at zero residual gap counts as touching. The wall-point check alone missed every shortfall. The assumed radii illustrate sensitivity and carry no component specification.

**Keep physical fit open.** The geometry omits actual route shape, component envelopes, tolerances, deflection, line motion, intermediate poses and interactions with the body, straps and other parts. A static load result cannot fill those gaps.

## Reading the evidence

The [saved report](../work/contact-clearance-v1/summary.json) stores `by_mass[].scenes[]`. Each scene maps to its original `poses` through zero-based `pose_indices`. Coordinates are metres in [X lateral, Y up, Z towards wall] order. Y starts at the initial surrogate centre. The wall is Z = 0. Rise is included in the stored coordinates and leaves the anchors fixed.

- `lines` run from eye to anchor in negative then positive X order. `routes` run from the nominal equipment plane to wall points, lower pair then upper pair, negative X first.
- `point` and `proxy` each give the closest pair of zero-based indices, distance in metres, nearest XYZ positions and fractions along both segments. Symmetry gives the same result on either side. The report retains the negative X pair.
- The [calculation](../scripts/contact_clearance.py) checks line endpoints, route endpoints and interior minima. An independent XY projection checks every route result against the finite Z span. [Controls](../scripts/test_contact_clearance.py) include skew, parallel, endpoint and crossing cases, the historical lateral offset, mirror symmetry and reproducibility.

Run from the repository root using a fresh output filename.

```powershell
python -B -m scripts.contact_clearance --output clearance-replay.tmp
python -B -m unittest scripts.test_contact_clearance
```
