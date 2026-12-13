# How many heights does each set of sizes miss?

**The best two-size combinations in both charts missed the same 403 records below 160 cm.** Adding the third EXPERT size reduced exclusions to 11 records below 150 cm. The third AVAO size added no height coverage. Neither complete chart spans this sample.

These are exclusions by **stature alone**. Every other record remains unresolved. The comparison cannot establish waist or leg fit, reach, adjustment while putting it on, protection or compatibility with the climbing system.

## All 14 combinations

Counts show how many of the 5,428 records fall outside every listed size. Bold marks the fewest exclusions for each number of sizes within each chart. All ties would be retained. There were none within a chart at a given size count.

| AVAO European | Outside | With 10 mm inset | EXPERT 3D STANDARD | Outside | With 10 mm inset |
| --- | ---: | ---: | --- | ---: | ---: |
| 0 | 1,395 | 1,690 | S | 3,410 | 3,597 |
| 1 | **1,346** | 1,614 | M/L | **1,395** | 1,690 |
| 2 | 3,276 | 3,498 | XL | 3,276 | 3,497 |
| 0 + 1 | 712 | 912 | S + M/L | 1,003 | 1,199 |
| 0 + 2 | **403** | 510 | S + XL | 1,258 | 1,666 |
| 1 + 2 | 1,037 | 1,212 | M/L + XL | **403** | 509 |
| 0 + 1 + 2 | **403** | 510 | S + M/L + XL | **11** | 18 |

**The gap matters.** EXPERT S and XL together miss 1,247 records strictly between 170 and 175 cm, plus 11 below 150 cm. Counting only the outermost endpoints would hide that gap.

The optional sensitivity column moves each end of each size interval inward by 10 mm before combining the sizes. The same combinations still minimise exclusions. This hypothetical change tests dependence on endpoints. It has no manufacturer or safety significance.

## Source and method

- [Petzl AVAO European Version](https://www.petzl.com/INT/en/Professional/Harnesses/AVAO-European-Version), References, stature in cm. Size 0 spans 160–180, size 1 spans 165–185 and size 2 spans 175–200.
- [Singing Rock EXPERT 3D STANDARD](https://es.singingrock.com/data/downloads/katalogove_listy/kl_w0078d_expert_3d_standard_en.pdf), W0078DR/DB, May 2024 sheet, page 1, dimension C in cm. S spans 150–170, M/L spans 160–180 and XL spans 175–205.
- The [existing survey comparison](fit-coverage.md) supplies the pinned ANSUR II files and measured mass filter of 60–120 kg inclusive. Heights range from 144.7 to 199.3 cm. This military sample cannot establish population coverage.

Each recorded height in millimetres counts once per subset. Both endpoints are included, overlapping intervals count only once and gaps remain excluded. The script verifies the survey hashes in memory and saves [aggregate counts](../project/harness-height.json) only.

```powershell
python -B -m scripts.harness_height --output project/harness-height.json
python -B -m unittest scripts.test_harness_height scripts.test_fit_coverage
```
