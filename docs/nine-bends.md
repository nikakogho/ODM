# Rerouting the lower supports reduced the worst count from 403 to 130

**Carry the slightly longer route forward as a virtual comparison.** It had fewer blocked positions than the earlier path on each climb under all four reconstructions, even when we counted new wall crossings against it. The model adds about 50 g for this change. All three paths still obstruct the arms.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier hand comparison](nine-grip.md) | [Crossings](../project/nine-lower.json) | [60 paths](../project/nine-bends.json) | [Shorter replay](../project/nine-bend-replay.json) | [Longer replay](../project/nine-bend-trade.json)

## What was in the way?

On the second climb, using both wrist markers and the recorded hand direction, 391 positions hit a lower support in all nine previous layouts. The [crossing check](../scripts/nine_lower.js) found no endpoints or bends inside an arm. Two positions crossed the first span. The long span between the bend and the wall had 377 crossings with the fixed end and 387 when the end was projected onto the wall. These sets overlap. Crossings on that span fell between 44% and 70% of the distance from the bend.

We repeated the check across both climbs, both waist estimates where available, and all four hand reconstructions. On the same matched observations as the earlier comparison, no lower contact involved an endpoint. The 64-sided arm drawings use closed caps. The support paths have zero thickness.

## What changed after recalculating balance?

We [screened 60 symmetric paths](../scripts/nine_bends.py) at the earlier near-wall pose. Changing the bend also moved the upper connection attached to that span. We ranked each path by its largest combined count over the four reconstructions. We then recalculated frame length, mass distribution, static balance and wall contacts for the best [path no longer than the original](../scripts/nine_bend_replay.py) and the [best without that restriction](../scripts/nine_bend_trade.py).

| Reconstruction | Earlier | Shorter | Longer |
| --- | ---: | ---: | ---: |
| Earlier wrist and hand | 207 | 145 | 130 |
| Hand direction only | 132 | 81 | 37 |
| Wrist midpoint only | 247 | 182 | 83 |
| Both changes | 403 | 181 | 79 |

The totals include any newly lost wall clearance. All options use the same 17,778 first-climb and 28,533 second-climb positions. The counts repeat one performer across three synthetic shapes and wearer masses of 60, 90 and 120 kg. Each reconstruction counts a blocked position once, even if it hits several objects. The alternate waist estimate stays separate. Both climbs informed path selection.

With both changes the shorter route worsened the first climb from 10 to 44 conflicts while improving the second from 393 to 137. The longer route cleared all ten on the first climb. On the second, 391 prior conflicts cleared, two remained and 76 new ones appeared. One more position crossed the wall. The two other new wall crossings on the longer route occurred with the wrist midpoint alone on the first climb. The shorter route kept all previous wall clearance.

The longer path adds about 90 mm of total modelled frame length. Scaling mass by length puts its heaviest frame at 3.43 kg, leaving as little as 0.26 kg unassigned within the assumed 30 kg of carried equipment. The shorter path leaves at least 0.32 kg. No checked equipment boxes intersected the new routes at the selected balance. This comparison does not measure the actual weight, cost, loaded motion or fit. The [sensitive simulated return](nine-bias.md) remains unresolved.

## Next decision

Check which remaining crossings involve the upper or lower span on the longer route. Compare a separately routed upper connection with a second bend on the lower support. Keep the matched poses, report wall losses and include the revised mass before choosing. No simulation authorizes human use.

## Reproduce

Use the [previous hand replay](nine-grip.md) to generate the local comparison folder. Keep intermediate poses private. Use new output paths and check each result against the corresponding tracked report before using the next script.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_lower_cases --grip tmp/grip-repeat --folder tmp/lower-repeat
python -B -m scripts.nine_lower --folder tmp/lower-repeat --output tmp/locations-repeat.json
python -B -m scripts.nine_bends --grip tmp/grip-repeat --lower tmp/lower-repeat --output tmp/paths-repeat.json
python -B -m scripts.nine_bend_replay --grip tmp/grip-repeat --output tmp/shorter-repeat.json
python -B -m scripts.nine_bend_trade --grip tmp/grip-repeat --output tmp/longer-repeat.json
python -B -m unittest scripts.test_nine_bends
```
