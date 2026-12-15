# Which models finished with wall support?

**Three of four combinations finished with wall pressure throughout the last second.** Both tall 120 kg attempts stopped before that second. Replaying them with the flat stance alone kept the feet loaded, with zero wall force throughout the final second. The two original stops remain failures under the original rule.

[Results](../project/nine-return-matrix.json) | [Cross-check](../scripts/nine_return_matrix.py) | [Short models](nine-row-motion.md) | [Tall models](nine-tall.md) | [Separate floor test](nine-tall-flat.md)

## Compare the same equipment

Each model carries 30.51 kg in the revised row layout. The rear plane is 155 mm on the short drawing and 160 mm on the tall one. The two numbers in each column correspond to 0.25 and 0.50 ms time steps in that order. Time off the floor adds up every interruption after first touch, through the recorded end. Wall force is the minimum over the final second of a completed run.

| Drawing and wearer | Recorded end | Time off floor (ms) | Minimum wall force (N) |
| --- | ---: | ---: | ---: |
| Short 60 kg | 24 s | 34 / 33 | 21.22 / 21.19 |
| Short 120 kg | 24 s | 59 / 58.5 | 12.73 / 12.72 |
| Tall 60 kg | 24 s | 31.75 / 31 | 18.06 / 18.04 |
| Tall 120 kg | 22 s | 54.25 / 54 | Unobserved |
| Tall 120 kg, separate flat stance | 24 s | 54.25 / 54 | 0 / 0 |

The replay continued from the same approach. It lost wall pressure, briefly regained it and lost it again by 22.768 s. Both foot edges stayed loaded at every sample in the last second. The simulated lines still carried tension. This was no test of unsupported standing. Across the ten runs the feet briefly left the floor after landing, regardless of how the final stance was classified.

## Decision

Keep wall support and foot support as separate results. The next motion check should determine whether the same return rule gives a consistent outcome across intermediate wearer masses on the tall drawing. Preserve the two time steps and test the unmodified rule first. Two drawings cannot establish population coverage or a working adjustment. The moving equipment and the priced equipment still differ. All results are virtual.

## Reproduce

Generate the two short folders using [the earlier motion runs](nine-row-motion.md#reproduce), then generate the two tall folders with [the separate flat stance test](nine-tall-flat.md#reproduce). The cross-check requires the ten exact raw recording hashes and verifies the final-second sample counts. Use a fresh output path.

```shell
python -B -m scripts.nine_return_matrix --short60 tmp/row-repeat --short120 tmp/heavy-repeat --tall tmp/tall-repeat --flat tmp/tall-flat-repeat --output tmp/return-matrix-repeat.json
python -B -m unittest desk.test_server.DeskTests.test_return_matrix scripts.test_nine_tall_flat
```
