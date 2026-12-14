# When does a second size help?

**Check all three recorded dimensions first.** With three virtual groups, only 17 of 5,428 records fell outside their assigned group's ranges. Checking the neighbour across the nearest boundary recovered seven. A broad warning based on proximity to a boundary would have flagged 3,042 records to recover the same seven.

[Size comparison](size-spans.md) | [Panel comparison](panel-spans.md) | [Results](../project/size-choice.json) | [Budget dashboard](http://127.0.0.1:8765/#budget)

## Which records to check again

We used the same five folds as the previous comparison. Four folds set the thigh and back rule and the ranges for waist, thigh and back. We assessed the omitted fold against those frozen ranges. Every record was omitted once.

| Groups | Outside selected ranges | Recovered by the nearest neighbour | Outside every group |
| --- | ---: | ---: | ---: |
| One | 5 | 0 | 5 |
| Two | 11 | 3 | 8 |
| Three | 17 | 7 | 10 |

More groups narrowed some ranges but left more records outside. Five of the 17 three-group misses differed only on waist, which the initial choice ignored. All seven recoverable records matched the neighbour across the nearest cutoff. In a tie we used the lower cutoff. This assumes access to all three recorded dimensions. It does not assess measurement error in the final check, real fit or how to put a harness on.

We also flagged a record whenever changing both selection inputs independently within a given band could change the assigned group. We checked one neighbour per flag, keeping the recorded dimensions unchanged when evaluating the match.

| Three groups | Flagged | Selected misses flagged | Recovered |
| --- | ---: | ---: | ---: |
| ±1 mm | 190 | 0 | 0 |
| ±5 mm | 883 | 5 | 4 |
| ±10 mm | 1,746 | 9 | 6 |
| ±18 mm | 3,042 | 13 | 7 |

The last row is the first whole-millimetre band to recover all seven. The [earlier sensitivity counts](size-spans.md) used cutoffs trained on the entire sample. Here each omitted fold used its own training cutoffs.

## How much would extra stock add?

This separate price illustration keeps the [50 m inventory comparison](line-inventory.md), two priced stock lengths and all three archived drive examples. It charges $319.99 per EXPERT harness using the [archived example](../project/price-inputs.json). One is worn at a time. Nothing equates a catalogue size to one of the virtual groups.

| Harnesses in stock | Priced new items | Including $416.29 already spent | Against historical $2,000 |
| --- | ---: | ---: | ---: |
| One | $1,132.38–1,148.28 | $1,548.67–1,564.57 | $435.43–451.33 left |
| Two | $1,452.37–1,468.27 | $1,868.66–1,884.56 | $115.44–131.34 left |
| Three | $1,772.36–1,788.26 | $2,188.65–2,204.55 | $188.65–204.55 over |

Power, controls, interfaces, site equipment, review and other costs are unresolved. These are incomplete subtotals using old figures. The price of a custom size is unknown. The historical comparison is not a spending authorization. No purchase is proposed.

## Reproduce

The script rechecks the pinned survey and the previous report. It stores aggregate results only.

```sh
python -B -m scripts.size_choice --output tmp/check-choice.json
python -B -m unittest scripts.test_size_choice
```
