# Does the earlier storage span transfer? (#572)

**No.** Across the eight completed virtual runs, the two sides together span at least 1.3770 m and at most 1.3774 m at solver ticks. The [earlier short-body comparison](nine-line-cost.md) used 1.01049 m. Including observations from both rejected tall 120 kg runs raises the lower bound to 1.3791 m. The archive lacks the information to give a comparable full upper bound for those runs.

A single run changes much less than the combined range across wearers. The gap arises mainly because short and tall models start about 0.184 m apart on each side. If the inventory is reset separately for each wearer, the cross-run range and the within-run swing answer different questions. Even the observed tall 120 kg ascent alone exceeds the previous paired swing, reaching 1.01145 m.

## Signed observations

The table shows sampled deployed length per side and each run's largest minus smallest reading. The paired swing doubles that difference because this model is symmetric. The values are in virtual metres. See the [full report](../project/nine-inventory-runs.json) for sample ticks, unrounded values, archive hashes and bounds.

| Drawing, wearer kg | Step ms | Minimum | Maximum | Swing | Paired swing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short 60 | 0.25 | 2.701575 | 3.204607 | 0.503032 | 1.006064 |
| Short 60 | 0.50 | 2.701575 | 3.204607 | 0.503032 | 1.006064 |
| Short 120 | 0.25 | 2.699362 | 3.204607 | 0.505245 | 1.010489 |
| Short 120 | 0.50 | 2.699362 | 3.204607 | 0.505245 | 1.010489 |
| Tall 60 | 0.25 | 2.517459 | 3.020759 | 0.503300 | 1.006600 |
| Tall 60 | 0.50 | 2.517459 | 3.020759 | 0.503300 | 1.006600 |
| Tall 90 | 0.25 | 2.516103 | 3.020759 | 0.504656 | 1.009312 |
| Tall 90 | 0.50 | 2.516103 | 3.020759 | 0.504656 | 1.009312 |
| Tall 120, stopped | 0.25 | 2.515032 | 3.020759 | 0.505727 | 1.011453 |
| Tall 120, stopped | 0.50 | 2.515032 | 3.020759 | 0.505727 | 1.011453 |

## What the archive supports

The [original return comparison](nine-return-matrix.md) and [tall 90 kg addition](nine-mid.md) used the revised 30.51 kg gear model. Each complete archive contains 481 readings at 25 ms intervals through 12 seconds plus 120 more at 100 ms intervals through 24 seconds. Both tall 120 kg records retain the ascent and an absolute reading at 22 seconds. Their projected final states failed the original wall criterion. The intervening return is missing and no data beyond that stop enter this calculation.

These files lack the separate drive angle histories used in #542. Their rotation arrays record body pitch. We reconstruct the initial deployed length from the matched request minus the two ascent ramps totalling 0.5 m, plus signed requested travel at 12 seconds. Subtract signed actual travel from this initial length at each saved time. For completed runs the independent absolute reading at 22 seconds agrees within 1e-10 m. The tests also recover the start from the first request ramp in the stopped runs.

To bound unsaved solver ticks, the [ascent](../scripts/continuous_climb.py) and [return](../scripts/floor_return.py) record maximum absolute tracking error. The smooth requests stay between the fully retracted goal and the initial deployed length. Both the revised reference and the final estimate, when present, lie inside these limits. Widen both limits by the recorded maximum error. This encloses the full completed trajectory, and only the first 12 seconds for stopped cases. Exact intersample extrema remain unknown.

The cross-run paired span uses twice the largest deployed length minus twice the smallest. It measures variation only. The required standing reserve, total physical inventory, fitted volume and costs remain unresolved. No new motion runs or hardware assumptions enter this analysis.

Run `python -B -m scripts.nine_inventory_runs --output tmp/inventory-check.json` with the local motion archives and `python -B -m unittest scripts.test_nine_inventory_runs` to check results.
