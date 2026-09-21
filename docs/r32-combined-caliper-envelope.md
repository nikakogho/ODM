# R32: coupled mass, drivetrain and nominal brake envelope

This extends the earlier 864-case gearbox/limiter screen by feeding caliper
and disc mass back into the supported weight, rather than appending brake
capacity to an unchanged mass. It is a necessary-condition screen, not a BOM.

The [Ningbo Mito PLF table](https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html)
was checked again on 21 September 2026: two-stage 25:1 PLF80/90 remains listed
at 142 N m / 4.5 kg, versus PLF120 at 280 N m / 8.8 kg. The malformed inertia
unit is not imported. Catalogue efficiency is not substituted for the existing
assumed complete-drive efficiency/current convention.

## Explicit assumptions

- 120 kg person; two installed drives but only one vertical load-bearing line.
- Residual other kit 8, 12 or 16 kg **excluding** calipers and discs. It must
  cover battery/ESC, chassis, hubs, air system, launcher, harness, rope and all
  remaining items not separately represented. No item is assigned zero mass.
- Existing separate 1.4 kg-per-motor and 2.48 kg-per-limiter assumptions remain;
  exact bought-motor variant mass still needs confirmation.
- One or two PFS47 calipers per disc; 8/10-inch solid discs of assumed steel
  density 7850 kg/m3 and 0.156-inch thickness. Not a qualified disc design.
- Drum radius 55/70 mm; acceleration 0/1 m/s2; 25:1 ratio; assumed efficiency
  0.85; 100 A proxy current bound; limiter setting tolerance +/-10%.
- Total pad wear 0/0.06/0.12 inches and assumed friction 0.30/0.45. Brake
  nominal demand is 1.25 times calculated line torque. This multiplier is a
  scenario choice, **not a certified or sufficient safety factor**.

## Result and checks

`work/r32-combined-caliper-tests-v1` passes 22 focused tests (0.391 s, unchanged
sources). The four added tests independently check mass/force/torque feedback,
no mutation, caliper-count effects, heavy-kit and frictionless rejection, and
invalid new inputs. The existing catalogue and drivetrain tests also run.

`work/r32-combined-caliper-grid-v2` contains 576 cases; 91 satisfy the declared
necessary conditions. Rejections overlap: 408 fail carried mass, 60 fail the
limiter-setting interval, and 156 fail nominal brake demand. No case is marked
hardware-ready. V1 retains the same cases before grouped reporting was added.

Six configurations pass **all six sampled wear/friction combinations**:

| Gearbox / brake layout | Carried mass | Drum radius / acceleration combinations |
|---|---:|---|
| PLF80/90; two PFS47 calipers per 8-inch disc | 36.74 kg | 55 mm at 0 or 1 m/s2; 70 mm at 0 m/s2 |
| PLF80/90; two PFS47 calipers per 10-inch disc | 37.87 kg | 55 mm at 0 or 1 m/s2; 70 mm at 0 m/s2 |

Both rows require the **8 kg residual-kit assumption**. They mean four
calipers on the complete two-drive system, not two total. Increasing the
residual allowance to 12 kg already eliminates these rows under the 40 kg
budget. Packaging, bending/storage compatibility at the chosen radius,
wear distribution, force-sharing between calipers, release-system mass and
timing, current/thermal conventions, inclined lines, shock, dynamic stops and
structural qualification remain unresolved. No quoted complete system cost
or selected physical assembly follows from this table.

The next useful step is a concrete residual-kit and layout inventory, followed
by fresh dynamic cases for the retained envelope. The result supplies something
specific to investigate; it is not a reason to skip those gates.

Main-checkout replay: `work/r32-combined-caliper-grid-main-v1` reproduces all
576 case records byte-for-byte against V2 (SHA256
`3a23dc46303b4bad893da05402b7cfff8ececf43a927081a941593f15a029727`).
The companion `work/r31-light-caliper-torque-wear-main-v1` reproduces the
3/12 nominal-demand passes, still with no hardware qualification.
`work/r30-r32-integrated-selected-v2` passes 29 focused tests with unchanged
sources, including all 22 catalogue/combined/market tests plus seven spatial
postprocessor tests. This is not a replacement full-suite receipt.
