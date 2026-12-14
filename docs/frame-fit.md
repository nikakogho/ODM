# Does the fixed frame get in the way?

**Keep the direct links for the next virtual climb.** With the drawings aligned at the simulation joint, no support or line crossed an arm, torso or other body surface at the saved times. The smallest arm gap was **25.2 mm** to the centreline of the upper wall link. The links have zero thickness. We have no measurement of how a physical harness would sit.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results and closest frame](../project/frame-fit.json) | [Straight climbs](fixed-ascent.md) | [Earlier comparison](guided-fit.md)

## What changed the answer?

Each row covers the same 13 drawings. The first two result columns place the drawing at the solver joint. The last moves it to the earlier waist position, about 106 mm lower. Each affected drawing counts once per climb and pose.

| Wearer | Assumed gear | Smallest arm gap with direct links | Belt link crossed an arm, arms low | Upper link crossed an arm, earlier waist with hands in |
| --- | --- | --- | --- | --- |
| 60 kg | 25 kg B | At least 31 mm | 13 | 0 |
| 60 kg | 30 kg | At least 31 mm | 13 | 1 |
| 90 kg | 25 kg B | At least 31 mm | 13 | 1 |
| 90 kg | 30 kg | At least 31 mm | 13 | 2 |
| 120 kg | 25 kg B | At least 31 mm | 13 | 2 |
| 120 kg | 30 kg | 25.2 mm | 12 | 1 |

The closest direct link passed the right arm of the broad-chest drawing at 9.14 seconds with hands in. Standing, arms low and elbows high all reached the 31 mm measurement cap. Across the shared-joint runs, the smallest gap to the wall was 23.6 mm and the lowest foot was 80.7 mm above the ground. At the earlier waist position the tall drawing's foot went as far as 25.1 mm below ground. There is no ground reaction in these runs.

Both direct links start at the upper pull point on each side. The alternative changes only the origin of the lower link to the belt. It crossed low arms in 77 of 78 drawing and climb combinations. Keep that alternative parked. The [earlier 5.3 mm gap](guided-fit.md) included sideways turns and different contact positions. These straight climbs cannot show whether the new frame improves that gap.

## Scope and verification

- The six finer runs use a 0.25 ms integration step. We replayed 3,338 distinct saved times across runs at intervals up to 20 ms. A repeated final state in the 90 kg, 25 kg case counted once. We checked trajectory hashes and reconstructed contact forces, centres of pressure and depths before replay.
- The drawings hold each of four arm poses relative to the upper body. Legs stay fixed relative to the lower body. The drawings do not affect the dynamics. We recovered the two earlier drawing transforms from paired landmarks, checked the old joint offsets and used the midpoint translation and nearest rotation to the mean at 90 kg. There is no independent 90 kg landmark measurement. Moving to the earlier waist position moves the belt roots too.
- The [mesh checks](../scripts/guided_fit.js) include rear supports, free lines, wall links, wall and floor. Only the arm meshes have closed ends for containment tests. Torso and leg checks detect surface crossings. We measured distances to the links and lines only for arms. Doubling mesh resolution from 32 to 64 preserved every drawing's crossing flags and changed the smallest arm gap from 25.36 to 25.21 mm. A separate test checks every arm triangle at the closest saved pose without using the spatial index.
- This leaves motion between samples, changes of pose, frame thickness, carried equipment volume, loaded fit and adjustment open. The next simulation will check whether a slower climb reduces the height overshoot in the lightest case without missing the deadline.

## Reproduce

Use the [six saved ascent pairs](fixed-ascent.md#reproduce) and a new output path. The tests use public data only.

```sh
python -B -m scripts.frame_fit --folder tmp/check-fixed-climb --output tmp/check-frame-fit.json
node scripts/test_frame_fit.js
node scripts/test_guided_fit.js
python -B -m unittest scripts.test_frame_fit scripts.test_guided_fit desk.test_server
```
