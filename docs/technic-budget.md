# Three sizes at a lower partial cost

**Three TECHNIC standard harnesses cost $115.01 less than two EXPERT 3D standard harnesses.** In the same sample of 5,428 heights, the larger selection reduces exclusions from 403 to 11. The gain comes from adding the small size. The two products have identical published height ranges for corresponding sizes.

[Compare on the dashboard](http://127.0.0.1:8765/#budget) · [Recorded catalogue data](../project/technic-inputs.json) · [All nine price comparisons](../project/technic-budget.json)

## What the budget buys

The [US listing for TECHNIC standard](https://singingrock-usa.com/activities/ntn22731-singing-rock-technic-harness.html) showed $174.99 each for S, M/L and XL on December 15, 2026, items 449381–449383. This is the standard buckle version W0063BB. All other figures use the [December 14 inventory](fit-budget.md) with the regular 200 ft stock price, two example drives, one pack, two limiter allowances and the same holding pair. Count all purchased sizes, with one worn at a time. No availability, delivery, tax or complete installed price has been confirmed.

| Harness stock | Heights outside | Harnesses only | Listed new costs | With $416.29 paid | To about $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TECHNIC M/L | 1,395 | $174.99 | $1,670.99 | $2,087.28 | $912.72 |
| TECHNIC M/L and XL | 403 | $349.98 | $1,845.98 | $2,262.27 | $737.73 |
| TECHNIC S, M/L and XL | 11 | $524.97 | $2,020.97 | $2,437.26 | $562.74 |
| EXPERT M/L and XL | 403 | $639.98 | $2,135.98 | $2,552.27 | $447.73 |
| EXPERT S, M/L and XL | 11 | $959.97 | $2,455.97 | $2,872.26 | $127.74 |

Three TECHNIC sizes with the holding pair put the partial total $437.26 above the preferred $2,000. The third size costs $174.99 beyond the two TECHNIC sizes and removes 392 height exclusions. The $562.74 left to the approximate stretch figure still has to cover all omissions. The [holding example](stop-cost.md) has no verified stopping performance in this application. Replacing that allowance instead of adding another pair leaves $862.46 for stopping and every other missing cost.

## Why we can reuse the height counts

The [manufacturer chart](https://www.singingrock.com/technic) and [October 2026 sheet](https://www.singingrock.com/data/downloads/katalogove_listy/KL_W0063BB_TECHNIC_STANDARD_EN.pdf#page=1) give stature ranges of 150–170, 160–180 and 175–205 cm. The calculation checks equality of all six endpoints against the [archived EXPERT comparison](harness-height.md) before using its counts. The other 5,417 records remain unresolved. The [measurement audit](fit-coverage.md) explains the uncertainty about waist and leg measurement locations. There is no evidence that this chart ensures loaded fit, comfort or adjustment for everyone.

We also checked the [CAMP Golden Top Plus 092111 sheet](https://www.camp.it/api/GetSystemResource/211/092111#page=1). Its D measurements do not represent full stature, so we did not score them as standing height. The earlier TARZAN comparison remains a separate sizing reference.

## What the weight comparison leaves open

Singing Rock lists 1.725 kg for TECHNIC M/L. The corresponding EXPERT estimate used 2.110 kg. Replacing that single worn mass reduces the [partial estimate](joint-cost.md) by 0.385 kg. With the earlier 2.5 kg battery allowance and holding example this gives 25.18 kg before missing parts. The other two worn masses remain unknown. No simulation has been rerun with a different distribution.

The October sheet gives a 150 kg rating. The cited [EN 813:2008 definition, section 3.9](https://cdn.standards.iteh.ai/samples/21593/569f012ec0934fb2a3f0b6681468c72c/SIST-EN-813-2008.pdf#page=7) and [EN 358:2018 definition, section 3.3](https://preview.sist.si/sist-preview/39249/abd1a90ff8dd419392aae76e6a24a9fc/SIST-EN-358-2019.pdf#page=9) count carried equipment in the mass for the functions they cover. A 120 kg wearer plus all 30 kg of simulated equipment would equal 150 kg. Which moving parts actually load the wearer is unresolved. The figure does not rate the complete system or establish suitability.

**Decision.** Use TECHNIC as the lower price reference for the original full-body design. Keep the two-size comparison visible. Pause further harness price searches and check the remaining mass and cost for stopping, protection and integration. No hardware selected or purchased. The [service brake comparison](stop-room.md) tests that remaining budget.

## Reproduce

The calculation uses saved inputs, including the pinned height counts. Use a fresh output path.

```sh
python -B -m scripts.technic_budget --output tmp/check-technic-budget.json
python -B -m unittest scripts.test_technic_budget scripts.test_mass_trip
```
