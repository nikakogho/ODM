# What the 16 poses miss

**The pose library understates the extremes.** In 53 of 662 sampled frames, at least one edge in the virtual panels lengthened more than in any of the 16 median poses. Four sampled scenes showed a panel crossing itself. None of the medians did. Keep the poses for browsing and report the frame results alongside them.

| Maximum edge change from the standing drawing | 16 medians | 662 sampled frames | Sampled 95th percentile | Frames above the library maximum |
| --- | ---: | ---: | ---: | ---: |
| Lengthening | 70.86% | 86.00% | 74.75% | 53 |
| Shortening | 26.01% | 33.59% | 27.75% | 58 |

Both extremes occurred on the left back panel in the right-step group of 01_02. This clip contributed 49 of the 53 lengthening exceedances and 55 of the 58 shortening exceedances. The percentages describe changes in drawn mesh edges. No material response was measured.

## Comparing the same mix of movements

Each sampled frame was paired with the median of its original group. This weights the medians by how often the sampled movements occurred. Counts below indicate at least one panel crossing the body surface.

| Clip | Valid samples | Sampled crossings | Matched median crossings | Sample only | Median only |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01_02 | 313 | 247 | 190 | 58 | 1 |
| 01_04 | 349 | 218 | 176 | 65 | 23 |
| Both | 662 | 465 | 366 | 123 | 24 |

Three self-crossing scenes came from 01_02 and one from 01_04. The [surface checks](../scripts/rig_audit.js) found no crossings between distinct panels or degenerate faces. These checks exclude containment, mere touching and movement between samples.

## Additional layouts on the same sample

The first result above uses the original continuous panels. The guided variant pushes interior points outward toward the trunk contour while keeping panel ends fixed. The floating variant allows this correction at the lower end too. A drift counts when any lower-end point moves more than 10⁻⁷ drawing units from its prescribed position. Rows count scenes, so a single scene can appear in several columns.

| Layout | Body crossings among 16 medians | Body crossings among 662 samples | Self-crossing samples | Samples with lower-end drift | Peak lengthening |
| --- | ---: | ---: | ---: | ---: | ---: |
| Continuous | 12 | 465 | 4 | 0 | 86.00% |
| Guided | 3 | 137 | 66 | 0 | 86.59% |
| Floating | 0 | 13 | 95 | 177 | 86.59% |
| Waist curve | 3 | 127 | 4 | 0 | 48.29% |
| Extended curve | 0 | 11 | 4 | 0 | 77.78% |

**Floating looked clear of the body in all 16 median poses.** The sampled frames revealed crossings on the left back (6), right back (3), left hip (3) and right hip (1). The right front crossed itself in 71 samples and the left front in 61. These counts overlap. The largest lower-end drift was 11.37 drawing units at the right front, compared with 5.05 across the medians. Guided kept the ends fixed but still crossed the body at the right front in 112 samples and the left front in 110. In both variants the left back had the largest edge changes.

The waist curve changes the standing reference and the upper panel drawing. It reduced peak lengthening but increased peak shortening to **43.68%** at the left front. The right back crossed the body in 104 samples and the left back in 98. The four self-crossings were all at the left hip. Its 16 poses missed 52 samples above their maximum lengthening and 64 above their maximum shortening.

**Extending the curve removed every sampled back crossing, at the cost of larger edge changes.** The left back reached 77.78% lengthening during a right step. The 16 medians peaked at 39.81%, exceeded by 56 samples. The medians showed no body or self-crossings. Actual samples still showed body crossings at the right front (6), left front (3), left hip (3) and right hip (1), plus four left-hip self-crossings. No lower end drifted. This follow-up used the same recordings that suggested the change.

## Scope and reproduction

The [sampler](../scripts/rig_replay.py) takes every twelfth original frame starting at index zero, or 10 samples per second. It skipped 50 of 363 scheduled frames in 01_02 and 10 of 359 in 01_04 due to missing markers. The full [pose groups](rig-poses.md) were reproduced exactly before sampling. All 16 appeared. Each sampled orientation comes from the same marker proxies, so this comparison tests the effect of summarizing those movements. It uses one performer and the same clips that defined the groups.

The [replay](../scripts/rig_replay.js) runs all five layouts on the [middle synthetic profile](rig-profiles.md), with ratio 1.2, 48 passes where relaxation applies and body resolution 28. It compares each pose independently to its layout’s standing reference. There is no force or fabric model. Frame directions pass through memory only. The [saved results](../project/rig-replay.json) contain aggregates and source digests. Tests compare numerical results separately from historical fingerprints of the evolving viewer code.

Run `python -B -m unittest scripts.test_rig_replay` for checks. With Node, NumPy, ezc3d and both local CMU clips this includes exact reproduction. If ezc3d is installed only in the local cache, first set `$env:PYTHONPATH='tmp/pose-study'` in PowerShell. For a new result use `python -B -m scripts.rig_replay --output tmp/rig-replay-repeat.json`.
