# Does using the space beside the waist help?

**The short model still cannot balance at 60 kg with the original box estimates.** Even if we give the boxes the full space beside the torso, the upper equipment centre stays at least 82.2 mm behind the waist centre. The more generous balance calculation allows about 70.5 mm. This one case is enough to miss the coverage goal.

The result depends on the estimated sizes. The [next comparison](pair-clearance.md) checks the two limiter boxes against the actual triangles in the drawings. Making their three dimensions 5% smaller in the model removed the exclusion under both joint assumptions. That change has no hardware evidence yet and a fitting arrangement remains unproven.

[Compare on the dashboard](http://127.0.0.1:8765/#carried) · [Results](../project/flank-report.json) · [Previous front and rear study](lateral.md) · [Size estimates](block-volume.md)

## What we opened up

The previous study required each volume to stay in front or behind. Here the depth window runs continuously from 420 mm behind the waist to 350 mm ahead. Boxes can sit beside the body or cross the former boundaries. We used widths of 420 and 620 mm and the same vertical limits of 150 mm below to 420 mm above the waist.

All [17 upper volumes](carried-mass.md) retain their mass estimates, a total of 35.337 kg. The lower 26.806 kg remains in the balance model and outside this volume check. Seven pairs stay mirrored, three singles stay centred and all can permute axes. Each layout remains fixed relative to the torso during both climbs. We let settings differ by wearer mass. The short shape is a synthetic drawing tested at seven independent masses.

| Width | Closest possible centre before accounting for shared space | After checking two shared points | Balance cases excluded |
|---|---:|---:|---:|
| 420 mm | 97.3 mm behind | 97.8 mm behind | 12 of 14 |
| 620 mm | 74.1 mm behind | 82.2 mm behind | 10 of 14 |

These are optimistic limits. The 420 mm case uses only the shared point within its width. Ignoring both points in the wider case still leaves a 3.6 mm deficit at 60 kg under the more forgiving reference. With both points included, the 60 kg deficits are 11.7 mm for the hip reference and 29.7 mm for the waist reference. The hip checks from 90 to 120 kg are inconclusive at the wider setting. No placement has passed a timed simulation.

## Which size assumptions matter?

We reduced the three dimensions of one category at a time, leaving every mass fixed. These changes are sensitivity tests. They are neither manufacturing tolerances nor evidence that a smaller part exists. Changing a length by 5% on all three axes changes the volume by about 14%.

| Estimated category changed | 5% smaller on each axis | 10% smaller on each axis |
|---|---|---|
| Limiter pair | Both references inconclusive | Both inconclusive |
| Gear pair | Both exclude | Both inconclusive |
| Battery allowance | Hip inconclusive, waist excludes | Hip inconclusive, waist excludes |
| Each other category, separately | Both exclude | Both exclude |

The 18 comparisons use the wider region at 60 kg. The four caliper estimates change together as one category. The next task is to distinguish genuine room from gaps in the vertex test before considering any inventory change. The cost ledger is unchanged.

## Why the body interior matters

The [motion masks](../scripts/flank_maps.py) include 17 representative drawings and 7,910 complete frames from the same [two climbs](rig-replay.md) on two mesh resolutions. We reused the [interior-cell rule](lateral.md) to reject a continuous range of translations only when an occupied 1 mm cell is fully inside the box for every translation in that range. The expanded surface maps match the earlier front masks over their common region.

A box entirely inside the torso could miss every surface vertex. The [new check](../scripts/flank_map.js) slices the standing trunk, pelvis, neck and head meshes and marks cell centres inside each horizontal section. The offline tests compare the fill with independent ray intersections. Dropping that interior check changes the forward limit to 68.2 mm **ahead** of the waist. Using only the coarser mesh with the interior included leaves a limit of 42.6 mm behind. Both controls are inconclusive. The finer mesh alone reproduces the combined result.

The [shared-space check](../scripts/flank_bounds.py) asks what forward positions remain if one particular cell is blocked. At most one group can contain its centre. We give that privilege to the group that would otherwise lose the most forward moment. We apply this separately to two disjoint sets of groups so no loss is counted twice. The points were selected after inspecting candidate ranges. They capture only some conflicts. A clear position can still fail on other body parts, triangle interiors, packaging, the wall or another box.

## Balance cross-check

The [pitch calculation](../scripts/flank_pitch.py) keeps the previous joint law, minimum 10% load on each contact, 16 mm midpoint allowance and ±0.02 rad setting window. It also limits the contact force difference at each lower-body angle. The favourable contribution to the turning moment cannot use the largest load difference at every angle. The new calculation checks both ends of the allowable force range and the point where the two limits on load difference meet.

We partitioned lower pitch into 160 intervals and relative joint angle into 2,560. Doubling both counts preserved the 60 kg exclusions. All 14 known static equilibrium controls on the short drawing remain within the calculated bounds. The tighter balance limits here supersede the looser ones in the earlier comparison. Neither calculation establishes physical suitability.

## Reproduction

Offline checks use Node, Python and NumPy. Regeneration requires the same verified motion sources as the earlier study. Use fresh output paths. The binary masks stay local.

```sh
node --test scripts/test_flank.js
python -B -m unittest scripts.test_flank
python -B -m scripts.flank_maps --folder tmp/new-flank
python -B -m scripts.flank_report --folder tmp/new-flank --output tmp/new-flank-report.json
```
