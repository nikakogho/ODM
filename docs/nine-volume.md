# Where is the line in the nine-box drawing?

**The drawing counts the line's weight but leaves its storage space unknown.** The nine occupied equipment boxes total 8.045 L. At the original 50 m, the nominal line cylinders alone total 4.752 L. Even after subtracting the active spans in the short-body simulation, the remainder represents about 4.14 to 4.24 L if it all stays with the wearer.

[Volume comparison](../project/nine-volume.json) | [Box audit](box-audit.md) | [Paid lengths](nine-line-cost.md) | [Mass comparison](nine-stock.md)

## Conditional volume comparison

| Combined carried inventory | Full cylinder volume | Relative to the nine boxes | Boxes plus full cylinders | Cylinders outside the active spans |
| ---: | ---: | ---: | ---: | ---: |
| 50 m | 4.752 L | 59.1% | 12.797 L | 4.143 to 4.239 L |
| 45.72 m | 4.345 L | 54.0% | 12.390 L | 3.736 to 3.832 L |
| 40 m | 3.801 L | 47.2% | 11.847 L | 3.192 to 3.288 L |

The [archived diameter](../project/box-audit-inputs.json) is a nominal 11 mm. A circular cross section with radius 5.5 mm, multiplied by length in millimetres and divided by one million, gives litres. This treats the line as a round, uncompressed cylinder, including any internal voids. The full sum assumes all carried line is stored separately from the boxes with perfect packing and no container. It excludes unused purchased stock. It gives a volume comparison only.

The last column is an alternative to counting the entire inventory in storage. We subtracted twice the paid length at the two extremes of each symmetric short-body run, covering 60 and 120 kg at both time steps. The shorter inventories reuse those same traces. The remainder may include loose or routed spans outside any container. Gaps, compression, routing and containment have no verified volume. No part of the 8.045 L is identified as free space.

## Why earlier storage work does not fill the gap

The [older package](block-volume.md) used two drum placeholders occupying 18.27 L together. This was a different inventory. The [winding study](r13-wound-storage-reference.md) was a separate reference model. Earlier loose bag concepts have no corresponding place in the [nine current boxes](../project/nine-boxes.json). The [box audit](../project/box-audit.json) explicitly leaves storage and installed volume unknown.

Keep storage unresolved in the fit result. The smaller 45.72 m comparison removes only 0.407 L of nominal cylinder volume. It does not establish a packed shape, required inventory, loaded motion or physical fit.

## Reproduce

Run from the project root with a fresh output path.

```shell
python -B -m scripts.nine_volume --output tmp/volume-repeat.json
python -B -m unittest scripts.test_nine_volume
```
