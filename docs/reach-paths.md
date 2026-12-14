# Does the shoulder line still cross a moving hand?

**Yes in the drawings, but the result depends on where the model places the wrist.** Keep the waist and shoulder routes for comparison. Resolve the difference between drawn and recorded reaches before using either path in a new balance test.

[Dashboard comparison](http://127.0.0.1:8765/#overview) | [Results](../project/reach-paths.json) | [Previous route study](torso-routes.md) | [Earlier wrist comparison](hand-replay.md)

## What survived the replay

We applied the same 304 raised-elbow frames to 13 synthetic builds. Each scene is one build at one frame. The model starts represent 60 and 120 kg wearers with 40 kg of virtual equipment. Neither the recorded person nor any particular drawing is assigned either mass.

| Shoulder path, scenes with a surface crossing | 60 kg start | 120 kg start |
|---|---:|---:|
| Usable scenes for every method | 777 | 886 |
| Averaged pose, moving waist | 776 | 886 |
| Individual poses, original wrist marker | 227 | 320 |
| Individual poses, turn the hand only | 512 | 610 |
| Individual poses, aim forearm at wrist midpoint only | 651 | 767 |
| Individual poses, midpoint and hand direction | **349** | **461** |
| Waist route, any of the five methods | 0 | 0 |

With both changes, the **left line crossed the left hand** on 11 of 13 builds at the lighter start and all 13 at the heavier one. The thumb also crossed in 51 and 110 scenes. The original individual-pose conflicts persisted and 122 and 141 appeared. The earlier stationary average showed a right-hand conflict on the middle drawing. No general preference for one side follows from this single movement group.

The wrist comparison changes the directions of drawn body parts, keeping segment lengths and shoulder origins fixed. It does not force the drawn wrist through the recorded position. The virtual waist route still has [conflicts in other poses](torso-routes.md).

## Why the difference matters

1. **Move only the hands.** The median left wrist position error was 133 and 132 mm, respectively. Translating both hands and thumbs to the recorded wrist midpoints removed all crossings on the same scenes. This leaves the hands detached from the forearms, so it only tests sensitivity to position.
2. **Move the entire arm instead.** We kept each arm connected internally and shifted its origin to the corresponding shoulder marker. Only 246 and 361 scenes remained comparable because the moved body often extended through the virtual wall. In this subset the count fell from 6 and 30 to zero. The shoulder can now separate from the torso, and most earlier conflicts were excluded before the comparison.
3. **Check the underlying assumption.** In this group, the two shoulder markers had a median separation of 224 mm and their midpoint lay 473 mm from the virtual waist centre. The middle drawing fixes its shoulder origins 410 mm apart and 379 mm above the waist. The landmarks, body shapes and pose assumptions differ. The [follow-up](shoulder-travel.md) checks how a single person's shoulder positions vary with arm movement relative to other trunk markers. We cannot use the difference between these numbers as a correction.

## Evidence limits

- The source was the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. All raised-elbow observations were from clip 01_04. The previous marker and wall checks retained 77 and 84 frames in just two one-second intervals. Another 224 and 206 build-frame pairs failed at least one drawing's wall check. Each of the five main comparisons uses the intersection of valid scenes. The counts are correlated and cannot estimate a real collision rate.
- The prior 50 mm probe measured gaps to marker segments. Here a flag requires the finite path to meet a triangle of the drawn body. The hands rotate from the forearm toward the wrist-to-hand marker direction. There is no independent thumb motion. Open meshes, unobserved motion between samples, line thickness, forces and other equipment remain outside the check.
- The lab marker vectors are transformed into the moving pelvic frame. The script verifies both wrist and hand directions against independently registered world markers. Rigid-part intersection checks are tested against regenerated whole meshes and a second triangle algorithm. Doubling the circumference sampling from 32 to 64 gave 349 and 462 crossings for the combined comparison, with the same denominators.

## Reproduce

Use the [previous study's recordings and quiet traces](torso-routes.md), NumPy, ezc3d and Node.js. Raw tracks stay local. Use fresh output paths.

```sh
python -B -m scripts.reach_paths --original tmp/new-roll --raised tmp/new-raised --output tmp/new-reach.json
python -B -m scripts.reach_paths --original tmp/new-roll --raised tmp/new-raised --resolution 64 --output tmp/new-fine.json
node scripts/test_reach_paths.js
python -B -m unittest scripts.test_reach_paths desk.test_server
```
