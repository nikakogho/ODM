# Does roll recover balance at the suspended hold?

**Only partly.** Letting the body tilt sideways resolves the reversed line forces from the [translation-only comparison](nine-lateral-law.md). It leaves an unbalanced turning moment around the vertical axis. The modeled wall cannot supply the necessary difference between sides at these poses.

| Drawing at 12 s | Shift right | Roll about z | Required wall difference, right minus left | Remaining yaw with equal sides |
|---|---:|---:|---:|---:|
| Short 60 kg | 0.313 mm | −53.0 µrad | +0.200 to +0.231 N | −0.092 to −0.080 N m |
| Tall 120 kg | 0.185 mm | −34.4 µrad | +0.207 to +0.243 N | −0.097 to −0.083 N m |

These are local static solutions for the nominal +65.8 kg mm first moment with the same 27.2315 kg equipment allowance. Reflecting the assumed mass bias reverses the signs. Centering it removes the sideways shift, roll and unequal wall demand. Both archived time steps agree at the precision shown. The small calculated movements depend on idealized stiffness and inferred geometry. They give no indication of real adjustment precision.

## Three equations solved

We froze the paid lengths, depth and anchor positions from the [earlier model](nine-lateral-law.md). The eye midpoint can translate in x and y. The body rotates as a unit about z through that midpoint. The archived total center height at 12 seconds gives its initial vertical offset relative to the midpoint. We rotate that offset together with the assumed lateral mass offset when computing gravity's moment.

At each position we recompute the two elastic pulls and their projections. A local Newton solve drives x and y force errors and the z moment error below 1e−8 in N and N m. Both lines remain taut. The vertical correction is below 0.00003 mm across all cases. It also absorbs the small centered reconstruction error.

## Why the wall still matters

Let a and b be the eye and wall half-widths, r the roll, N the sum of both forward line components and ΔZ their right minus left difference. Let H be the wall force centroid height relative to the eyes before roll. The wall must oppose N. To cancel yaw it also needs a right minus left difference of

**ΔN = (a ΔZ + H N tan r) / b.**

The table spans H from −1 to +1 m. This encloses both wall row centers at every initial pitch because their distances from the eye midpoint are 0.822 and 0.500 m. Any nonnegative mixture lies within this interval. The JSON shows representative left and right forces for H = 0. All required side totals are positive.

However, [each wall row](../scripts/wide_contact_cases.py) has mirror points. With fixed depth and pure rotation about z, their normal compressions remain equal. The [zero-rate contact law](../scripts/contact_rows.py) therefore gives equal reactions on each side of a row. Equal reactions would require H above 12 m at these biased roots, outside the modeled geometry.

## Limits

The yaw comparison grants the required total normal force. Its discrepancy from the archived normal is recorded separately. The line contribution to pitch is retained. Full pitch balance, individual wall loads and articulated joint balance are unresolved. No motion was simulated. Allowing yaw or changing depth may change the result. This test cannot establish stability, fit or human suitability.

[Results](../project/nine-roll-hold.json) · [Calculation](../scripts/nine_roll_hold.py) · [Independent checks](../scripts/test_nine_roll_hold.py)

Run `python -B -m unittest scripts.test_nine_roll_hold` for the archived comparison. To regenerate on a clean checkout with the matched [recordings](nine-lateral-split.md#reproduce), use the same Python environment and run `python -B -m scripts.nine_roll_hold tmp/short-stock/first tmp/light-landing/first` with an absent output file.
