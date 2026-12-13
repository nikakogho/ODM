# Does it matter which body supplies the surface?

**Both point-contact models have static solutions across the sampled cases.** The earlier [sliding model](contact-relative.md) placed a point on the surrogate and a plane on the carrier. The [archived sketch](contact-fixture-test-plan-2026-10-23.md) placed the back contact on the carrier. This comparison fixes an ideal point on the carrier and lets it contact the finite rear face of the virtual ballast box. The face tilts with the surrogate. It has no assumed friction.

| Check | Reversed contact |
| --- | ---: |
| Centred cases reproduced | 432 / 432 |
| Off-centre cases balanced within face | 1,728 / 1,728 |
| Numerical failures | 0 |
| Largest movement of contact coordinates on the face | 3.62515 mm |
| Smallest distance from the ideal point to any face edge | 146.375 mm |
| Lowest share of wall reaction on either row | 14.969% |

These numbers describe the nominal box only. It [does not represent body dimensions](body-envelope.md). The edge distance says nothing about the width of an actual roller, other occupied space or usable clearance.

## What changed in the calculation

The [plan](../work/contact-face-v1/protocol.json) was fixed in `bac085f2` before running. The two support lines retain each centred pose's original lengths. A common carrier rotation R and a further relative pitch P rotate the surrogate. Its rear-face normal becomes RP times the local wallward axis. Apply equal opposite forces along that direction at one carrier-fixed point. A tangential displacement (q, y) of the surrogate makes the point's local face coordinates (−q, −y). Check those coordinates against the finite rectangle.

The [solver](../scripts/contact_face.py) eliminates ten independent forces from ten balance equations. It solves the remaining two balance equations together with the two independent strap constraints. It then restores all four wall reactions, checks signs and shares, reconstructs both bodies' six force and moment equations, and checks all six lengths. This provides a second solution method independent of the earlier potential derivative. The maximum reconstructed component was below 10⁻⁷ N or N·m. Independent review verified the coordinate signs and normals.

**Two flat surfaces are a separate assumption.** Replaying the first study's pitched poses with a flat surrogate face extending either side of its back point would put one edge through a flat carrier plane in every off-centre case. The maximum mismatch was just 0.0181 mm in exact rigid geometry. This excludes reusing those poses unchanged for flat-on-flat contact. It does not exclude other poses or describe real material deformation.

[Saved results](../work/contact-face-v1/summary.json) · [Offline controls](../scripts/test_contact_face.py). Run from the root with NumPy and SciPy and a fresh output filename.

```powershell
python -B -m scripts.contact_face --output face-replay.tmp
python -B -m unittest scripts.test_contact_face
```

The two ideal models agree on the existence of static solutions. The [displaced clearance study](relative-clearance.md) uses the first sliding model only. Actual geometry, contact behaviour, repeatability and stability remain unmeasured.
