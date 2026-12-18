# R2 · Compact hip assembly

**Decision on 18 December 2026** — Use one rear waist carrier with two hip drives and separate side storage. Keep the full-body harness surfaces, carried power and the goal of adjustment at put-on for wearers of 60–120 kg. The project still assumes a prepared site. There is no solved wall-support or balance model for R2.

[Compare R2 and R1 locally](http://127.0.0.1:8765/cad/index.html) · [Design inputs](../cad/design.json) · [Geometry and ledger](../cad/report.json) · [Next decisions](../cad/plan.json)

## What changed

The [video review](reference-weight.md) showed why the reel position and where the line pulls must be considered separately. The new drawing reserves space for each. It keeps the full-body concept even though JLaser's hang shows a waist belt and leg loops. Neither the video nor these drawings establishes human suitability.

| | R1 archive | R2 working study |
| --- | --- | --- |
| Equipment envelope excluding external lines | 1,459 × 903 × 995 mm | 664 × 298 × 148 mm |
| Carrier | Four-point wall frame, no pack connection | Rear plate and two short side wings around the hips |
| Upper row | High rear pack | Central supply, paired limiters and outboard drives |
| Lower row | Stacked rear equipment | Controller and other electronics between the brake envelopes |
| Storage | Two irregular regions below the waist | Two rounded side pods |
| Line geometry | External spans to assumed anchors | Candidate internal corridors and exit regions only |
| Support | Assumed four wall reactions | Open question. No contact or force result transferred |

The 54.5% reduction in equipment width includes dropping the wall frame. A missing support function remains unresolved. These dimensions describe the drawn solids alone. In particular 148 mm is the depth of the equipment, measured independently of the gap to the body. The design assumes the nine equipment envelopes can be reoriented. Their dimensions and quantities match the [previous inventory](../project/box-audit.json). Physical orientation constraints remain open.

## Two fittings and one controlled comparison

| Body reference | Rear plate to waist surface, standing | Exit centre behind pelvis reference | Downloads |
| --- | ---: | ---: | --- |
| 1,563 mm | 10.85 mm | 144 mm | [STEP](../cad/short.step) · [GLB](../cad/short.glb) |
| 1,879 mm | 6.38 mm | 149 mm | [STEP](../cad/tall.step) · [GLB](../cad/tall.glb) |

The plate gap is the difference in depth between its front face and the rearmost waist vertex. It varies across the waist. No coupling, structural load transfer or put-on mechanism is designed. Body size and wearer mass are independent. These two virtual fittings do not establish coverage of the full weight range.

The exit centres are 71 mm forward of their respective drive centres. The pelvis reference is a drawing origin. The actual centre of mass remains unknown. Moving the pull rearward can change the tendency to pitch forward. There is no simulated tension, upright stability or acceptable moment established here.

| Geometry check | Short, poses flagged | Tall, poses flagged |
| --- | --- | --- |
| First layout, no added margin | Left bend and left turn | Left bend and left turn |
| Pods and exit regions moved 65 mm back, 5 mm margin | None | None |
| Same pods, exits advanced 15 mm, 5 mm margin | None | Left turn |
| Same pods, exits advanced 30 mm, 5 mm margin | Left turn | Left bend and left turn |

The first move addresses both pod and arm conflicts. The last two cases change only the exit and connecting space. The tall left turn brings the forearm back into the reserved space even at the smaller advance. Retain the rear position for now. The [tests](../cad/test_release.py) replay these comparisons.

The [screen](../cad/layout.py) fixes the equipment to the pelvis and uses the standing pose plus [16 recorded pose representatives](../project/rig-poses.json) for each drawing. It checks the 18 body and 12 harness meshes against the full square-corner bounds of all 20 solids using a triangle and box separation test. The added margin expands every face by 5 mm. This is a drawing assumption. The screen cannot establish clearances between samples, self-contact, enclosed solids, soft tissue pressure, line sweep, deflection or loaded motion. Only standing geometry is exported.

## Open weight and cost

The [ledger](../cad/report.json) retains 23.67 kg of R1 reference items. This includes both brakes, both limiters, 2.11 kg for the harness and the earlier line and storage estimates. R1's frame, contacts and unallocated margin are excluded. New carrier, mounts, winding hardware, guides, protection and recovery are unresolved. An installed weight or a weight saving cannot yet be claimed.

The [old price comparison](nine-trim-cost.md) carries forward $2,483.93 of priced items plus $416.29 already paid, $2,900.22 in all. That leaves $99.78 to the approximate stretch figure. It exceeds the preferred total by $900.22. The harness and storage prices are proxies. The drawing still assumes RS04 drive envelopes and a 5 Ah supply. Neither the owned Flipsky pair nor the older simulated 9 Ah configuration is validated for this drawing. No spending is proposed.

Each pod encloses 1.850 L gross. A trial 6 mm inset leaves 1.341 L. The [old 0.828 L comparison](nine-trim-space.md) assumed a different external line path. Installed capacity and payout are unknown. No drum or guide mechanism is implied by the coloured volumes.

## Reproduce and compare

Use Python 3.12 and Node.js. From the repository root in PowerShell run the following.

```powershell
uv venv --python 3.12 .venv-odm-cad
uv pip install --python .venv-odm-cad/Scripts/python.exe -r cad/requirements.txt
.venv-odm-cad/Scripts/python.exe -B cad/build.py --out .venv-odm-cad/check
.venv-odm-cad/Scripts/python.exe -B -m unittest discover -s cad
```

Omit the output argument to replace the published files after review. [The generator](../cad/build.py) checks all 190 solid pairs per fitting, preserves touching surfaces, rejects volumetric overlaps and reopens each STEP file. The viewer includes the same solids and garment surfaces plus a body reference. [R1 source and STEP files](https://github.com/nikakogho/ODM/tree/b9a50896ff738d79304bba46396d207556c9936d/cad) remain available. The viewer loads its [archived measurements](../cad/r1/report.json) and models locally.

This is a virtual space study. It cannot establish safe suspension, fabrication readiness or approval for use on a person.
