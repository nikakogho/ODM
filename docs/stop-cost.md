# The cheaper brake price covers a holding rating

**Keep both examples out of the design.** At the regular rope price, adding two static-rated units to the [robot joint estimate](joint-cost.md) brings listed new costs to **$1,815.99**. With the earlier $416.29 purchase, that is **$2,232.28** before the remaining gaps. A second example documents moving loads, but its pair alone weighs 20.8 kg. Neither establishes a complete stopping system.

[Budget comparison](http://127.0.0.1:8765/#budget) · [Sources and prices](../project/stop-inputs.json) · [Calculated results](../project/stop-cost.json)

## The cost of two examples

Use two units to match the two simulated paths. Add their bare weights to the previous partial inventory, which already exceeded 20.79 kg. The estimates keep the same 50 m line inventory, one harness, two limiter allowances and one example pack. These are separate price and mass comparisons. No product has been inserted into the model.

| Catalogue example | Published torque | Added weight | Partial equipment weight | Added price |
| --- | --- | ---: | ---: | ---: |
| [ATO POB-S150](https://www.ato.com/30-nm-electromagnetic-power-off-brake) | 30 Nm static | 3.6 kg | Over 24.39 kg | $299.72 |
| [Stromag NFF 4, table 1](https://hvhindustrial.com/storage/pdfs/Stromag-NFF-Electromagnetic-Spring-Applied-Brake.pdf#page=7) | 44 Nm static, 40 Nm nominal dynamic | 20.8 kg | Over 41.59 kg | Unknown |

ATO lists $149.86 and 1.8 kg each. Its timing fields use velocity units, so we did not interpret those numbers as delays. The NFF rating refers to specified friction conditions including a 1 m/s friction speed. The two products have different documented functions. The [previous used pair](drive-prices.md) at $727.10 assumed a different transmission, so these prices cannot establish savings against equivalent hardware.

Even using the sale rope price, the ATO example puts the partial project at $2,177.29. Setting aside the full $258 limiter allowance leaves only $80.71 against the historical comparison for that function and all other gaps. At the regular price that falls to $25.72. The model still needs a credible account of stopping, cooling, interfaces, independent protection, site equipment, review and delivery. Complete mass and cost stay unknown.

## Why a static figure cannot settle the question

The [newest round trips](stance-return.md) kept the motors active and used no brake. We therefore analysed the [earlier interruption](descent-loss.md) separately. Its virtual model starts above the floor with 30 kg of gear, uses a different mass split and keeps the electrical bus alive. The three seconds after interruption include a prescribed braking response. The earlier [energy analysis](return-energy.md) aggregates both sides. Here we inspect each simulated output separately.

| Wearer | Step | Brake work per side | Work per radian in the busiest 50 ms | Work per radian in the 50 ms with largest gap to 40 Nm |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 0.25 ms | 18.82 J | 25.60 Nm | 42.21 Nm |
| 120 kg | 0.25 ms | 52.58 J | 38.44 Nm | 51.75 Nm |
| 120 kg | 0.125 ms | 52.54 J | 38.41 Nm | 51.75 Nm |

Looking only at the largest burst of work would miss the issue. For 120 kg on the finest grid, **285–335 ms after interruption**, the left side absorbed 11.09 J over 0.2144 rad. A hypothetical constant 40 Nm over that same travel accounts for 8.58 J, leaving 2.52 J of the recorded work unexplained. The table reports work divided by travel, an angle-weighted average, not an instantaneous maximum. We computed the difference before rounding.

We scanned every contiguous window of 10, 25 and 50 ms. For each duration we separately maximised work and the difference between work and 40 times absolute angular travel. The gap remained positive on both sides at all three durations on both finer 120 kg grids. The original 0.50 ms result failed the numerical energy check and stays in the data. At 60 kg the largest 50 ms gap is only about 0.03 J over a very small angle.

The [calculation](../scripts/stop_cost.py) verifies all five trace hashes, reconciles each side's energy and checks that the recorded angles never became positive. As a cross-check on reversals within a step, the [coupled model](../simulation/src/odm_sim/stage12a2_energy_ports.py) charges motor friction on absolute travel. This matched 1.728 J per radian of absolute recorded displacement within 1e-12 J per step. Brake work here is the equivalent output term in that model. We cannot assign all that heat to one component.

## Decision

The 40 Nm comparison tests whether an assumed output could reproduce **this particular motion**. It is neither a required hardware rating nor a measured ceiling for a product. A different braking response would change the motion. The [limited output replay](limited-stop.md) tests that consequence in the unoccupied model. Keep the failed landing at 120 kg and startup from slack open. No hardware is selected and no human use is authorised.

## Reproduce

Use the [energy replay folders](return-energy.md#reproduce) and a fresh output path. The offline tests use tracked reports only.

```sh
python -B -m scripts.stop_cost --folder tmp/check-energy --output tmp/check-stop-cost.json
python -B -m unittest scripts.test_stop_cost scripts.test_joint_cost scripts.test_return_energy
```
