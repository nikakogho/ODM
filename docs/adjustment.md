# Can a single size selector represent waist and back length together?

**Follow-up** · The [shortcut study](adjustment-shortcuts.md) compares shortcuts alongside independent selectors. The [digital trial](adjustment-trial.md) hides feedback until both rounds are complete.

**Keep separate waist and back controls as the first concept.** Compare them against one list of common presets. The tradeoff is one more control versus leaving some combinations out. This is a paper and software prototype of the controls. Physical fit is unknown.

[Try the controls locally](http://127.0.0.1:8765/#controls) · [A4 tabletop sheet](../desk/adjustment-sheet.svg) · [Aggregate counts](../project/adjustment.json)

## What the selector can represent

Consider two targets from the nine-level study. C6 occurs in 301 profiles and D4 occurs in 277. Going from C to D increases the waist label while the back label falls from 6 to 4. A single selector that only increases both labels cannot include both targets in any order. A preset list can include both.

Each cell in this table counts original profiles whose **pair of labels** is available. The 5,428 profiles come from the [ANSUR II comparison](fit-study.md). The population and measurement limits of that study still apply.

| Levels per axis | Distinct pairs observed | Linked stops | Best increasing path | Same number of unrestricted presets | Independent |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 19 | 9 | 4,682 | 5,268 | 5,428 |
| 9 | 54 | 17 | 3,147 | 4,738 | 5,428 |
| 17 | 169 | 33 | 1,806 | 3,396 | 5,428 |

Two independent nine-position controls have 81 combinations by construction. Their exact label coverage comes from this extra freedom. A single control with enough arbitrary presets could also represent every observed pair. We have no evidence that either interface is easier to operate.

## Method and strongest counterexample

For each axis, place equally spaced labels from the observed minimum to maximum. Assign the nearest label, rounding midway values up. A letter denotes waist circumference and a number denotes back waist length. Both measurements come from the same record. The grid contains counts only.

The linked control can keep one label fixed as it increases the other. On a grid of side N, any such path can be extended to 2N−1 unit steps including the start, without losing observations. For each cell the algorithm adds its count to the larger of the two predecessor scores. The path to the last corner therefore covers the most observations possible under this rule. An independent enumeration of all 12,870 nine-level routes confirmed the maximum. The unrestricted comparator takes the same number of most frequent cells with row-first tie breaking.

All alternatives were evaluated on the same records used to define them. These are descriptive upper bounds on this sample. Neither the dial spacing nor exact label matching has a physical basis. Allowing an error of one mark in each direction would put 5,366 of 5,428 records within reach of the fixed nine-level linked path. At five levels that relaxation reaches all 5,428. We have no basis for accepting that much error. The choice could change if measured fit sensitivity is low.

## What to test next

The paper sheet compares the linked and separate controls with identical target pairs. Three targets are impossible on the linked strip by design. Record these separately from selection errors. Only compare repeatability on targets available to both. The digital version also includes the 17 unrestricted presets. No wearer measurements are requested or saved.

The next useful observations are incorrect returns to the same pair, adjustment reach and the effect of clothing. The paper study only addresses the first. The [chart audit](fit-coverage.md) separately checks stature. None of these results establish real equipment travel, comfort, load capacity or suitability for lifting.

## Reproduction

From the repository root, the first command verifies the same two survey files used by the original study. The remaining commands run offline.

```powershell
python -B -m scripts.adjustment_study --output project/adjustment.json
python -B -m scripts.adjustment_sheet
python -B -m unittest scripts.test_adjustment_study
```
