# First vest model

This drawing asks where the vest and the mannequin overlap. It has no lifting hardware. It cannot support a person, predict loads or establish physical fit. The older climb simulation uses different geometry and masses.

![Back, side and front views](../concepts/fit-shell-v1.png)

[Open the local viewer](http://127.0.0.1:8765/#overview) · [Reference GLB](../concepts/fit-shell-v1.glb) · [Source geometry](../desk/fit-model.js)

## Reading the viewer

Choose **Wider, flatter waist** and switch between the two waist controls. **Separate width & depth** follows the two survey dimensions. **Fixed ratio** scales one ellipse to minimise the larger of the two dimension errors, using the [best worst-case proportion](waist-shape.md) in the survey. Grey in the small diagram represents the torso, and the outline shows the drawing inputs. Its dimensions are full axes before decorative layers and spacing. The labels give no physical adjustment range.

The viewer checks all vest surfaces against the mannequin, even when the mannequin is hidden. Orange highlighting covers the whole affected region. Small orange tabs are part of the design. The sliders change the drawing by up to 25 mm on each axis for visual exploration. Fixed ratio links depth to width. Changing example or mode resets the sliders. Download saves the visible parts in their original colours as a static mesh in metres. The interactive controls remain in the dashboard.

## Comparing the five examples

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

All ten default GLBs loaded in Three.js and passed the Khronos glTF validator without errors or warnings. Each has 52 named parts and 26,864 triangles. That verifies file structure only. The browser runs the surface check on the generated geometry before conversion to GLB.

## Reproduce

From the repository root, run the following offline with Node 22.2 or later. The export and preview commands overwrite the two generated files in `concepts/`.

```powershell
node --test desk/test_fit_glb.js desk/test_fit_model.js scripts/test_fit_intersections.js
node scripts/fit_intersections.js
node scripts/export_fit.js
node scripts/fit_preview.js
```
