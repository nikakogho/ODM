# Vest model and viewer

This drawing asks where the vest and the mannequin overlap. It has no lifting hardware. It cannot support a person, predict loads or establish physical fit. The older climb simulation uses different geometry and masses.

![Back, side and front views](../concepts/fit-shell-v2.png)

[Open the local viewer](http://127.0.0.1:8765/#overview) · [Revised GLB](../concepts/fit-shell-v2.glb) · [Original GLB](../concepts/fit-shell-v1.glb) · [Source geometry](../desk/fit-model.js)

## Reading the viewer

Choose **Wider hips · illustration**, then change **Vest shape**. This demonstration changes only hip width on the reference form, making it 80 mm wider than the waist. It is separate from the five survey examples and the full survey counts.

- **Follows hip width** changes the lower edge in proportion to the difference between hip and waist widths. It is the new default.
- **Same flare for everyone** adds the same amount to the lower edge in every drawing. The two approaches have the [same average added area at one lower section](fit-profile.md).
- **Straight lower edge** keeps the original shape with separate waist width and depth.
- **Straight edge with fixed waist ratio** scales one ellipse using the [best worst-case proportion](waist-shape.md) in the survey.

The [3D comparison](fit-flare.md) found crossings in 314 of 5,428 drawings with the new default. They affected the shoulder region in 311 drawings and the back pad in 17, with 14 in both groups. The model uses the same hip measurement to draw both the mannequin and the revised vest.

**Why the result is limited**
The drawn waist perimeter was [about 50 mm too short at the median](fit-perimeter.md). The survey's [3D scans are unavailable to the public](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx). A different scan collection such as [NOMO](https://zenodo.org/records/3735905) covers a separate sample with its own restrictions. It cannot resolve the contour for these same records. A scalar perimeter does not determine where the extra length goes.

Grey in the small diagram represents the torso, and the outline shows the drawing inputs. Its dimensions are full axes before decorative layers and spacing. The labels give no physical adjustment range.

The viewer checks all vest surfaces against the mannequin, even when the mannequin is hidden. Orange highlighting covers the whole affected region. Small orange tabs are part of the design. The sliders change the drawing by up to 25 mm on each axis for visual exploration. Fixed ratio links depth to width. Changing example or mode resets the sliders. Download saves the visible parts in their original colours as a static mesh in metres. The interactive controls remain in the dashboard.

## Comparing the original straight edges on five examples

**The five examples hide failures.** The [full survey comparison](fit-sweep.md) found crossings in 1,535 drawings with separate dimensions and 3,465 with a fixed ratio. Each version used all 5,428 records.

The first draft intersected the shoulders of all five mannequins. The waist lining also cut into the shorter example. We raised the illustrative shoulder curve and reduced the thickness of the drawn lining before repeating the comparison. These examples informed the revision, so the results describe the drawings we tuned.

| Example | Separate dimensions | Fixed ratio | Affected region |
| --- | ---: | ---: | --- |
| Reference | 0 | 0 | None |
| Wider, flatter waist | 0 | 144 | Inner waist lining |
| Deeper, narrower waist | 0 | 0 | None |
| Longer back | 0 | 156 | Inner waist lining |
| Shorter back | 0 | 172 | Inner waist lining |

Counts are pairs of mesh triangles that intersect or touch. Many pairs can describe a single overlap. The numbers do not measure depth, pressure or severity. The [recorded comparison](../work/fit-shell-v1/summary.json) counts crossings, touches and coincident faces separately. One version can show zero intersections simply because it leaves a large gap.

## What the drawing assumes

The [forms](fit-forms.md) use aggregates of survey measurements. We join synthetic elliptical sections between hip, waist, chest, shoulder and neck landmarks. The coordinate origin is at the waist with Y up and Z forward. Shoulder height above the navel is a vertical distance. The survey's back length follows the body surface. They differ.

The [surface test](../desk/fit-intersections.js) checks 49 vest meshes against three mannequin meshes. It uses bounding boxes and triangle projections with a numerical tolerance of 0.0000001 mm. This tolerance says nothing about measurement precision. The check omits enclosed solids with no surface contact, contacts within the vest, motion, arms, clothing, material deformation and how someone would put the vest on. It cannot authorise fabrication or human testing.

All 20 GLBs from the five survey forms and four options loaded in Three.js and passed the Khronos glTF validator without errors or warnings. Each has 52 named parts. The two straight variants have 26,864 triangles, and the two flared variants have 27,824. That verifies file structure only. The browser runs the surface check on the generated geometry before conversion to GLB.

## Reproduce

From the repository root, run the following offline with Node 22.2 or later. The export and preview commands overwrite the generated files in `concepts/`.

```powershell
node --test desk/test_fit_glb.js desk/test_fit_model.js scripts/test_fit_intersections.js scripts/test_fit_flare.js
node scripts/fit_intersections.js
node scripts/export_fit.js
node scripts/fit_preview.js
node scripts/fit_preview.js --hip
```
