# How much of the uncertain space was inside the body?

**The direct check recovered 2,915 of 3,244 uncertain cells.** All six combinations of drawing and mesh identified the same 329 cells inside a body part at least once. No cell remained ambiguous. This raises the shared open count from 2,450 to 5,365 cells across the whole grid. Whether those cells form a usable region requires a separate comparison.

[Result and masks](../project/nine-direct-field.json) | [Replay](../scripts/nine_direct_field.py) | [Tube checks](../scripts/nine_direct_field.js)

| Drawing, both meshes | Prior candidates reached | Inside | Outside only | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| Short | 1,907 | 329 | 1,578 | 0 |
| Middle | 2,082 | 329 | 1,753 | 0 |
| Tall | 2,911 | 329 | 2,582 | 0 |
| Union | 3,244 | 329 | 2,915 | 0 |

Rows overlap. All 21,954 existing surface and equipment exclusions remain in place. The revised mask excludes 22,283 of 27,648 cells.

## How the check works

The [earlier map](nine-free-frames.md) rejected every whole cell inside the axis-aligned bounding box of any body part. An angled limb can leave considerable empty space in that box. This check revisits only the pooled candidate cells with no prior surface or equipment exclusion.

1. Reuse every prior body surface, end cap, harness and equipment exclusion. The grid stays fixed to the pelvis. For each shape and mesh, revisit all 7,910 retained frames and both synthetic poses. Evaluate every eligible cell separately against each candidate body part. The pose and tube counts are checks on coverage.
2. Close both ends of each tube using the original triangle fans. In a cell whose open interior contains no triangle, the centre and any other interior point are on the same side of that closed surface, subject to the earlier clipping tolerance. Classify each tube separately so overlapping parts cannot cancel one another.
3. A line through the centre must have an even number of crossings overall. Count crossings on the positive half of that line. Odd means inside. Discard ambiguous projections, near-edge or near-vertex intersections, duplicate depths and intersections too close to the query. Try x, y, z and then two oblique directions until two usable results are available. Require agreement. Keep ambiguous-only cells excluded.
4. Check that each drawing revisits exactly the cells its original guard contributed to the candidate set. Retain any interior result across drawings, resolutions, poses and parts. A cell with both positive and ambiguous results counts once as inside. The archive separates per-query frequencies from distinct cells. Its masks use x as the fastest changing coordinate, with bit index `x + 48*(y + 24*z)`.

The clipping and parity checks use floating point, with the earlier whole-cell guard tolerance of 1e-7 grid units and a parity epsilon of 1e-8 in grid coordinates and barycentric tests. This remains a sampled drawing comparison. The 734 missing frames, intervals between retained frames, other performers, physical fit, packed contents, access, wall thickness and loaded motion remain untested.

## Reproduce

The [offline tests](../scripts/test_nine_direct_field.py) include analytic prisms, contacts with seams and caps, and independent mask counts. A fresh replay needs the same local recordings and environment as [the original map](nine-free-frames.md). Keep worker outputs local.

```powershell
python -B -m unittest scripts.test_nine_direct_field
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_direct_field --folder tmp/direct-field-repeat --generate --output tmp/direct-field-repeat.json
```
