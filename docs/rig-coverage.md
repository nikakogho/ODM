# Do the smaller examples represent the whole survey?

**The closer shoulder drawing still showed a crossing in 3,338 of 5,428 cases (61.5%) in at least one of two poses.** Standing alone flagged 3,087 cases. Raising the right knee exposed 251 additional cases. Keep the standing chest and thigh bands in view alongside the moving shoulder strips.

Each drawing uses measurements from one paired survey record. We scored the same record standing and in the [pooled right-step pose](rig-poses.md). There were 2,259 cases flagged only while standing, 828 in both poses and 251 only on the step. Neither drawing showed a flag for the remaining 2,090 records. This result cannot establish physical fit.

## Where the crossings occurred

| At least one crossing | Standing | Right knee raised |
| --- | ---: | ---: |
| Connecting panel against body | 12 | 0 |
| Primary band against body | 2,026 | 1,026 |
| Left and right thigh bands against each other | 1,830 | 117 |
| Any of the checks, counting each drawing once | **3,087** | **1,079** |

The categories overlap. Standing, the chest band crossed the body in 1,839 drawings. During the step, the right thigh band crossed it in 998. Each shoulder strip had 25 crossings per pose. No self-crossings, crossings between distinct connecting panels or degenerate surfaces were flagged. The [band check](rig-bands.md) includes the opposing thigh bands specifically. It does not score every possible band-to-band or panel-to-band interaction.

## How the result varies by measured mass

| Mass in kg | Records | Standing | Right step | Either pose | Share |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60–64.9 | 497 | 207 | 29 | 221 | 44.5% |
| 65–74.9 | 1,404 | 661 | 143 | 714 | 50.9% |
| 75–84.9 | 1,469 | 817 | 200 | 866 | 59.0% |
| 85–94.9 | 1,121 | 721 | 256 | 773 | 69.0% |
| 95–104.9 | 613 | 422 | 238 | 476 | 77.7% |
| 105–114.9 | 266 | 211 | 168 | 236 | 88.7% |
| 115–120 | 58 | 48 | 45 | 52 | 89.7% |

Among the middle 40th–60th stature percentiles, 692 of 1,114 records were flagged (62.1%). At 79–81 kg, 179 of 300 were flagged (59.7%). These two comparisons overlap the table. The smallest reported group has 58 records. Exact endpoints are too sparse to report separately.

Mass groups organise the results. The drawing engine only receives body dimensions. Differences across groups cannot establish a causal effect of mass or a population failure rate. The survey is a military sample. The [body shapes](rig-profiles.md), [arm widths](rig-arms.md) and [thigh sections](body-sections.md) all rely on assumptions.

## Edge changes and reproduction

Standing defines each drawing's own panel reference. The maximum edge change was zero even in standing drawings with crossings. For the right step, peak lengthening across the six panels had a median of 40.70%, a 95th percentile of 57.69% and a maximum of 100.07%. Peak shortening was 35.70%, 46.26% and 72.58% respectively. These are geometric changes from standing, with no material model. They are reported separately from the crossing flags.

The [survey runner](../scripts/rig_coverage.py) verifies the pinned files, all 81 waist and back grid counts and the 13 prior example profiles. Three [Node workers](../scripts/rig_coverage.js) use the full shaped-band inspection with shoulder direction −1. Each uses the same standing reference for both poses, with the model defaults of 12 passes, ratio 1.2 and resolution 28. No survey records or individual results are saved. The [aggregate output](../project/rig-coverage.json) uses nearest-rank percentiles and records the model inputs. Run a repeat to a fresh path.

```powershell
python -B -m unittest scripts.test_rig_coverage
node --test scripts/test_rig_coverage.js
python -B -m scripts.rig_coverage --output tmp/rig-coverage-repeat.json
```
