# The drive lifts from a tensioned stance

**The [continuous climb](continuous-climb.md) uses length correction.** Both drive variants lifted the 90 kg example with 30 kg of assumed equipment. Correcting accumulated length error reduced the largest miss by about two thirds. This three-second test starts with tension already in both lines. It leaves pickup from slack unresolved.

## Why the start changed

The [earlier simulation](timed-floor.md) directly imposed line length, starting with effectively zero tension. The drive model assumes 40 N on the tail side. Using its friction ratio in both directions requires at least 0.43 N on the other side. A zero-tension start falls outside that model before time advances.

For this comparison we solved for a stationary pose with equal initial tension on both sides of each drive. The floor carried 1,098 N out of 1,177 N, about 93%. We ran a [new ideal comparison](../project/transfer-control.json) from the same pose, so all three runs had the same starting condition and target. Where the initial tension comes from, and how to maintain it, remain open.

## Three ways to follow the same request

All use the middle body drawing, symmetric motion and assumed floor friction of 0.3. The two ramps and pauses follow the earlier experiment with the revised initial lengths. The first pause ends at 1.5 seconds. The last column shows the lowest point of either foot at 3 seconds. The table uses the 0.25 ms step.

| Model | Largest length error | Floor load after first pause | First step without floor force | Final clearance |
| --- | ---: | ---: | ---: | ---: |
| Ideal tracking | Imposed | 151 N | 1.627 s | 10.11 mm |
| Speed only | 0.311 mm | 170 N | 1.650 s | 10.03 mm |
| Speed plus length correction | 0.106 mm | 151 N | 1.639 s | 10.11 mm |

The [drive replays](../project/drive-transfer.json) evolve one shared motion for two identical motors. Each run keeps the body, shaft speed, current, line lengths and battery charge continuous. We use the existing drive and battery equations and sample a speed request every 5 ms. The second variant also corrects the difference between requested and actual length. These tests use ideal measurements, an engaged drive and no brake application. They do not run the separate ascent supervisor, which assumes established support. Early in the transfer the wall is unloaded.

## What the numerical checks show

- Both drive variants went from sticking to sliding to release at 0.50 and 0.25 ms. Neither reloaded the floor. The weaker row carried at least 30% of total wall load while the feet were free. Current requests stayed inside the model's clipping bounds. Halving the step changed the first unloaded time by at most 1.25 ms and final clearance by less than 0.008 mm.
- On the finer grid the two drives drew 248.7 J from the bus with speed alone and 200.6 J with length correction. The difference came mainly during pauses. The corrected model kept moving slightly during the pauses, while the speed-only model often held still under current. The gearbox model changes behaviour near zero speed. Treat energy use here as sensitive to that assumption.
- The corrected run included about 0.99 J of work from the assumed tail tension, accounted for separately. The battery model does not explain the supply of this work. In the motor runs peak body energy imbalance stayed below 0.001 J and the drive ledger closed within 0.00000001 J. These checks cover numerical consistency only.
- This test does not establish hardware performance, physical fit or human safety. The continuous climb checks how the same state evolves through the next nine seconds.

## Reproduce

Use the [same dependencies](posture-path.md). Write the drive report to a fresh path and compare with the tracked report before running the matched control, which checks the tracked report's input hashes.

```sh
python -B -m scripts.drive_transfer --output tmp/check-drive-transfer.json
python -B -m scripts.transfer_control --output tmp/check-transfer-control.json
python -B -m unittest scripts.test_drive_transfer scripts.test_timed_floor
```
