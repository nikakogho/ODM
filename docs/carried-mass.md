# What travels with the wearer?

**Both the drive and its power travel with the wearer.** The [retained preattached ledger](climb-scope.md) puts 35.337 kg in those two groups and 26.806 kg in the other entries. Carrying every retained entry gives a **62.143 kg comparison**, 22.143 kg above the historical 40 kg trial. The actual equipment mass is unknown. Neither [site-mounted comparison](site-boundary.md) meets this requirement.

## Person and equipment remain separate

The three right columns give combined masses in kilograms. The equipment amount stays constant down each column.

| Person alone | With 40 kg historical trial | With 62.143 kg retained estimates | With 66.743 kg historical simulation |
| ---: | ---: | ---: | ---: |
| 60 kg | 100.000 | 122.143 | 126.743 |
| 90 kg | 130.000 | 152.143 | 156.743 |
| 120 kg | 160.000 | 182.143 | 186.743 |

The [40 kg case](contact-mass.md) varied one mass input. The [prepared climb simulations](body-balance.md) used the full 107-entry comparison. The retained subtotal sets aside four earlier entries totalling 4.600 kg while keeping 103 unchanged. The replacement connection remains unaccounted for. None of the earlier motion results establishes performance with a different inventory.

## What drives the estimate

The [reconciliation](../scripts/carried_mass.py) preserves all archived quantities. The three electrical rows are each one allowance, including any bundled functions. Counts are accounting entries, not a proposed parts list.

| Historical estimate | Entries | Subtotal in kg | Evidence |
| --- | ---: | ---: | --- |
| Motors | 2 | 2.800 | Product family |
| Gear units | 2 | 9.000 | Catalogue class |
| Limiters | 2 | 4.960 | Historical catalogue |
| Drums | 2 | 2.099 | Geometry estimate |
| Discs | 2 | 2.017 | Geometry estimate |
| Calipers | 4 | 9.960 | Catalogue class |
| **Drive and holding** | **14** | **30.837** | |
| Battery | 1 | 2.500 | Allowance |
| Controller and cooling | 1 | 0.800 | Allowance |
| Other electrical functions | 1 | 1.200 | Allowance |
| **Power and electronics** | **3** | **4.500** | |

Totals use unrounded entries. The [purchase review](mass-evidence.md) matches the motor family to the optional Flipsky pair. Its 2.800 kg is included once. The five owned items have no recorded scale weights. A separate small module reference may overlap an electrical allowance, so it receives no additional mass here.

These two groups alone leave a difference of 4.663 kg to the historical trial. Including the old harness allowance of 2.000 kg and full variable line allowance of 0.600 kg reduces the difference to **2.063 kg**. The other carrier entries total **24.206 kg**. The unchanged ledger therefore cannot reproduce the 40 kg trial. A different inventory could weigh more or less.

## How much space does that subtotal take?

The [size comparison](block-volume.md) uses the same 17 provisional entries in the drive, holding and electrical groups. Their boxes occupy 34.55 litres in the saved arrangement after subtracting overlaps. The remaining 26.806 kg has no space allocation in that check. Neither the mass nor the volume is a measured equipment specification.

## What remains unknown

The current drive and power inventory, its measured mass and its distribution remain unresolved. The full line travels in this comparison by convention. Its actual travelling fraction, the wearable interface, contact equipment, independent restraint, site provision and preattached connection lack a reconciled allocation. Some functions may replace older estimates. Adding them all to the existing subtotal would risk double counting. The [separate 57.161 kg study](n11-owned-mount-inventory.md) used another incomplete inventory and supplies no mass credit here.

[Aggregate comparison](../project/carried-mass.json) · Run `python -B -m unittest scripts.test_carried_mass` offline. Use `python -B -m scripts.carried_mass --output tmp/carried-mass-repeat.json` to reproduce the ledger in a fresh file. No new supplier research or motion simulation was used.
