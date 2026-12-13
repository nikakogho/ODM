# Would a few shortcuts cover common settings?

**Compare zero shortcuts with three on paper.** Keep independent waist and back selectors in both versions. The three most frequent label pairs, **D5, C5 and D6**, covered 1,503 of 5,428 held-out targets (27.7%). The other 3,925 still take two selections. Both versions retain all 81 possible pairs, including rare combinations. The comparison assumes direct access, perfect recall and no mistakes.

## What the counts mean

Start from blank controls. A shortcut hit counts as one selection. Otherwise the two selectors cost two selections. With presets alone, a miss makes that exact pair unavailable. No allowance is made for finding a shortcut, reading labels or correcting errors.

| Shortcuts | Direct hits | Hit rate across five test folds | Mean selections with fallback | Unavailable with presets alone |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0% | 2.000 | 5,428 |
| 1 | 489 | 7.7–10.2% | 1.910 | 4,939 |
| 3 | 1,503 | 26.6–29.1% | 1.723 | 3,925 |
| 5 | 2,286 | 40.5–43.0% | 1.579 | 3,142 |
| 8 | 3,065 | 55.2–57.5% | 1.435 | 2,363 |
| 17 | 4,731 | 85.8–87.7% | 1.128 | 697 |

One fixed central shortcut, E5, would cover 258 targets. The first counts to reach 50%, 75% and 90% of held-out targets directly were **7, 13 and 19**. These are descriptive thresholds. The [earlier 17-preset count](adjustment.md) of 4,738 reused the records that picked the presets.

## How stable were the rankings?

The single most frequent pair changed between training and test in all five folds. Choosing it in hindsight would add 48 hits. The top three as a set agreed in every fold despite changes in order. At eight shortcuts, only six or seven labels overlapped and hindsight added 107 hits. These are comparisons within the same survey. The [aggregate report](../project/adjustment-shortcuts.json) includes fold counts, list overlaps and all planned alternatives. Its example labels use the full sample for display only.

The [protocol](../work/adjustment-shortcuts-v1/protocol.json) was committed in `a7ecd84f` before running. Within each pinned [ANSUR II source](fit-study.md), eligible rows were hash-ordered and assigned cyclically to five folds. Each training set ranked exact pairs using the other four folds. Each record contributed once to the pooled test counts.

**Range leakage matters.** The existing grid uses the whole survey's extrema. Only the frequency ranking held out records in the main comparison. Refitting both ranges on each training set excluded four test records without clipping and changed the labels of 273 others. The top three then covered 1,474 of 5,424 in-range targets (27.2%). The same 7, 13 and 19 thresholds held. No independent population or actual user was tested.

The next useful comparison is whether shortcuts introduce selection mistakes or missed returns on otherwise identical paper tasks. The synthetic counts cannot establish usability, speed, reach, fit or physical adjustment.

## Recheck

The first command uses the committed aggregate histograms offline. The second regenerates the study from both hash-checked survey files in memory and requires a fresh destination. No individual rows are saved.

```powershell
python -B -m unittest scripts.test_adjustment_shortcuts scripts.test_adjustment_study
python -B -m scripts.adjustment_shortcuts --output shortcut-check.json
```
