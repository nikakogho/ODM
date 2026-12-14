# Do the two time steps agree on peak tension?

**Yes. The largest difference was 0.032 N against the existing 2 N tolerance.** Both 120 kg cases meet all five time-step checks. In the disturbed case, the smaller contact still carried only 8.60% of the total reaction at its lowest share. Both time steps therefore fail the separate 10% contact criterion.

| 120 kg case | Peak at 0.5 ms | Peak at 0.25 ms | Absolute difference | Rise difference |
| --- | ---: | ---: | ---: | ---: |
| Quiet | 915.95516 N | 915.92352 N | 0.03164 N | 0.00382 mm |
| Disturbed | 916.01533 N | 915.98350 N | 0.03183 N | 0.00381 mm |

The [earlier comparison](carried-balance.md) omitted peak tension from both reduced records. The original raw retained-equipment runs were unavailable locally. The [replay](../scripts/carried_peak.py) repeated only these four unoccupied cases with the same 62.143 kg moving equipment assumption, mass allocation, equilibrium calculation and disturbance. After the original solver and reducer finished, it copied the solver's `maximum_tension_n`. The [kernel](../simulation/src/odm_sim/stage12a2_owned_kernel.py) tracks the highest individual line tension across the initial state and subsequent step evaluations. The reported number comes directly from this accumulator.

Every [new record](../project/carried-peak.json) matched its archived [coarse](../project/carried-step.json) or [fine](../project/carried-balance.json) counterpart by digest, including frame and trajectory hashes, controls and failed checks. The digest excludes elapsed wall time and the earlier coarse record's derived comparison. The [original pair test](../scripts/contact_passive.py) checks common inputs, matching terminal states and faults, numerical residuals, rise within 2 mm and peak difference within 2 N. Its mission flag covers completion separately from the contact criterion. Agreement here is limited to these two step sizes and these model inputs. It provides no evidence of physical performance.

Run `python -B -m unittest scripts.test_carried_peak` for offline checks. Reproduction requires the original 120 kg starting archives for both steps in `tmp/span-motion-v1`. Use `python -B -m scripts.carried_peak --output tmp/carried-peak-repeat.json` with a fresh output path. The four cases run in parallel within the original 600-second limit each.
