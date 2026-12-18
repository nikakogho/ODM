# R1 · Full-body assembly

**Decision on 18 December 2026** — Keep one virtual layout for an integration review. It combines the adjustable full-body concept with a wearer-carried drive pair, shared power, rear equipment, hip storage, a wide contact frame and two external lines to a prepared site. Flipsky reuse remains optional. Free suspension and the nine unfinished research tasks are parked.

[Rotate the model locally](http://127.0.0.1:8765/cad/index.html) · [Design inputs](../cad/design.json) · [Measurements and item costs](../cad/report.json) · [Remaining decisions](../cad/plan.json)

## What the video changes

The [frame-by-frame comparison](reference-weight.md) separates the rear drive from the point where each line pulls. R1 shows external spans and equipment boxes. Their connection is unresolved. Carry that distinction into the carrier review. The wide wall frame is a project assumption. JLaser used his hands and feet against the wall.

## What would have to connect

| Interface | What is present | What is missing |
| --- | --- | --- |
| Body to harness | 12 chest, waist, shoulder, hip and thigh surfaces on each reference | Thickness, connections, load distribution and adjustment at put-on |
| Harness to equipment | Body-specific pack position and two independent frame roots | Carrier, attachments, adjustment travel and arm clearance |
| Frame to site | 16 space reservations and four contact points | Joints, actual contacts and verified support |
| Line to equipment | External spans and two 1.778 L storage volumes | Internal route, payout, retention, anchoring and installed storage walls |
| Drive to power | Two drive envelopes and one battery envelope | Consistent drive, controller, battery, reverse power and thermal behaviour |
| System to wearer | Standing visual references only | Independent protection, recovery and qualified engineering review |

The two STEP files are editable assembly studies with named parts. They contain 33 solids and 12 open surface groups apiece. The GLBs include an additional 18 body meshes. The solid cylinders represent reserved space around the frame paths. The spheres mark contact locations. The storage shapes are connected regions of available space. None specifies stock, wall thickness, fasteners, material, load rating or a built component.

## First interference check

| Standing reference | Pack offset | Smallest equipment to frame gap | Package pairs checked |
| --- | ---: | ---: | ---: |
| [1,563 mm STEP](../cad/short.step) · [GLB](../cad/short.glb) | 155 mm | 34.753 mm | 297 |
| [1,879 mm STEP](../cad/tall.step) · [GLB](../cad/tall.glb) | 160 mm | 38.448 mm | 297 |

The controller and first frame segment are the closest pair. There is no designed connection. These minimum distances do not specify a mount length. The occupied span of the equipment excluding external lines is about 1.459 m wide, 0.903 m high and 0.995 m deep. The width deserves review before retaining this architecture.

The CAD kernel checked all pairs among the nine rear boxes and two storage regions plus each of those 11 against the 22 frame, contact and line solids. The two storage regions touch at the centre with no overlapping volume. There is no allowance there for separate walls. Other combinations in that check had positive separation. It excludes the wearer, garment, contacts between frame elements, manufacturing tolerance, deflection and motion. The [earlier arm clearance issue](nine-support-gap.md) remains open. Neither standing model establishes fit across 60–120 kg. Wearer mass selects a prior frame case independently of body measurements.

## Weight and budget

The [mass and price table](../cad/report.json) has one row per group. The 28.16 kg equipment assumption includes 2.11 kg for the harness and about 0.20 kg unallocated. The brake pair alone accounts for 8.56 kg. Installed weight is unknown. The [10 m comparison](nine-trim-cost.md) adds $2,483.93 to $416.29 already spent. The $2,900.22 subtotal leaves $99.78 to the stretch figure and exceeds the preferred $2,000 by $900.22. The two-size harness price is a comparison only. Unknowns remain unpriced. No spending is recommended.

The earlier [motion runs](nine-ledger.md) assumed a geared Flipsky 63100 and 9 Ah supply. The priced reference uses RS04 dimensions and a 5 Ah battery. The old climb results cannot establish performance of R1. Resolve the carrier space and component mismatch before another motion run. If those cannot be resolved, record the reason and stop.

## Reproduce

Use Python 3.12 and Node.js. From the repository root run the following in PowerShell.

```powershell
uv venv --python 3.12 .venv-odm-cad
uv pip install --python .venv-odm-cad/Scripts/python.exe -r cad/requirements.txt
.venv-odm-cad/Scripts/python.exe -B cad/build.py --out .venv-odm-cad/check
python -B -m unittest discover -s cad
```

Omit the output argument to replace the published files after review. STEP export metadata can change between runs. Compare the report and imported shapes. The build validates the standing registration, span lengths, storage volumes, mass and price sums and reopened STEP validity. The viewer uses the same tessellated shapes as the STEP generator.

[Surface extraction](../cad/reference.js) uses the existing standing mannequin, paired bands and chest changes. [CAD source](../cad/build.py) registers the [rear boxes](../project/nine-boxes.json), [frame](../project/nine-frame-store.json), [trimmed storage grid](../project/nine-region-trim.json) and [external line state](../project/nine-hold-state.json) at the lower torso joint. Both fittings are separate snapshots. The current design is a spatial study only. It cannot authorize fabrication, lifting or human use.
