# Traverse screw: conditional speed and compression screen

This reduces a specific hardware uncertainty; it is not a purchase selection,
assembly rating or human-support approval. Sources checked 29 September 2026.

The [Thomson sizing guidance](https://www.thomsonlinear.com/en/training/ball_screws/screw_critical_speed)
uses root diameter, bearing span and end fixity, with an 80% critical-speed
operating screen. Shaft resonance and the nut's recirculation speed are
[separate limits](https://www.thomsonlinear.com/en/training/ball_screws/critical_speed).
The metric speed and compression formulas are in the manufacturer's
[Ball Screws and Ball Splines catalogue](https://www.thomsonlinear.com/downloads/screws/Ball_Screws_Splines_cten.pdf),
printed page 153. The independent Euler-column check uses a stated 200 GPa
steel modulus and agrees with its rounded compression coefficient.

The [superseded 16x5 product entry](https://www.thomsonlinear.com/en/product/7832776-T5)
lists a 12.88 mm root and points to replacement part numbers. It establishes
a real geometric class, not the identity or availability of our eventual
part. Catalogue generations also differ in screw mass/backlash: the current
simulation's 1.38 kg/m allocation is not silently combined into an exact SKU.
The 12.5–13.0 mm roots in this screen are sensitivity inputs, not tolerances.

## What the computation says

The 22:20 ratio needs 3,923.93 screw rpm at 17 m/s paid-material speed.
At a 520 mm support span and 12.88 mm root, the computed limits are:

| Declared end condition | 80% shaft-speed screen | Compression screen, capped by provisional 13.1 kN nut limit |
|---|---:|---:|
| Fixed–free | 1,646 rpm: fails 17 m/s case | 1.972 kN |
| Supported–supported | 4,573 rpm: passes this case | 7.887 kN |
| Fixed–supported | 6,722 rpm: passes this case | 13.100 kN |
| Fixed–fixed | 10,197 rpm: passes this case | 13.100 kN |

The reasonable next candidate is an explicitly realized fixed–supported
arrangement, not a cantilever or two unspecified bearings. Its lower sensitivity
corner (12.5 mm root, 550 mm span) still passes the tested 20 m/s shaft-speed
and 5 kN compression screens. These loads and speeds are separate envelope
probes, not a claim that a completed mission demanded them simultaneously.

`work/n09-traverse-feasibility-v1` contains 432 declared combinations and three
passing tests: dimensional conversion/Euler agreement, support/length failure
counterexamples, and rejection of a nut-speed pass inferred from shaft speed.
The nut maximum speed stays unknown; no row earns hardware qualification.

## Still needed

Actual bearing fixity and axial load transfer, journal drawings, screw/nut
matching, nut-speed confirmation, lubrication, backlash/preload, lifetime,
rail moment capacity, pulley/belt loads, tolerances, contamination, exact mass
and price. The guide's transverse force and overturning moment must go through
the rail, not be silently applied as side load to the ball nut. Catalogue
ratings do not establish those details or the proposed safety function.
