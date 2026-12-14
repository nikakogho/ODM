# Do smaller groups leave room for the arms?

**Splitting the load cleared the 221 drawings used for the search. It still caused overlaps in 702 of 8,606 drawings from two recorded climbs.** Every tested shape had at least one crossing. The front carried enough mass for static balance, but the hands and forearms moved through that space. The [next comparison](lateral.md) lets the paired volumes separate sideways.

[See the standing and climbing views](http://127.0.0.1:8765/#carried) · [Earlier side boxes](posture.md) · [Mass and volume estimates](block-volume.md)

## Three candidate layouts

Each layout accounts for the same 17 rectangular estimates. Their masses total 35.337 kg and their individual volumes sum to 34.72 L. This sum counts each estimate in full. The earlier 34.5 L figure measured their union in an older drawing that included intersections. The other 26.806 kg of estimated gear remains on the lower segment and outside this volume check.

| Minimum space between estimates | Static balance checks passed | Cases crossing the wall plane at rest | Sampled drawings with an overlap |
|---|---:|---:|---:|
| 0 mm | 180 / 182 | 21 | 1,091 / 8,606 |
| 2 mm | 182 / 182 | 0 | 702 / 8,606 |
| 6 mm | 182 / 182 | 1 | 911 / 8,606 |

The [2 mm example](../project/divided-cases.json) was the only one of the three to pass both static checks. It put about 19.26 kg in front and 16.08 kg behind. Its smallest calculated gap to the wall was 5.64 mm. Each contact carried at least 26.0% of the wall reaction. The [balance study](../project/divided-balance.json) used seven wearer masses from 60 through 120 kg, 13 example body shapes and two joint references. The static calculation uses the prior contact adjustments, joint law and gravity balance. It checks the projections of the individual boxes against the wall at the calculated pose. These examples were selected for feasibility. The comparison cannot tell us the effect of changing a gap while holding everything else fixed.

## Why the first drawings missed the problem

We tested standing plus 16 representative poses on every shape at two mesh resolutions. The search used those same drawings to select each arrangement. A second check used the [earlier motion sample](rig-replay.md) of 662 complete frames across two clips of one performer from the [CMU motion capture database](https://mocap.cs.cmu.edu/). The representative poses were derived from the same recordings. The sample is a finer check of those motions, with no claim about a new population.

For the selected layout, the first clip contributed 591 drawings with a crossing and the second contributed 111. On the two meshes separately the counts were 700 and 702. A drawing counts once if either mesh shows a crossing. The [report](../project/divided-report.json) preserves counts for individual body parts and an example from frame 780 of the first clip. The dashboard reconstructs that pose using the normalized directions. Four volumes overlap the hands, thumbs or right forearm. We checked both the torso-coordinate and world-coordinate calculations for that frame.

## Could different settings solve it?

We rechecked which positions were clear throughout the sample. To give adjustment the best chance, we allowed a different arrangement for every body shape. We dropped the earlier 17 poses, removed the spacing requirement and allowed groups to overlap one another for this bound. For the shortest example, even choosing each group's most forward available location independently left their combined centre at least **131.8 mm behind the waist centre**.

We then used this range in the [pitch balance analysis](posture.md) at 60 kg. Even the most favourable bound on restoring moment fell short by over 27 N·m for both joint references. This excludes a solution across the target range within the tested grid of centred bands. Body shape and mass were varied independently. The shortest example is a geometry stress test, not a measured 60 kg wearer.

The result depends on centring the bands and treating every cell touched by a surface as occupied. Smaller cells, moving the paired pieces apart, a different mass distribution or revised inventory estimates could change the outcome. We stopped before a timed climb. The model omits mounting structure, connections and operating clearances. It cannot establish physical suitability.

## Search and verification

The [search](../scripts/divided_search.py) treats each repeated pair as a mirrored band, with three single estimates centred separately. All move with the torso. Each band reserves its entire rectangle. We clipped mesh triangles into 10 mm height and depth cells, keeping the smallest absolute lateral coordinate in each cell. This deliberately conservative screen can exclude positions that would fit with finer sampling. We verified the returned volumes against the original triangles, their dimensions, masses, pairwise separation and inventory indices.

The maximum total width was 420 mm. The height window ran from 150 mm below to 420 mm above the waist centre. Depth on each side began 140 mm from the centre and ended at 350 mm in front or 420 mm behind. The search aimed for a combined height 0–150 mm above the waist and a depth between 8 mm behind and 5 mm ahead. These are exploration choices. The 10 mm spacing problem had no solution on this grid. Two mandatory rear bands alone needed more than the available height if stacked and more than the available depth if placed one behind the other.

The static controls and archived witnesses can be checked offline with Python, NumPy and Node. The search used OR-Tools 9.15.6755 in an isolated local directory with four workers and a 90 second limit per case. Parallel searches can find different feasible examples. The [saved results](../project/divided-cases.json) retain the exact candidates. The replay also requires the verified local motion files used by the earlier study. Use fresh output paths.

```sh
python -B -m unittest scripts.test_divided
node --test scripts/test_divided.js
python -B -m scripts.divided_search --margin 0 --folder tmp/new/band-0
python -B -m scripts.divided_search --margin 2 --folder tmp/new/band-2
python -B -m scripts.divided_search --margin 6 --folder tmp/new/band-6
python -B -m scripts.divided_search --margin 10 --folder tmp/new/band-10
python -B -m scripts.divided_cases --folder tmp/new --output tmp/new-cases.json
```

The following commands use the tracked candidate layouts. The final reduction checks the tracked balance results.

```sh
python -B -m scripts.divided_balance --output tmp/new-balance.json
python -B -m scripts.divided_trials --mode selection --folder tmp/new-select
python -B -m scripts.divided_trials --mode sample --folder tmp/new-sample
python -B -m scripts.divided_motion --folder tmp/new-motion
python -B -m scripts.divided_report --selection tmp/new-select --sample tmp/new-sample --folder tmp/new-motion --output tmp/new-report.json
```
