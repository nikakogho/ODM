# Electrical holding-brake comparator, 30 September 2026

This is a bounded architecture check, not a purchase selection or proof that
the pneumatic candidate is optimal. Primary manufacturer pages were checked
live. No price/stock, guaranteed delivery or assembly qualification is inferred.

## Direct-output holding

The [Kendrion INTORQ BFK458-20 product page](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-20-1)
lists 260 Nm dynamic torque, 19.3 kg, 100 W, 24 V among available windings,
252.6 mm outer diameter and 114.6 mm length. One per line therefore means
38.6 kg of brakes before mounts/driver. A single brake per line also does not
retain two independent actuators on the active disc. This is not an attractive
drop-in mass replacement for the present provisional pneumatic package.

The [Ogura industrial catalogue, printed page 98](https://ogura-clutch.com/downloads/ogura-industrial-products.pdf)
lists the RNB-20G as 200 Nm static, 12 kg, 24 V / 45 W, 187 mm diameter,
81 mm axial length, 32 mm bore, 21 kg cm2 rotating inertia, and 90 ms armature
release time. It is for holding and emergency stopping, not routine friction
descent. This table was available as primary-source search text; opening the
whole PDF exceeded the web fetch size limit. No visual drawing qualification
is claimed at this checkpoint. Two units already total 24 kg, and lose the
present two-caliper-per-line arrangement unless further redundancy is added.
Its quoted armature timing is not a guaranteed loaded stopping delay.

For context, the current four 2.49 kg calipers plus the 5 L tank/regulator/air
screen total about 13.98 kg **before** discs, valves, protection, lines and
mounting. This incomplete lower bound must not be compared to an invented
complete electric BOM. The electric parts remove the tank and valve subsystem,
but need release-power electronics, coil heat, mounted inertia and fault tests.

## Small motor-side option is a different load path

The [Miki BXR series table](https://www.mikipulley.co.jp/en/electromagnetic-clutches-brakes/offbrakes/holding/bxr)
lists BXR-08-10-012 at 12 Nm static, 1.2 kg, 24 V / 19.4 W and
3.45e-5 kg m2 rotating inertia. Its DC-side armature release time is 20 ms.
At an ideal 25:1 ratio, 12 Nm corresponds arithmetically to 300 Nm at output.
That is **not** an independently retained 300 Nm output brake: gearbox damage,
an open disconnect, limiter slip and shaft failure can interrupt its load path.
Backdrive losses, coupling clearance, engagement delay and thermal/braking
work must also be applied, not inferred from the static multiplication.

The same series' largest listed 55 Nm square-hub unit is 3.6 kg. Two in direct
parallel would give only 110 Nm static before uncertainty, below the existing
145 Nm screening demand. It is not a qualifying direct replacement.

## Decision

Keep the regulated pneumatic arrangement as the current conditional reference;
do not discard its verified dynamics merely because a motor brake looks small.
Retain electrically released direct-output holding as a comparator, but the
specific public examples above do not justify a lighter drop-in claim. A hybrid
motor-side brake plus an independently retained output catch is another
architecture, not free redundancy: it must be screened with its actual catch,
release, launch-drag, load-transfer, packaging and failure behaviour.

This bounded comparison is sufficient to continue the already prepared relief
join. It does not justify a general CFD project, indefinite pneumatic detail,
or any claim that a 60+ kg device is cheap, comfortable or physically validated.
The full N15 mass/cost/performance review remains open.
