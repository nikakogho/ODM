# How much can a matched drive and supply cost?

**At regular line pricing, $177.99 remains to the preferred total and $1,177.99 to the stretch figure.** That must cover both drive sides, the supply, controls, custom harness and every other omission. No archived price covers the complete package and its behaviour in the [moving model](nine-drive-gap.md).

[All 192 comparisons](../project/nine-package.json) | [Calculation](../scripts/nine_package.py) | [Harness and measurement assumptions](nine-cost-room.md)

## Remove both estimates before comparing offers

The [December ledger](../project/nine-cost-room.json) contains either $358.34 for two integrated drives or $479.98 for two separate gears with the owned motors. Remove the applicable amount and the $304.99 battery from each row. Both routes leave the same cost. At regular pricing this is $872.77 for the service pair, $258 for the limiter pair and $274.95 for line. The [prior $416.29](../project/budget.json) remains spent even if the motors are set aside.

| Regular line scenario | Retained new | Including paid | Room to $2,000 | Room to $3,000 |
| --- | ---: | ---: | ---: | ---: |
| Custom harness still unpriced | $1,405.72 | $1,822.01 | $177.99 | $1,177.99 |
| Same plus the optional measurement example | $1,560.72 | $1,977.01 | $22.99 | $1,022.99 |
| One reference size and measurement | $1,735.71 | $2,152.00 | $152.00 over | $848.00 |
| Two reference sizes and measurement | $1,910.70 | $2,326.99 | $326.99 over | $673.01 |
| Three reference sizes and measurement | $2,085.69 | $2,501.98 | $501.98 over | $498.02 |

The $155 example prices a sensor and interface for [one diagnostic channel](cost-options.md). It leaves the full test budget unknown. Reference sizes are alternative stock price comparisons. They cannot establish fit. The sale line price adds $54.99 to every balance. The stretch figure is approximate. None of the balances is a spending authorization.

## Which examples remain open?

The following test uses the $673.01 row because the previous comparison left only $9.68 after both estimates. It carries over only each pair's price from the 14 December snapshots. The 15 December brake and harness comparisons stay fixed.

| Partial price example | Price | Left for everything missing |
| --- | ---: | ---: |
| [Integrated pair and priced supply](../project/joint-inputs.json) | $663.33 | $9.68 |
| [Owned motors, PLE080 pair and priced supply](nine-scope.md) | $784.97 | $111.96 over |
| [Owned motors, EGL34-G16 pair only](../project/geared-inputs.json) | $240.00 | $433.01 |
| Owned motors, ZPLF90 pair only | $398.00 | $275.01 |
| [Xrobo, Robokits or Robodo geared pair only](geared-screen.md) | $134.49 to $150.39 | $522.62 to $538.52 |

The alternative gear prices leave the supply and control integration outstanding. The $240 example challenges a blanket rejection of reuse. Compared with the $358.34 drive pair alone it has a **$118.34** advantage before any differences in interfaces, controls, power or installation. Its weight and suitability are unresolved. The ZPLF90 family price is unconfirmed for the exact variant. The low-priced geared units have conflicting specifications and [unresolved output requirements](drive-window.md). None earns a credit for the separate service or limiter pair.

## Which prices rule out an option?

The [ACE-51 pair](../project/system-inputs.json) at $5,000 before batteries and the [ICX and ACX listings](../project/drive-inputs.json) at $16,305.88 and $38,924.68 per pair exceed $3,000 on their own. The [unbranded pair](../project/price-inputs.json) at $2,198, or $2,088.10 granting the coupon twice, exceeds even the largest $1,232.98 allowance with the retained pairs.

There is a counterexample if the scope changes. Suppose the coupon pair replaces both the $872.77 service pair and the $258 limiter pair at no additional cost. With sale line pricing, prior spending and no measurement purchase it would leave $275.65 before any harness. One reference size leaves $100.66 and two put it $74.33 over. Coupon eligibility, included battery, variant and replacement functions are unknown. This extreme sensitivity is separate from the main comparison. It establishes no saving.

**Next decision.** Compare the $240 gear example with the integrated pair only if package mass, control compatibility, supply response and interface costs can be established on both sides. If the additional costs specific to reuse exceed $118.34 relative to the integrated option, the apparent price advantage disappears. Structure, fabrication, protection, recovery, review, delivery and tax still share the same allowance. No price here establishes performance or a complete cost.

## Reproduce

Run offline from the repository root with an unused output path.

```sh
python -B -m scripts.nine_package --output tmp/nine-package-repeat.json
python -B -m unittest scripts.test_nine_package scripts.test_nine_cost_room
```
