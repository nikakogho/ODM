# Does less carried line improve the standing result?

**The 45.72 m comparison removed 0.351 kg and retained the same 108 of 128 drawings.** At 40 m the model lost one passing drawing despite the larger weight reduction. Keep 50 m as the reference for existing motion results. The smaller inventories are virtual mass comparisons only.

[Saved results](../project/nine-stock.json) | [Calculation](../scripts/nine_stock.py) | [Original standing comparison](nine-hip-joint.md) | [Price and payout comparison](nine-line-cost.md)

## What changes in the model?

Three quantities matter separately.

- **Purchased stock** is the amount priced. The [historical comparison](../project/joint-inputs.json) used 60.96 m of stock. The unused 10.96 m is outside the original moving mass.
- **Carried inventory** is the combined allowance across both sides. The [earlier inventory](line-inventory.md) used 50 m at an assumed 82 g/m, or 4.10 kg. The simulation keeps that allowance with the lower body throughout the motion. It does not transfer mass between the wearer and the deployed spans.
- **Paid length** is the instantaneous length in the simulated line law. The [motion solver](../scripts/timed_floor.py) supplies it to the [elastic and damping calculation](../simulation/src/odm_sim/stage12a2_energy_ports.py). The [static calculation](../scripts/entry_length.py) checks the result against the amount available on each side. Changing the available amount alone leaves stiffness unchanged at the same paid length. It also leaves the [moving mass](../simulation/src/odm_sim/e02_engineering_inputs.py) unchanged unless the equipment inputs are updated separately.

The [allocation](../project/layout-split.json) counts the line once. The lower segment contains 4.10 kg for line, 2.11 kg for the harness and 0.80 kg for rollers. About 3.49 kg of frame is then [transferred](../scripts/nine_detour.py) from the upper segment to the lower one. We checked that split in eight revised-layout runs, covering the short and tall models at 60 and 120 kg at both time steps. The tall 120 kg runs still stop at 22 seconds.

## Same geometry, different mass

| Combined inventory | Line mass | Gear with nominal power mass | Gear with larger allowance | Passed nominal | Passed larger allowance | Passed both |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 m | 4.100 kg | 30.511 kg | 31.560 kg | 115 | 108 | 108 |
| 45.72 m | 3.749 kg | 30.161 kg | 31.209 kg | 115 | 108 | 108 |
| 40 m | 3.280 kg | 29.691 kg | 30.740 kg | 114 | 107 | 107 |

We reused the curved right hip panel and the same equipment placement. Of 128 drawings, 116 cleared the sampled surfaces. We checked each survivor across the 60–120 kg wearer interval on nine frame models for each power allowance. A drawing counted once if it passed both mass cases. The 50 m control reproduced both original groups separately.

We placed the change in line mass at the assumed lower centre before the frame transfer, leaving the frame and upper mass unchanged. The [standing equation](../scripts/nine_depth_stance.py) then changes both the total weight and its moment. Removing mass there can move the balance point closer to the heel. The 40 m comparison lost one drawing and gained none.

These calculations do not establish required line length, storage space, physical fit or powered motion with a different inventory. A changed motion comparison would need consistent segment masses, centres, inertias and local coordinates. The archived 82 g/m price example does not establish the elastic properties of the modelled line.

## Reproduce

Use the contact study environment and the scratch recordings from the [hip comparison](nine-hip-cell.md#reproduce). The optional `--cache` accepts the same verified pose data as the [joint comparison](nine-hip-joint.md#reproduce).

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_stock --folder tmp/hip-repeat --output tmp/stock-repeat.json
python -B -m unittest scripts.test_nine_stock
```
