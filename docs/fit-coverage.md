# Can one published size cover the sample?

**Every single size examined misses some measured heights.** The broadest option, TARZAN ECONOMIC UNI, excludes 11 of 5,428 records. Even all three AVAO sizes together exclude 403. Keep a second size in the comparison. Its value depends on waist and leg dimensions that the charts do not define precisely enough to verify.

These products are sizing references only. This comparison establishes neither suitability for ODM nor physical fit.

## What the charts can rule out

The 60–120 kg records span 144.7–199.3 cm in measured stature. An exclusion means the recorded stature is outside every applicable published interval. All remaining profiles are unresolved because the two circumference measurements cannot be matched exactly. Sizes overlap, so each catalogue total counts a profile once.

| Manufacturer and size | Stature, cm | Excluded | Unresolved |
| --- | ---: | ---: | ---: |
| [Petzl AVAO European](https://www.petzl.com/INT/en/Professional/Harnesses/AVAO-European-Version) 0 | 160–180 | 1,395 | 4,033 |
| AVAO 1 | 165–185 | 1,346 | 4,082 |
| AVAO 2 | 175–200 | 3,276 | 2,152 |
| **AVAO, any size** | **160–200** | **403** | **5,025** |
| [Singing Rock TARZAN ECONOMIC](https://www.singingrock.com/tarzan-economic) UNI | 150–200 | 11 | 5,417 |
| TARZAN ECONOMIC S | 110–150 | 5,416 | 12 |
| **TARZAN ECONOMIC, either size** | **110–200** | **0** | **5,428** |

At exactly 60 kg, AVAO excludes one of five profiles and TARZAN ECONOMIC excludes none. At exactly 120 kg both catalogues leave the two profiles unresolved. These sparse endpoints and the military sample cannot support a general population claim. The [aggregate data](../project/coverage.json) also report the two source files separately. Of the 403 AVAO exclusions, 375 occur in the female file (1,495 eligible) and 28 in the male file (3,933 eligible).

## Measurement audit

The [Army handbook](https://github.com/jocimarcan/antopometric-database/blob/4ca9fd8286420e3ad6931c8651c71859ada38ac2/ANSURII-TR11-017.pdf) defines the measurements in sections 6.4.76, 6.4.88 and 6.4.79. The [Army data dictionary](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx) distinguishes measured values from self-reported height and weight.

| Survey field | Comparison with the charts |
| --- | --- |
| `stature` | Standing surface to crown. Direct dimensional match to Petzl stature and [Singing Rock dimension C](https://www.singingrock.com/data/downloads/katalogove_listy/KL_W0059_TARZAN_ECONOMIC_EN.pdf). Metric limits inclusive, no rounding of individual records. |
| `waistcircumference` | Horizontal at navel level. Neither belt chart establishes that exact plane for the waist measurement. |
| `thighcircumference` | Right thigh at the gluteal fold. Neither leg chart establishes the same plane, posture or bilateral agreement. |
| Back waist length, shoulder breadth, chest circumference and hip breadth | No corresponding limits in either chart. The [first study](fit-study.md) cannot be scored across all five dimensions. |

## Sensitivity only

Substituting the navel and upper-thigh measurements for the two unknowns produces **2,209** AVAO and **5,017** TARZAN ECONOMIC joint matches. This requires all three dimensions of one person to fall inside **one common size**. Allowing a different size for each dimension would add 1,185 spurious AVAO matches and 333 for TARZAN ECONOMIC.

The smaller TARZAN ECONOMIC size closes the 11 stature gaps but adds zero joint matches under these assumptions. Neither catalogue matches either 120 kg record in this sensitivity check. These outcomes depend on the substitutions and leave the exact exclusions above unchanged.

The next useful evidence is a consistent definition of each circumference and adjustment range. Until then, keep the wide single size and two overlapping sizes as hypotheses. Independent adjustment at donning, reach and repeatability remain untested.

## Reproduce

The [analysis](../scripts/fit_coverage.py) uses the [same pinned files and checksums](../scripts/fit_study.py). It filters measured mass in tenths of a kilogram, reads survey records in memory and saves only counts, measurement ranges and chart inputs. The chart values are a manual snapshot from 13 December 2026. The tests run offline.

```powershell
python -B scripts/fit_coverage.py --output project/coverage.json
python -B -m unittest scripts.test_fit_coverage
```
