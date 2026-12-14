# Does the result hold between sampled frames?

**The rotation-only drawing reduced relative panel movement in all 94,224 paired comparisons.** Neither drawing overlapped the body or harness surfaces in these frames. Both clips met the two criteria of lower 95th-percentile movement and zero newly overlapping cases. Each of the 13 profiles had a lower 95th percentile in each clip.

| CMU clip | Extra complete frames | Paired comparisons | Torso p95 | Rotation only p95 | Largest rotation-only result |
| --- | ---: | ---: | ---: | ---: | --- |
| 01_02 | 3,415 | 44,395 | 24.09% | 21.08% | 27.09%, heavy profile, frame 3830 |
| 01_04 | 3,833 | 49,829 | 18.82% | 15.92% | 22.12%, heavy profile, frame 1726 |

Movement is the root mean square distance of 70 interior back-panel points from their standing locations, measured in the drawing's moving block frame and expressed as a percentage of block height. Results use the same nearest-rank 95th percentile as the [original comparison](../scripts/fixed_motion.py). A case counts once if either block intersects any included body, panel or main band surface. The paired count checks for newly intersecting cases even if others clear.

The [frame selection](../scripts/fixed_between.py) uses the original zero-based recording clock. Of 8,644 frames, 734 lacked required marker data. The every-twelfth schedule already covered 662 complete frames. We crossed the remaining 7,248 with all 13 profiles and held block size fixed. No frames were interpolated. The smallest improvement was only 0.0334 percentage points in clip 01_02, frame 1361, on the smaller-longer profile.

The [rotation estimate](../desk/fixed.js) uses the four endpoints of the same pair of back strips whose interiors are scored. Each pose has a separate estimate with no time lag or constraint on how fast it changes. The two clips come from one performer, and nearby frames and reused poses are correlated. This checks sensitivity to the sampling schedule within a drawing. It cannot validate real movement, continuous clearance between recorded instants, or fit across users.

The [aggregate results](../project/fixed-between.json) include profile breakdowns, source digests and frame offsets. The clips come from CMU Graphics Lab motion capture, subject 01, NSF EIA-0196217. With the pinned pose-study dependencies available, run `python -B -m unittest scripts.test_fixed_between` for controls or `python -B -m scripts.fixed_between --output tmp/fixed-between-repeat.json` for the four-worker replay using a fresh output path.
