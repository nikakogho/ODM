# Does the smaller storage shape change the suspended hold?

**Carry the 725-cell shape forward for a moving comparison.** It improved the [fit survey](nine-trim-holdout.md) and retained a nearby equilibrium in every static case tested. At fixed line lengths the change from the 881-cell shape moved the midpoint between the two line attachment points by less than 0.0026 mm. This is a difference between idealized calculations. It does not establish a physical tolerance.

| Maximum change when trimming | Short 60 kg | Tall 120 kg |
|---|---:|---:|
| Midpoint displacement | 0.00249 mm | 0.00254 mm |
| Any wall contact force | 0.0127 N | 0.0132 N |
| Either line pull | 0.000057 N | 0.000116 N |
| Any sorted local frequency | 0.00493 Hz | 0.00217 Hz |

Both shapes retain 28.16 kg of modeled equipment and the same frozen contents. The 12 second reference pose, two line lengths, wall geometry, body dimensions and joint law all come from the [881-cell hold](nine-flex-hold.md). We changed the lower segment's center of mass using the [paired lower tensors](nine-region-tensor.md), keeping its joint and contact points fixed in the body. The 725-cell shape has no new trajectory in this comparison.

## Which assumptions matter?

The [two electronics boxes](nine-bias-bounds.md) can move the modeled center sideways. Their signed range produces a much larger change in lateral position than the storage trim. Both reference time steps and both storage shapes agree at the precision shown.

| Upper first moment | Short lateral shift | Tall lateral shift |
|---|---:|---:|
| −34.2 kg mm, lower endpoint | −0.214 mm | −0.162 mm |
| 0, centered or cancellation | 0 | 0 |
| +65.8 kg mm, nominal | +0.412 mm | +0.311 mm |
| +165.8 kg mm, upper endpoint | +1.037 mm | +0.785 mm |

Reflecting the nominal case reverses the lateral shift. That control lies outside the two-box interval. The endpoints cover only the assumed center offsets of the electronics at fixed masses. Storage remains symmetric and no actual offset was measured.

The 48 records combine two body drawings, two archived step sizes, two storage shapes and six mass allocations. There are 40 distinct static problems. Two allocations have the same zero first moment and different inertia. All roots balanced both segments within 1e−8 N and N m, with both lines and four wall contacts loaded. No contact reached its cap. All passed the local [restoring response check](nine-flex-tangent.md).

## Local oscillations

The [upper tensor alternatives](nine-upper-tensor.md) affect the frequencies more than this trim. Holding lower inertia and posture unchanged, switching the upper yz term to zero changed a sorted frequency by up to 0.02731 Hz for the short drawing and 0.01551 Hz for the tall drawing. The two zero-moment allocations yield identical equilibrium but their sorted frequencies differ by up to 0.00028 Hz.

For each pose the [calculation](../scripts/nine_trim_hold_3d.py) uses full local inertia matrices in the segment axes. It solves the [undamped generalized eigenproblem](nine-hold-modes.md) with the symmetric part of the restoring tangent. Three differentiation steps agreed within 0.000001 Hz. The result compares frequencies in ascending order without asserting that the same shape of vibration follows a given index. No moving line, controller response, contact transition or landing was tested. Dynamic stability and physical suitability remain unknown.

## Reproduce

Use one BLAS thread. Run `python -B -m unittest scripts.test_nine_trim_hold_3d` for the [independent checks](../scripts/test_nine_trim_hold_3d.py). Calling `report()` rebuilds the [archive](../project/nine-trim-hold-3d.json) in memory. For a single comparison use `solve_hold(60, 0.00025, 725, 'maximum')`. Its nine coordinates are relative to the original 881-cell reference. `frozen_for(60, 0.00025, 725)` returns the adjusted geometry. The original hash and sensor fields identify the common reference observation.
