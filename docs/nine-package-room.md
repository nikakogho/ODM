# What can both drives and power cost after harness and storage?

**The two-size comparisons leave $580.01 to $763.11 for the entire replacement package and every remaining cost.** The $663.33 drive and supply example clears three of those six price comparisons. None of the archived alternatives has a matching record of electrical draw and return under the simulated loads. No complete package is priced.

[All 18 inventory cases](../project/nine-package-room.json) | [Calculation](../scripts/nine_package_room.py) | [Previous package comparison](nine-package.md) | [Two-enclosure prices](nine-split-budget.md)

## One shared ceiling

Remove the $358.34 drive pair and $304.99 supply together. Retain the $872.77 service pair, $258 limiter pair, one whole stock purchase, every reference harness size and two storage examples. Count the $416.29 already paid once. The table uses two [TECHNIC reference sizes](technic-budget.md) at $349.98 combined. They exclude 403 of 5,428 survey heights. Neither height coverage nor the bag examples establish fit.

| Stock charged | Storage pair | Retained additional | Including paid | Left to $3,000 | Left after $663.33 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 45.72 m | $129.90 | $1,820.60 | $2,236.89 | $763.11 | $99.78 |
| 45.72 m | $169.90 | $1,860.60 | $2,276.89 | $723.11 | $59.78 |
| 45.72 m | $248.00 | $1,938.70 | $2,354.99 | $645.01 | −$18.32 |
| 60.96 m | $129.90 | $1,885.60 | $2,301.89 | $698.11 | $34.78 |
| 60.96 m | $169.90 | $1,925.60 | $2,341.89 | $658.11 | −$5.22 |
| 60.96 m | $248.00 | $2,003.70 | $2,419.99 | $580.01 | −$83.32 |

Across one to three reference sizes the remaining allowance spans $405.02–$938.10. Even the lowest retained subtotal is $61.90 over the preferred $2,000 before replacing either item. The single-size references exclude 1,395 survey heights. All three sizes still exclude 11. A custom harness could change the price and remains unquoted. These are historical price comparisons. The approximate $3,000 stretch includes controls, cooling, structure, integration, protection, recovery, fabrication, testing, review, tax and delivery. For scale, the [optional $155 diagnostic](nine-cost-room.md) exceeds every positive remainder in the last column.

**Site-held inventory saves $0 on the listed purchases.** The [separate site comparison](nine-site-scope.md) changes where part of the inventory mass sits. Both drives and power remain carried. Holding purchases fixed leaves the same ceiling, reduced by any new site cost. The site expense and remaining storage needs are unknown.

## Which alternatives fail, and which lack evidence?

- **Price exclusions.** The [$510 pair](nine-thermal.md) plus $304.99 and the [owned motors with $479.98 of separate gears](nine-scope.md) plus $304.99 exceed all six two-size ceilings. Each clears five of six one-size comparisons. None of the three drive-plus-supply examples clears a three-size comparison. The [unbranded pair even with coupons, ACE-51, ICX and ACX](nine-package.md) exceed the largest allowance before any omitted supply bill.
- **Known layout conflict.** The [$240 EGL34-G16 gear pair](nine-reuse-evidence.md) alone clears every price ceiling. Its rectangular body model cannot occupy the reserved drive boxes even before adding motors. The other [low-priced gear and geared-unit listings](geared-screen.md) leave the complete supply, controller response and installed package unresolved.
- **Unmatched electrical behaviour.** The [virtual comparison](nine-power.md) uses Flipsky parameters, a 16:1 ratio and 9 Ah. The quoted RS04 and Juice Box V combination uses 9:1 and 5 Ah. Changing those assumptions requires new motion and electrical evidence. The mismatch alone cannot establish an electrical failure.

The [short 120 kg replay at 0.25 ms](nine-duty.md) illustrates why separate peak ratings cannot answer the question. On one side during return, the model recorded 21.28 Nm at −2.60 rpm with −5.79 W mechanical power **and +33.28 W electrical draw**. At 21.18 Nm and −36.58 rpm, the same trace recorded −81.11 W mechanical and −26.71 W electrical. These are simultaneous readings within each interval. The [24 rpm overload and slower friction records](nine-low-speed.md) lack signed electrical measurements at those loads. The [priced supply](../project/nine-power-inputs.json) lacks reverse acceptance and pack resistance data.

Keep the price comparison separate from feasibility. The decision would change with a matched price and a signed low-speed record for the same two drives, controller and supply, together with costs for the remaining integration.

Run `python -B -m scripts.nine_package_room --output tmp/package-room-repeat.json` using a new path and `python -B -m unittest scripts.test_nine_package_room`.
