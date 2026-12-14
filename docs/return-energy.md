# Does coming down recharge the battery?

**For part of the descent, yes. Over the full return the virtual battery lost energy.** At 60 kg the model recovered 87.9 J while its target moved down, then used 111.5 J just settling at the bottom. At 120 kg the corresponding figures were 71.7 J and 96.6 J. Keep the battery and braking questions separate when comparing [cheaper drives](drive-window.md).

[Compare the trips](http://127.0.0.1:8765/#overview) | [Recorded results](../project/return-energy.json) | [Earlier motion](return-trip.md) | [Interruption](descent-loss.md)

## Battery use by phase

All figures are joules for both drives combined, using the 0.25 ms step. Positive values mean the battery supplied energy. Negative values mean it gained charge. These are simulated changes in chemical energy. The wearer masses exclude 30 kg of assumed gear.

| Interval | 60 kg | 120 kg |
|---|---:|---:|
| Start through top hold | 1,057.7 | 2,014.4 |
| Second brake release | 15.6 | 40.1 |
| Moving target on the way down | -87.9 | -71.7 |
| Settling after the target stops | 111.5 | 96.6 |
| Final brake application and hold | 28.5 | 55.3 |
| **Return from release through final hold** | **67.8** | **120.3** |
| **Whole trip** | **1,125.5** | **2,134.7** |

The intervals use controller events. Body motion can continue after the target stops. The model starts already supported and returns to a supported hold. There is no landing. The [virtual floor](floor-response.md) is a different experiment.

## Where the energy goes

From the second brake release through settling, **before** final brake application, both line drives together received 399.2 J at 60 kg and 701.9 J at 120 kg after subtracting take-up. Incoming mechanical work did not all reach the battery.

| Energy during that interval | 60 kg | 120 kg |
|---|---:|---:|
| Reverse line work | 408.4 | 702.7 |
| Line work in the opposite direction | 9.2 | 0.8 |
| Gear losses | 62.1 | 105.5 |
| Motor friction | 59.1 | 57.4 |
| Motor winding heat | 219.5 | 513.2 |
| Controller losses including idle power | 97.2 | 89.6 |
| Battery internal losses | 0.6 | 1.3 |
| Gross battery draw | 182.8 | 251.8 |
| Gross battery charge | 143.5 | 186.8 |
| **Net battery use before final braking** | **39.2** | **65.0** |

Gross charge and draw count negative and positive battery work separately. The rounded rows are different views of the same flow. The largest loss was winding heat. The modeled brakes did essentially no work during this interval. The [full records](../project/return-energy.json) separate rotor kinetic energy, each side's work and the high-tension and tail contributions. They cannot establish real winding temperatures or pack performance.

## When drive commands are interrupted

Compare the same three seconds starting at 15.680 s for 60 kg or 14.735 s for 120 kg. The earlier model removes drive commands immediately. The bus stays powered. Each interruption changes how far the body travels.

| Wearer | Trip | Reverse line work | Brake work | Net battery use |
|---|---|---:|---:|---:|
| 60 kg | Normal | 205.5 J | 0.0 J | -62.6 J |
| 60 kg | Interrupted | 36.8 J | 37.6 J | 29.9 J |
| 120 kg | Normal | 352.1 J | 0.0 J | -53.7 J |
| 120 kg | Interrupted | 109.3 J | 105.2 J | 29.8 J |

Brake work can exceed reverse line work because the rotating parts also slow down. Controller losses account for about 30 J in each interrupted window. The difference in battery charge between the runs cannot all be attributed to the brakes. The model also stops moving sooner. An actual loss of all electrical power and the braking performance of the catalogue examples remain unknown.

**Keep the failed comparison.** The 120 kg interruption at 0.5 ms still exceeded the original 0.02 J limit for disagreement between line and body work. The drive energy balance can close even when that separate check fails. The table uses 0.25 ms throughout. With 120 kg the maximum disagreement fell from 0.0351 J at 0.5 ms to 0.0173 J at 0.25 ms and 0.0086 J at 0.125 ms. The last two steps gave 105.16 and 105.07 J of brake work during the interruption.

## How the comparison works

The [recorder](../scripts/return_energy_cases.py) reads the original simulation after each completed step. It uses the integrated angular travel over that step, including reversals, and the input tension seen by each drive. Take-up and payout are classified by the signed work of each side in each step. There is no speed threshold here. The [earlier ascent comparison](drive-window.md) instead sampled speed at the start of each step and excluded speeds below 1 mm/s in magnitude.

The [audit](../scripts/return_energy.py) checks both line lengths, both motor and controller balances, the battery current and state of charge, body work and the original energy residuals. It matches every replay to the saved frame hash and requires identical energy histories before each interruption. The signed battery work equals net line work plus the change in rotor kinetic energy and losses in gears, friction, brakes, windings, controllers and battery. The line calculation uses the tension difference. Tail work is added separately when comparing with the body calculation.

The [starting charge comparison](charge-replay.md) replays the recorded electrical demand with a nearly full pack. Both wearer cases expose energy the model cannot assign.

## Reproduce

Use the original quiet archive described in the [return study](return-trip.md) and fresh output paths. The [tests](../scripts/test_return_energy.py) use only tracked files.

```sh
python -B -m scripts.return_energy_cases --original tmp/roll-cases-299 --folder tmp/check-energy
python -B -m scripts.return_energy --folder tmp/check-energy --output tmp/check-energy.json
python -B -m unittest scripts.test_return_energy scripts.test_return_trip scripts.test_descent_loss desk.test_server
```
