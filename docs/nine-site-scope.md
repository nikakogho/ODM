# What can the prepared-site comparison establish? (#623)

**Keep [#621](../scripts/nine_site_stock.py) as a separate mass sensitivity.** The [current climb](system-scope.md) starts attached at a prepared site. The drive and power stay on the wearer, unlike the [earlier site comparisons](site-boundary.md). The [reference video](video-analysis.md) motivates a carried system. The owner has not chosen site storage or a required range. Keep the fully carried case as the baseline.

## The allowance changes with the wearer

The calculation leaves 5 m available per side but charges the lower segment only for twice the largest deployed length in each 10 m control. The last column is twice the observed change from maximum to minimum deployment. Both solver steps round to the same figures.

| Control | Length charged to wearer | Mass shifted off wearer at 82 g/m | Length still taken in |
| --- | ---: | ---: | ---: |
| [Short 60 kg](../project/nine-short-stock.json) | 6.409 m | 0.294 kg | 1.006 m |
| [Tall 120 kg](../project/nine-stock-motion.json) | 6.042 m | 0.325 kg | 1.011 m |

Even if the unused surplus stays at the site, the changing length still needs somewhere to go. The [mass model](nine-stock-moments.md) holds that allowance at one lower-body point. It does not model material passing to a site store, changing forces across that boundary, packaging, or site cost. The two rows also assume different allocations. Neither resolves the [band interference](nine-offset-guard.md) or establishes [longer travel](nine-inventory-scope.md).

## Decision rule

Compare each run with its own fully carried control at both time steps. Keep stopped runs and separate [wall interruptions from final support](nine-wall-hold.md). If deployment ever exceeds the amount charged to the wearer, even a fixed unused surplus cannot explain that run. Stop at the effect of the changed mass and inertia. Credit no storage, cost or range gain until one allocation accounts for all moving and parked inventory, its reactions and the remaining carried volume.
