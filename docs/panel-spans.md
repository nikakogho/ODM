# Do more base sizes reduce the adjustment required in the drawing?

**Keep one adjustable base as the control and two groups by back waist length as the next alternative.** Using the same measurement for a third group reduced the widest remaining panel range from 90.4% to 86.9%. A third complete stock harness would add $319.99 in the [separate catalogue comparison](size-choice.md). The price of a new custom base is unknown. There is no demonstrated need to buy one.

[Dashboard](http://127.0.0.1:8765/#overview) | [Original groups](../project/panel-spans.json) | [Two groups](../project/panel-split.json) | [Three groups](../project/panel-bands.json)

## What changed after checking the drawing

The [earlier comparison](size-spans.md) minimized variation in waist, thigh and back measurements. We tested those groups against the actual virtual panel shapes, then fitted two and three groups to the same four panel measures. Each entry is the widest within-group span of ideal standing scales as a percentage of that column's one-group span. Lower values indicate less variation.

| Grouping | Upper paths | Hip paths | Upper edges | Hip edges |
| --- | ---: | ---: | ---: | ---: |
| One group | 100% | 100% | 100% | 100% |
| Two by thigh and back | 88.0% | 96.0% | 87.9% | 91.0% |
| Three by thigh and back | 80.2% | 96.0% | 74.2% | 77.9% |
| Two by back waist length | 80.2% | 88.9% | 81.0% | 90.4% |
| Three by back waist length | 77.4% | 81.9% | 71.4% | 86.9% |

The original three groups beat two by back length on both local edge measures. They retained nearly all the hip path spread, reaching 100% in one of five fold checks. The choice depends on which adjustment is physically limiting. We use the widest of the four relative spans because no physical limit has been established yet.

## Method and checks

- We regenerated the previous [panel study](path-menu.md) and survey results before comparing groups on 5,428 matched drawings. Each of two panel families has a separate scale. Within each family we separately minimize the worst percentage error over complete paths and over individual mesh edges. The midpoint of the lowest and highest length ratios gives that optimum. These separate optima can disagree.
- A theoretical two-group lower bound using all four panel scales is 78.2%. We checked all eight opposing corner assignments using the [two-group argument](size-spans.md). This bound gives the selection rule full knowledge of the drawing. It is not a practical sizing rule.
- We tried every distinct cut and pair of cuts for each of six measurements. These were waist circumference, thigh circumference, back waist length, stature and the heights of shoulder and chest above the waist. Measurements tied at a cut stayed together. We minimized the widest relative panel span and preferred more balanced counts in a tie within a measurement. Back waist length won with two groups. With three, it tied shoulder height on the widest span.
- For each of five folds we refitted the measurement and cuts using the other four folds. We froze the assignment rule, then added omitted records to the ranges. The two-group rule selected back length every time, with a worst retained span of 90.4–90.7%. The three-group rule selected back length three times and shoulder height twice. Its worst retained span was 86.9% in every fold.
- Before expanding the ranges, 10 omitted records fell outside at least one of the two path ranges for two groups, versus 17 for three. For local edges the counts were 9 and 16. The same record can fail both. The one-group controls missed five and four respectively. More groups do not automatically improve coverage.

This is standing geometry only. No trial has established a usable adjustment range, how a wearer could set it, a single setting satisfying both measures in motion, or a load-bearing fit. The [motion comparison](ascent-panels.md) kept each pair of standing settings through the 16 poses and checked the separate straight lift.

## Reproduce

The generators need Python, NumPy, Node and the pinned survey sources. Only aggregate results are written. The offline tests compare small instances against exhaustive assignments and verify the archived reports.

```sh
python -B -m scripts.panel_spans --output tmp/check-panel-spans.json
python -B -m scripts.panel_split --output tmp/check-panel-split.json
python -B -m scripts.panel_bands --output tmp/check-panel-bands.json
python -B -m unittest scripts.test_panel_spans
```
