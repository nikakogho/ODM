# Which surfaces cross in the extended curve?

**The front panels cross the trunk. The left hip crosses parts of the arm.** Every one of the 65 self-crossings occurred on the left hip. Those folds appeared only in the longer relaxation runs. Fewer passes reduced crossings but increased the largest changes in hip edge lengths.

## Surface pairs at 48 passes

The [original population result](rig-population.md) reproduced across all 8,606 combinations of 13 synthetic profiles and 662 samples from two recordings of one performer. The 227 scenes with body crossings split into 167 involving a front panel and 60 involving a hip panel. None involved the back. The 65 scenes with a panel crossing itself were separate from those 227.

| Panel | Scenes crossing the body | Body surfaces crossed | Scenes with a self-crossing |
| --- | ---: | --- | ---: |
| Left front | 106 | Trunk 106 | 0 |
| Right front | 152 | Trunk 152 | 0 |
| Left hip | 46 | Left hand 44, forearm 37, thumb 28 | 65 |
| Right hip | 14 | Right thigh 12, pelvis 3, right forearm 2 | 0 |

One scene can involve both front panels, and a single panel can cross several body surfaces. The arm findings depend on the drawn hand and thumb geometry and the orientation proxies in the [pose study](rig-poses.md). The recordings contain no measured panel motion.

## Do additional passes remove the hip failures?

Each row starts from the same initial drawings. A failure here means either hip panel crosses a body surface or itself. The last two columns are worst changes in drawn hip edges relative to the standing reference.

| Passes | Body crossings | Self-crossings | Failures | Removed vs 48 | Added vs 48 | Lengthening | Shortening |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 40 | 0 | 40 | 86 | 1 | 21.51% | 56.15% |
| 12 | 41 | 0 | 41 | 84 | 0 | 31.59% | 21.73% |
| 48 | 60 | 65 | 125 | 0 | 0 | 27.37% | 8.05% |
| 96 | 62 | 71 | 133 | 2 | 10 | 26.30% | 7.94% |

At 12 passes all 41 remaining crossings involved the hand, thumb or forearm. The extra folds at 48 and 96 occurred in both clips. This isolates a sensitivity to how long the drawing algorithm runs. The results establish neither convergence nor an optimal pass count.

## Reproduction

The [Python comparison](../scripts/rig_failures.py) uses the [same schedule](rig-replay.md) and checks the primary totals against each recorded profile and clip. The [Node worker](../scripts/rig_failures.js) audits all six panels at 48 passes and both hip panels at 0, 12 and 96. For each flagged panel it repeats the [surface intersection test](../scripts/rig_audit.js) against each body part separately. This checks sampled surfaces only. It omits containment, mere touching and motion between samples. Only [aggregate results](../project/rig-failures.json) are saved.

Run `python -B -m unittest scripts.test_rig_failures` for offline checks. With Node, NumPy and ezc3d, `python -B -m scripts.rig_failures --output tmp/rig-failures-repeat.json` repeats the comparison with three workers. If ezc3d is installed only in the cache, first set `$env:PYTHONPATH='tmp/pose-study'` in PowerShell.
