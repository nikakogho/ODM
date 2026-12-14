# What changes when the gear moves up?

**Raising the deep boxes moves the standing model's combined centre of mass up by about 27 to 40 mm.** The change depends on wearer mass and what those boxes contain. The [replay](pack-frames.md) measures overlap. It cannot tell us how a climber would balance.

## Isolate one move at a time

Start with the [archived mass ledger](carried-mass.md). Move the 35.337 kg group together and hold the wearer and remaining equipment still. The 62.143 kg of retained estimates already includes that group. The change in combined centre is the group displacement multiplied by 35.337 divided by the sum of wearer mass and 62.143. The three wearer masses are scenarios independent of the measurements used to draw a build.

| Wearer | Group share of combined mass | Up when raised | Rearward from extra depth alone |
| --- | ---: | ---: | ---: |
| 60 kg | 28.9% | 40.3 mm | 24.3 mm |
| 90 kg | 23.2% | 32.4 mm | 19.5 mm |
| 120 kg | 19.4% | 27.0 mm | 16.3 mm |

- **Height.** Compare the same deep boxes at two heights. Matching the lower edges to the old boxes shifts every item 139.3 mm along the box's up axis. Any fixed internal mass distribution gives this translation.
- **Depth.** Compare the old boxes and the deep pair with centres at the same height. Their back-facing surfaces nearest the wearer stay fixed. This control puts equal masses at the two box centres in both drawings, moving the group 84.1 mm rearward. The old pair is too small to contain these estimates. Real centres are unknown.

The [motion results](../project/pack-offset.json) express changes relative to the pelvis. As the boxes turn with the panels, raising the pair adds 101.6 to 139.1 mm along the pelvis up axis, with a median of 134.5 mm. It also moves the group forward in 101,549 of 102,830 drawings. Following the torso instead gives 93.2 to 139.3 mm along the up axis. Both ring grids give the same changes to numerical precision. Neither axis is a measured gravity direction. The [earlier comparison](carried-middle.md) used different mass locations.

## Does a close left and right mass match centre the contents?

The [first verified arrangement](block-volume.md) fits the proxies but puts 20.46 kg in one bin and 14.88 kg in the other. We kept the two outer shapes fixed and treated each of the 17 solid rectangular proxies as uniform. We measure the distance from their joint centre of mass to the midpoint between the boxes. Their centres sit 85.4 mm either side of that point on the middle build.

The [partition search](../scripts/pack_distribution.py) groups identical proxies by mass and dimensions and treats exchanging bins as equivalent. The rounded drum shapes can only lie along the long axis and cannot share a bin. Requiring one in each and checking volume leaves 1,085 splits. The two greedy orderings yielded 132 [verified examples](../project/pack-distribution.json). Other splits remain unresolved. For each success we use four proper rotations preserving each bin's axes and both left and right assignments, giving 32 variants.

| Choice | Difference between bins | Distance to midpoint | Largest difference at 25% | Largest distance at 25% |
| --- | ---: | ---: | ---: | ---: |
| Original split, nearest orientation | 5.58 kg | 24.68 mm | 11.94 kg | 51.06 mm |
| Closest masses | 0.043 kg | 12.56 mm | 2.91 kg | 24.09 mm |
| Nearest centre | 2.30 kg | 1.97 mm | 4.13 kg | 21.31 mm |
| Smallest worst distance at 25% | 0.08 kg | 5.93 mm | 3.15 kg | 15.69 mm |
| Smallest worst difference at 25% | 0.28 kg | 8.65 mm | 2.61 kg | 25.47 mm |

The closest masses reach the lower bound across the 1,085 splits. Even that match leaves an offset. The [sensitivity check](../project/pack-uncertainty.json) fixes each of the 4,224 variants and evaluates all 512 combinations of increasing or decreasing nine mass estimates by 10% and again by 25%. All copies on the same line change together. The two maxima in a row may come from different combinations. These are illustrative changes without assigned probabilities or measured tolerances.

Keep both measures in future comparisons. The best choice depends on which measure matters and the mass assumptions. The search ignores working connections, enclosure and support. None of these loose arrangements establishes an installed package, a cost saving or stability.

## Reproduce

Use the [replay environment](pack-frames.md). Run `python -B -m scripts.pack_offset --output tmp/offset-new.json` to repeat the complete replay and measure displacements. The independent searches use `python -B -m scripts.pack_distribution --output tmp/distribution-new.json` and `python -B -m scripts.pack_uncertainty --output tmp/uncertainty-new.json`. Compare with the corresponding reports under `project/`. Each run checks the committed inputs and requires a new output path.
