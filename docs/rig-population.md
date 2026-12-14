# Does the extended curve work across builds?

**Each of the 13 builds showed a panel crossing the body and a panel crossing itself at different times.** The right front crossed the body most often. All 65 self-crossings were at the left hip. Keep these regions visible in the motion comparison. Neither back panel crossed the body, but the largest edge lengthening occurred at the left back on every build.

This replay combines the [13 aggregate builds](rig-profiles.md) with the [same 662 sampled poses](rig-replay.md) from one performer. The 8,606 combinations are stress cases. They cannot estimate a population failure rate.

## Where the drawings disagree

Each row covers 662 frames. Counts are frames with at least one crossing of that kind. Multiple panels in a frame count once. No frame on the same build had both kinds.

| Build | Body crossings | Self-crossings | Peak edge lengthening | Peak shortening |
| --- | ---: | ---: | ---: | ---: |
| Middle height | 11 | 4 | 77.78% | 43.68% |
| Smaller waist, shorter back | 3 | 3 | 61.94% | 42.91% |
| Smaller waist, longer back | 2 | 1 | 60.32% | 40.48% |
| Middle waist, smaller thigh | 24 | 1 | 84.72% | 42.37% |
| Larger waist, shorter back | 31 | 8 | 100.54% | 48.35% |
| Larger waist, longer back | 41 | 5 | 92.18% | 45.73% |
| Middle waist, larger thigh | 8 | 8 | 74.99% | 47.06% |
| Shorter | 27 | 9 | 89.43% | 51.18% |
| Taller | 7 | 2 | 72.82% | 42.59% |
| Lighter | 5 | 4 | 66.19% | 43.87% |
| Heavier | 40 | 8 | 96.18% | 46.43% |
| Broader hips relative to chest | 21 | 9 | 90.96% | 48.43% |
| Broader chest relative to hips | 7 | 3 | 72.65% | 42.09% |
| **All combinations** | **227** | **65** | **100.54%** | **51.18%** |

The last two builds have median masses within 0.2 kg of each other, yet one had 30 scenes with crossings and the other had 10. They differ in several dimensions, so this comparison cannot isolate the effect of hip or chest width.

**Multiple builds often showed crossings in the same frame.** Of the 662 sampled times, 57 showed a crossing on at least one build, including three on all 13 builds. Only two involved a single build. Clip 01_02 contributed 219 of the 292 affected combinations. Clip 01_04 contributed 73.

The right front crossed the body in 152 combinations, left front in 106, left hip in 46 and right hip in 14. These counts overlap. The largest edge changes were both in the right-step group of 01_02. The left back more than doubled an edge on the larger-waist, shorter-back example. The right front had the largest shortening on the shorter example. No distinct panels crossed each other. No degenerate faces or lower-end drift were flagged.

## Scope and reproduction

The [sampler](../scripts/rig_population.py) retains every twelfth original frame from index zero when all required markers are available. Of 722 scheduled frames, 50 were omitted in 01_02 and 10 in 01_04, leaving 313 and 349 respectively. The [worker](../scripts/rig_population.js) uses the extended curve (`wrap`), 48 passes, ratio 1.2 and resolution 28. Each build uses its own standing reference. Each pose is evaluated independently. The middle build reproduced the earlier replay totals by recording and region.

These [surface checks](../scripts/rig_audit.js) exclude mere touching, containment and movement between samples. The edge changes concern drawn geometry. They do not measure fabric response, pressure, fit or protection. All builds reuse the two clips that informed the drawing.

Three Node workers process the poses in memory. Only [aggregate results](../project/rig-population.json) are retained. With NumPy, Node, ezc3d and the two local recordings, the tests include a complete numerical repeat. If needed for the local cache, set `$env:PYTHONPATH='tmp/pose-study'`. The optional export requires a fresh path.

```powershell
node --test scripts/test_rig_population.js
python -B -m unittest scripts.test_rig_population
python -B -m scripts.rig_population --output tmp/rig-population-repeat.json
```
