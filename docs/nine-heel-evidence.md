# The survey leaves heel support unresolved

**The same survey records supply body mass and foot length, but no horizontal distance from the model’s joint reference to the rear edge touching the floor.** Keep that distance labelled as a drawing assumption. A flat start with 0.52 mm to spare would become marginal if the rear edge moved forward by just 0.52 mm with all moments fixed.

## What the paired records actually contain

I verified both [pinned public files](../scripts/fit_study.py) against their hashes and row counts and checked both sets of column names. The [64 drawings](../scripts/panel_pilot.py) come from the same 5,428 records in the 60–120 kg range. The [profile extraction](../scripts/rig_profiles.py) currently omits foot measurements. Adding the available fields would still leave the required coordinate unknown.

| Public field | What the Army measurement handbook defines |
| --- | --- |
| `footlength`, `balloffootlength` | Right heel to the [furthest toe](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=123) or to the [first joint at the ball](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=94). Both use the back of the heel. Neither locates the ankle or the end of floor contact. |
| `heelanklecircumference` | The [tape path](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=135) passes through the heel contact point and the front ankle crease. The recorded perimeter cannot recover their coordinates. |
| `heelbreadth`, `bimalleolarbreadth`, `lateralmalleolusheight` | [Heel width](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=136), [width across the ankle bones](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=99) and [outer ankle height](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=146) measure different axes. The remaining fields give foot width and ankle and ball girths. |

The [Army collected foot scans](https://www.army.mil/article/146686/3_d_shape_database_improves_fit_of_clothing_equipment). The [official release notice](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx) says the 3D scans are withheld for participant privacy. A separate scan library could test another shape assumption but could not restore the pairing. A barefoot outline alone would also leave the virtual shoe’s contact edge unresolved.

## A bounded virtual check

The [existing sole drawing](nine-foot.md) gives rear reach of 25 × stature / 640 mm. The [flat-start calculation](../scripts/nine_depth_stance.py) adds this reach to the signed support position. Subtracting the margin from the drawn reach gives the break-even reach. Report how many paired drawings switch sign across the previous ±2.344 mm edge shifts, holding each frame, pack, body and standing position fixed. This is a sensitivity comparison with two earlier drawings, without an empirical error bound.

The [earlier moving replay](nine-heel.md) supplied an already tensioned start and landed on the front of the foot. Its return was unchanged across those shifts even though one zero-pull start failed. Keep the new question limited to entry.
