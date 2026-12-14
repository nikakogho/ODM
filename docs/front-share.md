# Can the four small boxes share the space in front?

**Two arrangements cleared all the recorded movements, but both still missed the 60 kg balance check.** The upper load centre would have to move at least another 1.72 mm forward on the short drawing. That small difference depends on estimated dimensions and weights. It does not establish that a physical assembly would fit.

[Compare the drawings](http://127.0.0.1:8765/#carried) | [First four trials](../project/front-examples.json) | [Five revisions](../project/front-recheck.json) | [Earlier rear layout](cargo.md)

## What moved

We kept the seven larger boxes in the same places as the rear layout. We brought the motor pair and two smaller electronics estimates in front. Those four boxes together represent 4.8 kg of the 24 kg upper allowance. All eleven move with the torso. One arrangement has only 0.5 mm between boxes and the other has 1.5 mm. The dashboard shows the latter alongside the original split layout, where both hands passed through the battery estimate.

The [first search](../scripts/front_examples.py) favoured the furthest forward positions around the edges of the surviving regions. All four examples cleared 17 poses on each shape. Replaying both recorded climbs exposed crossings in 3, 49, 37 and 5 drawings respectively. The [second search](../scripts/front_recheck.py) moved the electrical boxes into the interior of those regions and compared central and forward positions for the motors. Identical results of the position search count only once.

| Revised example | Box gap | Crossings in 51 pose drawings | Crossings in 23,730 motion drawings |
|---|---:|---:|---:|
| 1 | 0.5 mm | 0 | 0 |
| 2 | 1.5 mm | 0 | 1 |
| 3 | 1.5 mm | 0 | 0 |
| 4 | 2.5 mm | 0 | 1 |
| 5 | 3.5 mm | 17 | 7,911 |

The gap is the lateral separation of a motor box and the central electronics. Moving them further apart placed them closer to the arms. The third and fourth examples differ by just 1 mm on each side. That change introduced a left forearm crossing on the short profile in frame 1207 of the first clip.

Every arrangement was replayed at both mesh resolutions on the short profile and the two contrasting near-80 kg profiles. Each drawing counts once if either mesh crosses a box. All 7,910 complete times from two clips by one performer informed the search. These are checks of the same drawings used for selection. They miss complete enclosure and movement between frames. The geometry omits fittings, wiring, attachment and load paths.

## How close is the balance check?

The two clear arrangements have the same mass distribution in the side view. Each retains the previous 16 kg centred lower assumption. We placed the unallocated upper weight 350 mm forward in the arithmetic, ignoring all obstacles. This gives the most favourable depth in the search region.

| Placed above | Unallocated above | Best centre behind waist | Shortfall at 60 kg on short drawing | Exclusions across 18 checks |
|---|---:|---:|---:|---:|
| 23.26 kg | 0.74 kg | 87.37 mm | 1.72 mm | 9 |
| 23.46 kg | 0.54 kg | 91.83 mm | 6.18 mm | 14 |

The [earlier static comparison](../project/cargo-results.json) allows at most 85.65 mm behind the waist at 60 kg on the short drawing, using the more generous joint reference. Fixed equipment placement and two assumed joint positions are separate from the model's weight setting. Clearing a necessary depth check would still leave actual equilibrium unverified. No new ascent ran.

## How the search worked

The [cell search](../scripts/front_cells.py) combined the three existing 1 mm occupancy maps. It retained intervals with centres potentially ahead of -65 mm for the motors and -140 mm for the centred electronics. Both electronics estimates have the same dimensions after reorientation. We tested each region once.

The [triangle scan](../scripts/front_scan.js) checks the volume common to every position in each translation interval. One intersecting triangle rules out the entire interval. A crossing on either side removes the mirrored pair. The [saved proof](../project/front-proof.json) uses 106 triangles and compressed cell ranges. Independent [separating axes](../scripts/front_proof.py) reproduce the exclusions with each common box inset by one millionth of a millimetre.

| Group | Intervals after vertex checks | Unresolved after triangles |
|---|---:|---:|
| Motor pair | 181,029 | 38,136 |
| Either centred box | 12,610 | 6,883 |

The [joint comparison](../scripts/front_share.py) checks all eight subsets of these three groups. It allows touching and relaxes whether different pairs can realise their best positions simultaneously. The best bound on their combined forward moment is 925 kg mm. The two clear examples achieve 906.2 kg mm. A surviving interval alone guarantees no clearance. We used the full boxes in the replay.

With the seven rear boxes fixed, even the optimistic gain of 18.8 kg mm moves the 24 kg centre by at most 0.7834 mm. That leaves more than 0.93 mm to recover on the short drawing at 60 kg. This excludes changing only the four boxes within this shared, mirrored search. Separate layouts for different wearers remain open.

**Next decision.** Test how much further forward the seven rear boxes can move while retaining clearance. A change in the centre of the complete upper load requires a different shift of the boxes that actually move. Compare both mass endpoints before scheduling another simulated climb.

## Reproduce

Use the three [mask folders and verified movement sources](cargo.md) in the same order, with fresh output paths. Each later command reads the committed inputs from the previous step. Temporary geometry and source recordings remain local.

```sh
python -B -m scripts.front_cells --folder tmp/front --masks tmp/a tmp/b tmp/c
python -B -m scripts.front_proof --folder tmp/front --output tmp/proof.json
python -B -m scripts.front_examples --output tmp/first.json
python -B -m scripts.front_recheck --output tmp/recheck.json
node --test scripts/test_front_scan.js
python -B -m unittest scripts.test_front_share scripts.test_front_examples
```
