# Does the omitted storage space meet the rigid frame?

**The wide rear box touches two frame centrelines on every drawing and wearer mass we checked.** The other four storage layouts left at least 46.85 mm beyond the comparison radius. All five still had separate [pose conflicts](nine-place.md). These results do not establish clearance under load.

[Four reconstructed frames](../project/nine-frame-store.json) | [Calculation](../scripts/nine_frame_store.py) | [Independent distance checks](../scripts/test_nine_frame_store.py) | [Linked recordings](nine-profile-link.md)

## Distance from the rigid frame

The table shows the shortest distance from any of the 16 segments to any storage box, less the 10 mm comparison radius. We rounded positive results down to hundredths of a millimetre. Each column covers both the 60 and 120 kg frame reconstructions for that drawing.

| Storage placement | Short | Tall |
| --- | ---: | ---: |
| Original side pair | 55.34 mm | 58.44 mm |
| Compact front | 243.73 mm | 257.40 mm |
| Wide front | 237.28 mm | 250.66 mm |
| Compact rear | 46.85 mm | 49.65 mm |
| Wide rear | Contact | Contact |

For the wide rear box, segments 0 and 8 both have zero centreline distance. The reported margin of -10 mm simply subtracts the comparison radius from zero. It does not measure penetration. The [original side pair](nine-reserve.md) matches its earlier centres and volumes. The results here explain why a space clear of the frame can still conflict with arms or equipment.

## Why one rigid comparison per frame suffices

The [sole mesh](../scripts/sole_mesh.js) and [storage calculation](../scripts/nine_place.js) share the same drawing. For each storage centre we subtract the standing spine origin (0, 57, 0) and scale by stature divided by 640. We align dimensions to the drawing axes, checking that the original box axes differ only by signs and permutations. The [retained segments](../scripts/nine_detour.py) already use these joint-relative drawing coordinates. The segment roots matched the rear landmarks on both meshes.

The [lower-body registration](../scripts/foot_response.py) rotates the frame and these fixed pelvic boxes together. Applying the same rotation and translation preserves their distances. The recorded angle between torso and lower segment changes the position of the upper equipment relative to the frame. It cannot change the relative position of these storage boxes and frame segments under this convention.

We reproduced 20 archived static frame comparisons. Independent tests also recovered the earlier closest recorded upper-equipment distances for the eight original motion traces. The report retains both time steps, pitch ranges and end times. Both tall 120 kg traces stopped at 22 seconds. The other six reached 24 seconds.

This is an occupancy comparison using the same 4.2386 L of inert space. It omits flex, mounting, moving contents, the alternate projected contacts, and any loaded change in body or harness shape. No added mass was simulated and no failed return was extended. The middle drawing and 90 kg cases are outside this comparison.

## Reproduce

Run from the repository root with the contact study environment, Node and a fresh output path. No new motion integration is needed.

```shell
python -B -m scripts.nine_frame_store --output tmp/frame-store-repeat.json
python -B -m unittest scripts.test_nine_frame_store
```
