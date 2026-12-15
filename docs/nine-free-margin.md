# How much mirrored space survives losing one boundary layer?

**The smallest 10 m catalogue estimate exceeds the remaining volume in all four comparisons.** It requires 0.648 L, or 265 whole cells per side. Even the most permissive one-layer check retains only 192 cells, or 0.471 L per side. That is a 177 mL shortfall on each side.

[Results](../project/nine-free-margin.json) | [Full field](../project/nine-free-frames.json) | [Calculation](../scripts/nine_free_margin.py) | [Checks](../scripts/test_nine_free_margin.py)

## Largest connected mirrored region on each side

The original field already combines the three drawings, both meshes, 7,910 recorded frames and two synthetic controls. All volumes below use its conservative mask, including exclusions for possible body containment. The arithmetic compares one side at a time.

| Neighbours checked | Outside the grid | Cells | Litres | Retained | Cells above or below 265 |
| --- | --- | ---: | ---: | ---: | ---: |
| Original field | No layer removed | 412 | 1.011 | 100% | +147 |
| Six faces | Ignored | 192 | 0.471 | 46.6% | -73 |
| Six faces | Treated as unknown | 60 | 0.147 | 14.6% | -205 |
| All 26 | Ignored | 144 | 0.353 | 35.0% | -121 |
| All 26 | Treated as unknown | 41 | 0.101 | 10.0% | -224 |

The [ideal cylinder comparison](nine-stock-scope.md) needs 97 cells per side. It fits the two numerical totals that ignore the edge of the grid. It exceeds both totals when an unknown neighbour outside the grid disqualifies the cell.

## How the check works

For each open cell we look at either its six face neighbours or all 26 neighbours including edge and corner contacts. We remove the cell if any checked neighbour was excluded in the original field. The changes happen simultaneously. Removed cells cannot trigger more removals in the same check.

The test uses the entire field before mirroring. The plane between left and right stays inside the field. Ignoring the exterior checks only neighbours that were mapped. Treating the exterior as unknown also removes cells whose checked neighbourhood reaches outside the map. We then reflect the sides onto one another, keep the cells clear on both sides and count the largest region connected by faces. The 26-neighbour comparison changes only which cells survive.

The grid spacing is about 13.49 drawing mm. This sensitivity measures dependence on the sampled boundary. It cannot establish a physical tolerance or required gap. The result leaves actual packing, shape, model errors and conditions outside the sampled field open.

```powershell
python -B -m scripts.nine_free_margin --output tmp/free-margin-repeat.json
python -B -m unittest scripts.test_nine_free_margin
```
