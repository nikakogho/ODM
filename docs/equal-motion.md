# Can the two sides move together?

**Keep equal travel as an option for the guided climb simulation.** Forcing both sides to move the same distance reduced peak tilt by about 90% in the sideways disturbance. The difference between the two line tensions grew. The simulation still has two motors and the full assumed 30 kg of gear. No cost or mass saving has been established.

[Compare the curves](http://127.0.0.1:8765/#overview) | [Measurements](../project/equal-motion.json) | [Original four-contact motion](wide-contact.md) | [Cost comparison](drive-prices.md)

## Why a replay and a fresh simulation disagree

In the earlier model two drives receive the same request but can move separately. During a straight climb they moved together to within rounding. During a sideways disturbance they took up different lengths of line. This is a different test from replaying [one person's recorded turns](turn-travel.md).

| Wearer | Largest travel difference | Time | Best common travel misses each side by |
|---|---:|---:|---:|
| 60 kg | 24.10 mm | 3.02 s | 12.05 mm |
| 120 kg | 31.55 mm | 2.80 s | 15.77 mm |

For each recorded frame we measured travel from each line's own starting length. Their mean minimizes the larger absolute error. We reconstructed the original tensions from the moving endpoints, speeds, line lengths and the existing elasticity and damping law. At all 6,676 original frames the difference from the recorded forces was below 0.000001 N.

Holding the old body motion fixed and substituting mean travel and speed made one line slack at the largest travel difference. The other exceeded the model's tension limit. That result rules out copying the original motion exactly. The body can respond differently when the force changes, so we ran the dynamics again.

## What changed when the body could respond

We repeated all twelve cases with the same initial states, both wearer masses, straight controls, both disturbance directions and integration steps of 0.5 and 0.25 ms. Four virtual wall contacts remained loaded in every run. All cases completed the half-metre ascent and one-second hold. The two steps agreed within 0.011 mm on final height and 0.022 N on peak tension.

| Wearer | Peak tilt with separate travel | With equal travel | Peak tension difference with separate travel | With equal travel |
|---|---:|---:|---:|---:|
| 60 kg | 1.77 deg | 0.18 deg | 28.2 N | 37.6 N |
| 120 kg | 2.32 deg | 0.21 deg | 47.2 N | 75.5 N |

Both tables use the finer step. The differences have the same magnitude for the opposite direction. Tension differences are maxima at recorded frames, 20 ms apart, and peak around 1.9 to 2.0 s. Tilt is the model's whole-body orientation error at controller observations. At matching times the body's centre of mass shifted by up to 22.9 and 27.9 mm relative to the old motion. Lower tilt on this guided task does not establish that the wearer can turn freely.

## What equal travel means here

The [comparison](../scripts/equal_motion_cases.py) represents an ideal constraint between identical drives. Summing their two rotation equations gives twice the inertia and the sum of the loads. We solved the equivalent per-drive equation using the mean load only for the drive update. The two individual tensions still act on the body, enter the sensor calculations and contribute to the energy and contact checks. Both drive models retain their original losses.

Each step checks the applied currents, rotation increments, speeds and travel. The two ideal reactions are opposite and do zero net work for equal travel. Summing the absolute residuals across each trajectory gave less than 0.000000000001 J. [Independent tests](../scripts/test_equal_motion.py) compare the calculation with doubled inertia and combined load. Disconnection or unequal currents invalidate the comparison.

We have no model here of the size, mass, flexibility or friction of a physical connection. The [return and interruption](descent-loss.md) used separate travel and have not been repeated for this change. The [older 60 kg tension shortfall](return-trip.md) remains open. The simulation cannot establish fit or support human use.

## Would one less gearbox close the budget gap?

Even giving the cheapest [earlier basket](drive-prices.md) a full credit for one gearbox leaves the subtotal above the historical $2,000 comparison. The price exercise keeps prior spending and all other listed items unchanged.

| Partial comparison | New items | Including $416.29 spent |
|---|---:|---:|
| Original basket | $1,995.02 | $2,411.31 |
| Subtract one $239.99 listing | $1,755.03 | $2,171.32 |

The second row is a hypothetical subtraction. No replacement cost has been estimated. The single harness size in this example missed 1,395 survey heights. The listed gearbox family spans 2.6 to 2.7 kg per unit, but a shared design could need different parts. Keep the actual budget unchanged. Next, compare combined drive demand against the existing single-motor model before deciding whether a cheaper layout warrants further simulation.

## Reproduce

Use the earlier [quiet and four-contact runs](wide-contact.md#reproduce) and fresh output paths. The offline tests use public files.

```sh
python -B -m scripts.equal_motion_cases --original tmp/roll-cases-299 --folder tmp/check-equal
python -B -m scripts.equal_motion --folder tmp/check-equal --previous tmp/check-wide --output tmp/check-equal.json
python -B -m unittest scripts.test_equal_motion scripts.test_wide_contact
```
