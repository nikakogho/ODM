# Can smaller boxes restore balance?

**None of the 18 individual size changes restored the 60 kg case on the short model.** The smaller limiter and gear pairs still crossed moving surfaces in every remaining position near the front or sides. A 10% smaller battery box cleared those surfaces alone. It occupied space the other electronics needed.

This closes the single-category comparison for these estimates. Before changing several sizes at once, check how strongly the conclusion depends on the estimated masses. The model keeps the 35.337 kg upper load and 26.806 kg lower load separate from wearer mass. The design still needs to cover wearers from 60 to 120 kg. No result here establishes physical suitability.

[Dashboard](http://127.0.0.1:8765/#carried) · [Results](../project/pair-clearance.json) · [Earlier side study](flank.md) · [Mass evidence](carried-mass.md)

## What changed after checking the triangles?

The earlier screen looked for body and harness vertices inside each equipment box. A triangle can cut through a box while all three corners stay outside it. We checked the unresolved positions against the triangles in 17 representative poses and all 7,910 complete frames from [two climbs](rig-replay.md) by one performer. Both mesh resolutions must clear. We kept the standing interior check.

The counts below are **translation cells**, not frames. Each represents a continuous interval up to 1 mm on each free axis. We allowed the wider 620 mm region from the earlier study, all axis permutations, mirrored pairs and centred singles, fixed relative to the torso throughout the motion. For each listed category, only that category shrinks. The three original estimates all had zero candidate cells with centres further forward than 85 mm behind the waist.

| Single change | Cells left by vertex test | Cells left after triangle check | Minimum balance shortfall at 60 kg |
|---|---:|---:|---:|
| Limiter pair, 5% smaller | 378 | 0 | 8.87 mm |
| Limiter pair, 10% smaller | 6,685 | 0 | 8.83 mm |
| Gear pair, 5% smaller | 0 | 0 | 7.11 mm |
| Gear pair, 10% smaller | 148 | 0 | 2.89 mm |
| Battery, 5% smaller | 264 | 0 | 5.61 mm |
| Battery, 10% smaller | 847 | 108 unresolved | 2.55 mm |

For the 5% smaller limiter pair, 367 cells were entirely in front and 11 sat beside the body. The recorded forearms, torso and harness surfaces exposed crossings missed at the vertices. The table gives the smaller deficit across both joint references. We bound the centre of the complete upper load even when individual boxes could overlap elsewhere. Neither joint reference allows balance. The other twelve changes already failed both checks in the [previous comparison](../project/flank-report.json).

## Why the battery alone is misleading

The [direct replay](../scripts/pair_replay.py) confirmed one battery placement with no detected crossings in 7,927 drawings per mesh, using both torso and world coordinates. This is a single example. The 108 remaining cells are unresolved intervals, not 108 working settings.

Every surviving interval covers a common volume. We gave the smaller battery its most favourable position and removed just that common volume from the other groups' space. Each of the two centred electronics estimates then had 29 possible cells ahead of the waist. Every cell crossed the shoulder band in at least one drawing. The motor pair could sit at most 181.5 mm forward. With those constraints, even the optimistic upper load centre remains at least 73.07 mm behind the waist. Moving the battery back to the other side of the search cutoff leaves at least 76.11 mm behind.

The [balance reduction](../scripts/pair_report.py) keeps the earlier shared-point constraints, recalculating them after each limit to avoid double counting. At the closest miss the more generous joint reference still needs another 2.55 mm. That is small relative to the uncertainty of the original estimates. The comparison rules out these virtual configurations only. Multiple simultaneous changes, different weights and other shapes are open questions. No inventory or budget entry changed.

## How to check the exclusions

The [cell search](../scripts/pair_cells.py) retains all relevant translations using the previous occupied-cell rule. The [triangle cache](../scripts/pair_triangles.js) drops a triangle only if its bounds miss every region that could contain a tested box. The [clipping check](../scripts/pair_clearance.js) requires a crossing inside the volume common to every translation in a cell before rejecting that cell. A crossing in either member rejects a mirrored pair.

The [saved witnesses](../project/pair-witnesses.json) include cell ranges, normalized poses and the triangles used to reject intervals. The offline checks regenerate each triangle from the pose. An [independent test](../scripts/pair_proof.py) uses separating axes and a slightly smaller common volume. Both methods give the same unresolved intervals. Doubling the angular resolution preserves the 60 kg exclusions.

Run the offline tests with Node, Python and NumPy. Full regeneration needs the previous verified motion sources and [side masks](flank.md). Use fresh output paths. Binary triangles and raw motion stay outside Git.

```sh
node --test scripts/test_pair_clearance.js
python -B -m unittest scripts.test_pair_clearance
python -B -m scripts.pair_cells --folder tmp/new-flank --output tmp/new-bins.json
python -B -m scripts.pair_cache --folder tmp/new-cache
node scripts/pair_clearance.js tmp/new-cache tmp/new-bins.json tmp/new-scan.json
python -B -m scripts.pair_replay --output tmp/new-single.json
python -B -m scripts.pair_report --folder tmp/new-cache --mask tmp/new-flank --bins tmp/new-bins.json --scan tmp/new-scan.json --single tmp/new-single.json --output tmp/new-result.json --proof tmp/new-proof.json
```
