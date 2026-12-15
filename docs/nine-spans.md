# Two changes reduced the worst count from 130 to six

**Keep the upper connection in its previous position and compare the revised paths with finite thickness next.** The alternative with fewer blocked poses placed an intermediate bend up to 4.0 mm beyond the simulated wall. Both options still have conflicts.

[Dashboard](http://127.0.0.1:8765/#overview) | [Previous comparison](nine-bends.md) | [Contact map](../project/nine-split-map.json) | [Path search](../project/nine-spans.json) | [Rebalanced results](../project/nine-spans-replay.json)

## What changed

On the [earlier route](nine-bends.md), the left forearm crossed the first span before the bend. The hands crossed the upper span. The [contact map](../scripts/nine_split_map.js) found no arm crossings on the portion from the bend to the lower wall point, under either wall endpoint convention.

We [compared 49 approaches to the first bend and 49 upper paths](../scripts/nine_spans.js) on the same virtual poses. Each set included the unchanged path. We tested each span separately and counted the union of the blocked poses for all 2,401 combinations. We ranked paths by the largest combined count over four reconstructions, then the sum of the counts and added length. With posture fixed, changing only the lower span left a worst count of 110. Changing only the upper span left 80. Changing both reduced it to two.

## Recheck after redistributing the frame mass

The [second calculation](../scripts/nine_spans_replay.py) updated frame mass and centre, checked balance at 201 support levels and replayed the same poses at one quarter vertical support. The table counts a wall crossing as a blocked position. No lost position is credited as an improvement.

| Reconstruction | Previous | Moved connection | Kept connection |
| --- | ---: | ---: | ---: |
| Earlier wrist and hand | 130 | 1 | 1 |
| Turn hand only | 37 | 0 | 2 |
| Wrist midpoint only | 83 | 3 | 6 |
| Both changes | 79 | 2 | 2 |

With the connection kept in place, the two hand-turn conflicts were upper support crossings on consecutive frames of the short 120 kg model. The remaining counts were arm crossings of the wall. The six in the midpoint comparison split evenly between climbs. All cases with conflicts remained after removing frames with unusual wrist spans.

The fixed-tip drawing allows wall compression at the contact points. We checked the intermediate bends and junctions separately. The path with the moved connection crossed the wall at an intermediate point on each of the 90 and 120 kg shapes. Projecting the endpoints onto the wall hid this issue. The minimum distance from the retained interior vertices to the wall was 13.58 mm across the two conventions. That figure says nothing about the clearance of the entire support from a hand or arm.

The retained frame estimate reached 3.49 kg, leaving about 0.20 kg unassigned within the assumed 30 kg equipment total after a [2.11 kg harness allowance](nine-ledger.md). This estimate scales mass with length and does not price or weigh the extra bends. No equipment box crossed the tested centrelines at the replay stance.

## What the numbers cover

We held the earlier sample fixed at 17,778 positions on the first climb and 28,533 on the second. These include repeated observations from one performer on three body shapes crossed with 60, 90 and 120 kg wearer masses. The alternate waist estimate stays separate. Both climbs influenced the search. The original selection already excluded poses that crossed the wall in the initial comparisons. The counts are conditional on that selection.

The supports have zero thickness. Next, measure the closest arm distances using finite-radius comparisons on the retained path. Preserve the two existing arm conflicts and all wall crossings. No comparison here establishes fit, strength, loaded movement or human safety. The [return sensitivity](nine-bias.md) remains unresolved.

## Reproduce

Use the [previous hand replay](nine-grip.md) to produce the input directory. Keep intermediate poses private. Choose fresh output paths and compare each report to the tracked result before running the next script.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_split_inputs --grip tmp/grip-repeat --folder tmp/spans-repeat
python -B -m scripts.nine_split_map --folder tmp/spans-repeat --output tmp/map-repeat.json
python -B -m scripts.nine_spans --folder tmp/spans-repeat --output tmp/search-repeat.json
python -B -m scripts.nine_spans_replay --folder tmp/spans-repeat --output tmp/replay-repeat.json
python -B -m unittest scripts.test_nine_spans
```
