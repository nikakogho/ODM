# What can a published size chart replace?

**Use height and wearer mass to narrow a comparison. Keep the underlying dimensions.** This is a research chart for one type of full-body fall-arrest harness. The term “vest-type” in these studies describes a full-body harness layout. The earlier ODM accessory vest is a different object.

## A chart we could reproduce

Hsiao and colleagues published [two height and mass charts in Figure 5, page 1139, and a mass-only shortcut in section 5.3, page 1141](https://stacks.cdc.gov/view/cdc/187582/cdc_187582_DS1.pdf#page=13). The paper also explains that proprietary manufacturing details were omitted. It estimates that about 15% might need to compare more than one size. That estimate belongs to the paper, not to the calculation below.

We applied both rules to the same [5,428 paired survey records](fit-study.md) in the 60–120 kg range. Each source file used the corresponding chart in the paper. Mass is the measured person's mass. No equipment was added. The calculation tests agreement between rules. These participants never underwent an ODM harness fit assessment.

| Survey file | Records | Definitely different | On a boundary | Could change in sensitivity check |
| --- | ---: | ---: | ---: | ---: |
| Female | 1,495 | 8 | 1 | 8 |
| Male | 3,933 | 81 | 14 | 200 |
| Total | 5,428 | 89 | 15 | 208 |

Omitting stature changed the assigned region for **89–104 records (1.6–1.9%)**, depending on boundary treatment. The sample is concentrated in the middle region, with 4,865 records there. Agreement is easy in a broad group. In the separate sensitivity check we varied height by ±1 cm and mass by ±1 kg at all four corners. This is an illustrative perturbation, with no claim about actual error.

### Variation hidden by the same middle label

Each entry is the 90th minus the 10th percentile within a chart region, in millimetres. These are body measurements, not hardware travel.

| File | Middle labels | Waist | Thigh | Back waist length | Hip breadth | Chest breadth | Chest depth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Female | 1,481 | 220 | 111 | 63 | 56 | 43 | 60 |
| Male | 3,384 | 241 | 117 | 65 | 50 | 42 | 56 |

The [protocol](../work/harness-chart-v1/protocol.json) fixes the paper, domains, comparison and handling of small cells. We inspected the rendered figure to confirm centimetres and kilograms. The [script](../scripts/harness_chart.py) evaluates the signs of the printed logistic exponents with integer arithmetic. The [aggregate table](../project/harness-chart.json) keeps ties, all transitions and spans for groups of 30 or more. None of the eligible records fell outside the plotted ranges.

## Can the model leave a measurement out?

We separately withheld each measurement and predicted it by ordinary least squares on other records. The absolute errors below are in mm at the 90th percentile. About one record in ten has a larger error. These are prediction errors for a survey dimension, with no acceptable error threshold implied.

| Withheld measurement | Mass | Height and mass | Height, mass and other three dimensions |
| --- | ---: | ---: | ---: |
| Waist circumference | 93.13 | 76.11 | 68.59 |
| Thigh circumference | 57.45 | 46.54 | 43.87 |
| Back waist length | 41.25 | 35.99 | 31.81 |
| Chest depth | 28.47 | 23.60 | 22.43 |

The [omission study](../scripts/harness_omit.py) is exploratory. Five folds keep identical measured height and mass together. Each held-out record is scored once using training-only scaling and coefficients. Models pool both files without a sex field. The [output](../project/harness-omit.json) includes medians and file-specific errors. Different predictors could change these results. No models have been trained on actual fit labels.

## What earlier validation means

The [2007 study, pp. 455–458](https://stacks.cdc.gov/view/cdc/186266/cdc_186266_DS1.pdf#page=9) reported 94% and 96% validation accuracy for simple size classification using stature, weight and gender. The authors only included people who passed that harness's fit assessment and directed chart exceptions into the estimation set. These percentages cannot establish the fraction of all people who fit. The same study reported failed fit ratings of 24% and 31% for the two layouts despite selecting the best available size.

A [separate 2009 study, p. 501](https://stacks.cdc.gov/view/cdc/187617/cdc_187617_DS1.pdf#page=5) used upper and lower torso width and depth maxima from scans. The survey's single chest depth or waist breadth is not the same measurement. A [later suspension study](https://stacks.cdc.gov/view/cdc/36882/cdc_36882_DS1.pdf#page=11) reported associations involving torso depths. We retain depth as a sensitivity variable. This gives no numerical limit for climbing.

## Reproduction

From the repository root, with Python and NumPy. Generation reads the two pinned survey files in memory. The tests use synthetic inputs and stored aggregates.

~~~sh
python -B -m scripts.harness_chart
python -B -m scripts.harness_omit
python -B -m unittest scripts.test_harness_chart scripts.test_harness_omit
~~~
