# What if the site carries some of the equipment?

**Keep the site-supported drive as a separate virtual comparison.** Assigning the old drive and holding group to the site leaves 31.306 kg of retained entries on the moving side. Another **8.694 kg** on that side would reach the historical 40 kg comparison. The amount actually needed is unknown.

| Assumed site groups | Moving entries (kg) | Site entries (kg) | Combined (kg) | Difference to 40 kg moving |
| --- | ---: | ---: | ---: | ---: |
| None | 62.143 | 0.000 | 62.143 | −22.143 kg |
| Drive and holding | 31.306 | 30.837 | 62.143 | +8.694 kg |
| Drive and holding, power and electronics | 26.806 | 35.337 | 62.143 | +13.194 kg |

Every row partitions the [same retained inventory](climb-scope.md) exactly once. The wearer or surrogate is separate. Each positive difference equals the extra moving mass that would bring the subtotal to 40 kg, assuming all other entries remain unchanged. The negative difference means the subtotal already exceeds 40 kg. No case establishes an achievable build weight or a saving.

## What the boundary leaves open

All other groups stay on the moving side, including interfaces, support, stored medium, structure, harness and the full variable line. That convention preserves their mass while actual locations and the travelling fraction remain unresolved. The third case assigns an entire bundled electronics group to the site. Any functions that must travel would change that partition.

Site provision, the preattached connection, controls across the boundary, independent restraint, contact hardware and measurement needs still lack a complete allocation. Zero in the first site column means no **retained** entries assigned there. It says nothing about the site itself. The [purchase record](cost-review.md) applies only to optional inventory. Neither it nor the [diagnostic examples](cost-options.md) price a complete scenario.

The [earlier fixed-housing model](n10-service-bench-contract.md) had its own stationary mass and a different payload. The [climb simulation](contact-first-contract-2026-10-23.md) used a different 66.743 kg comparison load. Neither supplies the new moving mass distribution, connection geometry, contact moments or starting calibration. No motion result transfers.

**Next decision.** Compare the drive-only site hypothesis against the fully carried control once added functions have explicit moving and fixed mass bounds. If the added moving range straddles 8.694 kg, the 40 kg question remains open. Treat the extra 4.500 kg in the third scenario as a sensitivity to grouping until electronics ownership is known.

[Aggregate partitions](../project/site-boundary.json) · [Reproduction script](../scripts/site_boundary.py). The script uses the published retained subtotal and subtracts assigned site entries to resolve independent rounding of the group figures. Run `python -B -m unittest scripts.test_site_boundary scripts.test_climb_scope` offline.
