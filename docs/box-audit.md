# Can the earlier boxes represent the equipment we count now?

**Redraw the layout.** The nine upper boxes in this comparison total 8.05 L, less than the previous eleven at 10.24 L. But each new brake box needs a wider face than any old slot can offer in an axis-aligned orientation. The battery can keep its old space. The two drives can each use an old brake slot in isolation.

[Compare the outlines on the dashboard](http://127.0.0.1:8765/#budget) · [Dimensions and sources](../project/box-audit-inputs.json) · [Reproducible comparison](../project/box-audit.json) · [Current mass split](layout-split.md)

## Match the inventory before testing motion

We checked both [earlier arrangements](packed-study.md). They use identical box sizes. The [previous replay](light-balance.md) found crossings on 12 of 13 synthetic body shapes on both meshes. That count belongs to the previous equipment. It cannot tell us which shapes work with the new inventory.

| Group | Earlier boxes, mm each | Current comparison, mm each | Combined L | Evidence |
| --- | --- | --- | ---: | --- |
| Drives | Two 63 × 100 × 63 motors and two 150.5 × 80 × 80 gear units | Two 120 × 120 × 56 | 1.613 | [RobStride RS04](https://robstride.com/products/robStride04), including reduction. Thermal test plates excluded. |
| Brakes | Two 74.5 × 120 × 120 | Two 150 × 150 × 54.9 | 2.471 | [Kendrion BFK458, pp. 10–11](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes_INTORQ/brochure-spring-applied-brake-bfk458-2022.10.pdf#page=10), size 12 basic module N. Body diameter d6 and length h only. |
| Power | One 160 × 140 × 100 | One 71.12 × 76.2 × 152.4 | 0.826 | [Juice Box V](https://www.bicyclemotorworks.com/product-page/juice-box-v-52v-5ah-molicel-p50b-lithium-li-ion-ebike-battery), approximate 2.8 × 3 × 6 inches converted to mm. |
| Limiters | Two 80 × 110 × 110 | Unchanged assumption | 1.936 | [DFRobot FIT0589](https://www.dfrobot.com/product-1771.html) identifies the bore and mass. The outer shape remains an [old estimate](../scripts/n03_package.py). |
| Electronics | Two 60 × 100 × 100 | Unchanged assumption | 1.200 | The [earlier controller and other electronics](../project/packed-layout.json) are placeholders. |

Of the 8.05 L, **3.14 L relies on old assumptions**. The other 4.91 L represents product bodies, including the approximate pack. Even the basic brake box is 1.235 L. Only one old slot, the battery space, has that much volume. Two separate brake boxes therefore cannot each keep a distinct old slot even if tilted. The geometric test permutes all three axes for each item independently and permits touching boundaries. It excludes arbitrary rotations, spanning adjacent spaces, nesting curved parts and installation clearances. It tests rectangular proxies only.

The [two small blocks in the viewer](block-volume.md) hold 5.71 L together. Those cannot contain the nine boxes either. The earlier 34.55 L comparison included winding drums and other superseded parts. Neither figure describes a complete current system.

## What still has no box?

The [current mass ledger](harness-room.md) counts 2.84 kg for drives, 2.50 kg for power, 2.00 kg for electronics and 4.96 kg for limiters. The battery size describes the pack only. Power and electronics remain mass allowances. We use the same drawn brake bodies for both mass sources because the extent of the seller’s assembly is unclear.

| 12N pair source | kg in nine allowances | kg before harness | kg left above waist | kg left overall with 1.725 kg reference |
| --- | ---: | ---: | ---: | ---: |
| Catalogue, 7 kg | 19.30 | 26.86 | 1.03 | 1.42 |
| Seller, 12 kg | 24.30 | 31.86 | −3.97 | −3.58 |

Both add 2.65934 kg for the frame above, 0.80 kg for rollers below and 4.10 kg for line below. These 7.55934 kg have no space in the nine boxes. The motion assumption assigns 22.99 kg above and 7.01 kg below, separate from wearer mass. The reference harness is counted once below. Custom harness mass and the full installed envelope remain unknown.

The [50 m inventory](line-inventory.md) of [nominal 11 mm line](https://www.petzl.com/us/en/professional/products/low-stretch-ropes/axis-11-mm-length-in-feet/AXIS-11-mm-US-Size_PRO_a2mw0000000C1sgAAC.html) gives a round cylinder volume of 4.75 L before gaps. We do not know how much line is stored at once or where. That figure stays separate from the upper boxes. Routing, attachments, cooling, guards, release hardware and protection also remain unresolved.

## Next check

Compare candidate placements with the same nine boxes, first against one another and then against body and harness surfaces. Keep the old geometry as a control and report what each candidate omits. This is an unoccupied drawing comparison. It establishes neither installed fit nor suitability for human use.

Run the [calculation](../scripts/box_audit.py) offline with a fresh output path. Inputs include the two brake mass cases, both prior layouts and the recorded 13-shape check. Source dimensions were checked on 15 December 2026.

```sh
python -B -m scripts.box_audit --output tmp/box-audit-check.json
python -B -m unittest scripts.test_box_audit
```
