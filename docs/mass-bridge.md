# Can the old inventory account for a 40 kg machine?

**The unchanged inventory exceeds 40 kg by 26.743 kg.** All seven lighter [equipment trials](contact-mass.md), from 5 through 60 kg, conflict with the archived entries held fixed. Only the 66.743 kg reference reproduces them. Keeping the same functions while changing the entries is a different question. This accounting check cannot establish the lightest feasible machine.

## Where the mass came from

The [virtual fixture](contact-fixture-test-plan-2026-10-23.md) borrowed this total as a load comparison. It has its own equipment, instrumentation and ballast. The 107 entries below describe the older package only. They cannot establish the mass of the fixture or a future wearable.

The [prior inventory](../work/n10-air-package-screen-v2/candidate.json) had 105 entries totalling 58.759776 kg. Two additions contributed 7.983226 kg. The [updated inventory](../work/n10-disconnect-package-v2/candidate.json) has 107 unique names. All 31 group totals agree with the [archived summary](../work/n10-whole-package-decision-v1/summary.json). The [subsequent relocation](../work/n10-battery-layout-v1/candidate.json) preserved each entry's mass, group and evidence label.

| Evidence recorded in the model | Entries | kg |
| --- | ---: | ---: |
| Catalogue family, class, historical or comparator | 19 | 43.777226 |
| Geometry estimates | 32 | 6.776124 |
| Mixed provisional estimates | 42 | 7.518351 |
| Allocated allowances | 8 | 8.600000 |
| Initial gas | 6 | 0.071300 |
| **Total** | **107** | **66.743002** |

The catalogue references alone exceed 40 kg by 3.777 kg. Those 19 entries include historical proxies. They rule out 5, 10, 20, 30 and 40 kg **if kept unchanged**. At 50 and 60 kg, the full ledger still exceeds the trial by 16.743 and 6.743 kg respectively. No measured lower bound follows. The wearer is separate in every comparison.

## Audit findings

- Two 0.75 kg estimates changed names and remained inside the prior total. The added mass is counted once. The estimates may overlap actual hardware in scope. There is no basis to deduct them. The initial gas subtotal likewise appears only once.
- The old model left shaft identity open. The [order review](cost-review.md) resolves what was ordered. Only 2.8 kg of the catalogue subtotal maps directly to an owned product family in the [mass review](mass-evidence.md). Adding that again would double count it.
- [Unresolved items](n10-disconnect-package-layout.md) include fittings, adapters, supports and connections. Unknown masses have no allowance beyond the explicit entries. The totals reconcile the records only. Extra decimal places are for checking arithmetic.

[Aggregate ledger and signed differences](../project/mass-bridge.json) · [Reconciliation script](../scripts/mass_bridge.py)

Run `python -B -m unittest scripts.test_mass_bridge` from the repository root. To regenerate into a fresh file, run `python -B -m scripts.mass_bridge --output mass-bridge-check.json`.
