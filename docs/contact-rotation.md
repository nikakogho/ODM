# Can common rotation recover sideways balance?

**No.** All 1,728 off-centre cases in the [lateral comparison](../work/contact-lateral-v1/summary.json) remain excluded when both bodies can rotate and translate together, even with height free. The obstruction is static equilibrium. Equal line lengths alone can admit tilted poses.

This is an analytic follow-up to the [frozen comparison](../work/contact-lateral-v1/protocol.json). Each support line stays taut at its own centred length, the two anchors remain fixed, and all four frictionless wall points stay on the wall. A common rigid transformation describes the pose. The surrogate and carrier must still balance separately under the [existing forces](../scripts/contact_lateral.py). There is no joint that can supply an extra reaction.

## Three necessary conditions

1. **The local lateral axis must be horizontal.** Call its world direction **u**. The two points of either wall row differ along **u**, so both touching the plane Z = 0 requires u_z = 0. Each surrogate strap has identical lateral coordinates at its ends. Its direction is therefore perpendicular to **u**, as is the back normal. Only gravity can contribute to the surrogate's force balance along **u**. With positive surrogate mass *p* and gravity *g*, this gives −pg u_y = 0. The unit vector **u** must therefore equal σ times world X, with σ = +1 or −1. This includes disconnected flipped orientations.

2. **The eye midpoint cannot shift sideways.** Let *A* and *s* be the anchor and eye half-widths. Let *t* be the world X coordinate of the eye midpoint. The eyes now share one height and depth, so both lines have the same squared YZ separation *C*, whatever the height. Keeping the original endpoint pairings gives

   `L₊² = (A − σs − t)² + C` and `L₋² = (−A + σs − t)² + C`.

   Their difference is `−4(A − σs)t`. The centred lengths are equal and [the frozen geometry](../simulation/configs/contact-fixture-v1.json) has *A* > *s* > 0. Thus *t* = 0 for both signs. No fixed-height assumption entered.

3. **The remaining gravity moment cannot cancel.** The two support lines have opposite, nonzero X direction components of equal magnitude. No other external force has an X component. Whole-system balance forces equal tensions, giving identical Y forces at opposite X offsets. Their Z moments about the eye midpoint cancel. Wall normals have no Z moment, the carrier centre lies on the midplane and the interbody forces cancel in pairs. The only Z moment left is `−σpgd`, where *d* is the surrogate's local lateral mass offset. Every nonzero offset contradicts equilibrium.

## Limits and checks

The exclusion needs no minimum row-share assumption. A zero offset removes the contradiction. If *A* = σ*s*, the line argument degenerates. The proof also depends on nonzero lateral row spacing, a positive surrogate weight, equal taut lengths and the stated reaction directions. It does not address relative body motion, a different contact set, additional reactions, unequal lengths or dynamics. There is no physical fit or human-use conclusion.

The [independent controls](../scripts/test_contact_rotation.py) include a tilted pose that meets the two length constraints yet fails the surrogate force equation. They check both lateral signs, all four proper axis-sign rotations, the original grid and the parallel-line degeneracy. Run from the repository root with NumPy installed.

```powershell
python -B -m unittest scripts.test_contact_rotation
```
