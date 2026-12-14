# Can the lighter layout clear the body and still balance?

**None of the three layouts did both.** The front and rear layout put the centre close to the waist but crossed the body or harness in 2,172 of 23,730 drawings. Moving all eleven boxes behind the wearer cleared the recorded movements. Even with the remaining upper weight placed as far forward as possible, that layout missed the most generous balance limit by 35.7 mm.

[See the same pose with both layouts](http://127.0.0.1:8765/#carried) | [Results](../project/cargo-results.json) | [Motion counts](../project/cargo-replay.json) | [Box estimates](../project/cargo-choices.json)

## What we put on the drawing

The [slower virtual climb](approach-range.md) assumed 24 kg on the upper segment and 16 kg on the lower. We used the lighter [traction estimate](traction-ledger.md) with the earlier limiter allowance. Motors, power, controllers, other electrical equipment and limiters retain the earlier [size estimates](../project/block-volume.json). The following two estimates use catalogue dimensions checked on 14 December 2026.

* The [Neugart PLE table, PDF page 7](https://cdn.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2026/PLE/PLE_2026_05_EN.pdf#page=7) gives an 80 mm housing diameter and 150.5 mm minimum total length for the two-stage PLE080. We used an 80 by 80 by 150.5 mm box. The motor flange varies.
* The [Kendrion Classic Line table, PDF page 5](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes/brochure-spring-applied-brake-classic-line-2019.11.pdf#page=5) gives size 11 dimensions d of 120 mm and b of approximately 74.5 mm. We used a 120 by 120 by 74.5 mm box. Projections and accessories can extend beyond it.

These provisional boxes account for 23.26 to 23.46 kg. **Only 0.54 to 0.74 kg remains above.** For this calculation we charge all 2.6 kg of harness and line allowance below. Another 13.4 kg below is unallocated. The lower load stays centred as in the earlier model. Neither allowance has a complete layout. The drawings omit connections, power transmission paths, line travel and [other missing functions](traction-support.md). No installed weight, cost or human fit follows from this comparison.

## What the drawings missed

We used the short profile and the two contrasting near-80 kg profiles. Each uses the same box positions in the torso frame. The [search](../scripts/cargo_layout.py) tries 120 orders of the first five groups, then places the two smaller electrical groups. It tries axis permutations, mirrored pairs and centred singles. Each group takes the most forward available slot, with ties favouring the original upper centre height and the midline. We retain the result closest to the original depth using the heavier end of the gear estimate.

The [10 mm grid](../scripts/cargo_grid.js) reserves triangle bounding boxes, a central depth band and space around each box. We ran rear-only and front-allowed searches on 17 poses. Adding 662 sampled times to the search gave identical rear layouts for both policies. This leaves three distinct examples.

| Layout | Short | Broader hips | Broader chest | All overlaps | Excluded by static depth |
|---|---:|---:|---:|---:|---:|
| Rear from 17 poses | 421 | 639 | 459 | 1,519 | 18 of 18 |
| Split from 17 poses | 806 | 762 | 604 | 2,172 | 0 of 18 |
| Rear after adding motion | 0 | 0 | 0 | 0 | 18 of 18 |

The [replay](../scripts/cargo_replay.py) tested all 7,910 complete times in two climbs by one performer on each shape. A drawing counts once if either mesh has any triangle crossing. All three layouts cleared the original 17 poses. Only the 7,248 times between samples per shape were withheld from the second search. Those 21,744 drawings had no detected crossing for the revised layout. The clips are shared across shapes. The test misses complete enclosure and movement between frames.

## Where the weight goes

These are properties of the eleven uniform boxes alone, calculated about their combined centre. The upper gear centre in the last column includes the remaining allowance placed 350 mm forward, ignoring collisions. Negative depth means behind the waist. Values are for the 23.26 kg endpoint.

| Layout | Height in mm | Depth in mm | Pitch inertia in kg m^2 | Best 24 kg depth in mm |
|---|---:|---:|---:|---:|
| Original rear | 172.0 | -146.5 | 0.476 | -131.2 |
| Original split | 184.5 | -7.6 | 1.324 | +3.5 |
| Revised rear | 261.8 | -176.5 | 0.312 | -160.3 |

The profile shapes and wearer masses are independent inputs. This comparison uses the drawings to change the assumed joint reference. It does not infer segment masses or body inertia from body measurements.

The [static check](../scripts/cargo_pitch.py) reproduced the 40 kg controls at 60, 80 and 120 kg. It tested each drawing with the joint at the hip or waist. The original 16 mm contact midpoint window excluded two controls, so we widened it to 20 mm. Even the least restrictive of these necessary depth checks required the upper centre no further than 124.63 mm behind the waist. Both gear mass endpoints gave the same exclusions. Clearing a necessary condition alone cannot show equilibrium. No new climb was simulated from these layouts.

## Is the whole idea ruled out?

**No.** An [independent search](../scripts/cargo_space.py) allows continuous translations, including beside the body, inside the previous 620 mm wide region. It combines the [1 mm occupied cells](flank.md) from all three shapes and allows different equipment groups to occupy the same space. It gives each group its best possible forward bound independently. The [optimistic result](../project/cargo-space.json) reaches a bound of 38.38 to 42.25 mm behind the waist. Only three groups retain any possible centre in front of the waist. The motor pair reaches a forward bound of 227.5 mm, and each of the two smaller electronics boxes reaches 235 mm. The apparent space may disappear when those groups compete for it. The [joint placement study](front-share.md) checks the remaining positions against moving triangles and each other.

## Reproduction

Use the earlier [verified motion inputs](rig-replay.md), Python with NumPy and ezc3d, and Node. Use fresh destinations. Downstream commands read the committed upstream reports. The folders for the three masks must be in the order shown.

```sh
python -B -m scripts.cargo_layout --output tmp/choices.json
python -B -m scripts.cargo_replay --output tmp/replay.json
python -B -m scripts.flank_maps --profile short --folder tmp/a
python -B -m scripts.flank_maps --profile hip-broad --folder tmp/b
python -B -m scripts.flank_maps --profile chest-broad --folder tmp/c
python -B -m scripts.cargo_space --folders tmp/a tmp/b tmp/c --output tmp/space.json
python -B -m scripts.cargo_results --output tmp/compare.json
python -B -m unittest scripts.test_cargo_results scripts.test_cargo_pitch
```
