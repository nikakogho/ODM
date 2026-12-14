# What changed at 110 kg?

**Eight of nine cases stayed above the 10% minimum at both time steps.** One fell to 9.25%. All nine completed the virtual climb. Finishing the ascent and keeping both contacts sufficiently loaded are separate outcomes in this model.

| Equipment assigned to lower segment | Quiet | Forward | Reverse |
|---|---:|---:|---:|
| 40% | 31.65% | **9.25%** | 32.31% |
| 45% reference | 38.83% | 16.27% | 31.55% |
| 50% | 45.03% | 22.39% | 27.21% |

Each number is the lowest share of wall reaction at either contact across all force evaluations at 0.25 ms. The model assigns 55% of person mass to the lower segment and carries the same [62.143 kg estimate](carried-mass.md) in every case. We recalculated the start separately for each row. Forward gave the smallest share in each row here and at 120 kg. At 60 kg the opposite direction gave the smallest share. [Compare all three masses](http://127.0.0.1:8765/#carried) or see the [endpoint study](carried-reverse.md).

The [earlier 110 kg tilt](body-balance.md) occurred with 50% of person mass on the lower segment. The earlier 55% comparison already completed with a 12.78% minimum at the 45% equipment setting. The new result of 16.27% uses a different equipment total. Crediting the change in equipment alone with eliminating the tilt would overlook the change in person distribution and preparation.

## Why these results cannot locate the gear

The [initializer](../simulation/src/odm_sim/e02_engineering_inputs.py) adds two contributions to the lower segment. It uses the rest of the mass for the upper segment. The radii used for inertia stay fixed. Two sets of assumptions can therefore produce exactly the same start.

For example, 55% of a 110 kg person plus 50% of the gear puts 91.57 kg on the lower segment. Keeping the same person and gear totals, about 57.82% of person mass plus 45% of gear gives the same result. The table shows the matching person fractions, rounded for display.

| Person | To match 40% gear with 45% gear | To match 50% gear with 45% gear |
|---|---:|---:|
| 60 kg | 49.82% | 60.18% |
| 110 kg | 52.18% | 57.82% |
| 120 kg | 52.41% | 57.59% |

We prepared three reference starts and six matched pairs. All six pairs agreed exactly on scenario, settled state, geometry and initialization report after excluding only the two copies of the input fingerprint. Every pair differed in settled state from its own 55% person and 45% gear reference. The original starts also matched the input and initialization fingerprints from the quiet simulations.

These matches concern initialization only. We did not replay alternate trajectories. Each pair holds person mass fixed because the disturbance scales with it. The fractions are mathematical examples. They establish neither human mass distribution nor a physical placement. Stop tuning the fractions and address adjustment on the full-body drawings separately.

## Verification

The 0.5 and 0.25 ms steps agreed on the 10% decision in every case. Maximum differences were below 0.0008 percentage points for contact share, 0.010 mm for rise and 0.200 N for peak tension. All 18 runs passed the numerical and signed exposure checks. The starts matched across directions at each allocation, including the first 76 recorded frames of each run against its quiet control.

The finer reverse runs at 40% and 45% ended 5 ms earlier and repeated their terminal frame. Those runs had 521 frames and 520 samples each. All other runs had 521 paired recordings. Phase labels differed between frame and sensor at 1.10 seconds in every run and at 9.04 seconds in the 16 runs without the terminal duplicate. The paired state and force checks still agreed.

The [110 kg report](../project/carried-middle.json) and [matched starts](../project/segment-identity.json) can be checked offline with the last two commands. Fresh collection requires the original archived traces in `tmp/span-motion-v1` and unused output paths. The [collector](../scripts/carried_middle.py) limits the study to 18 runs with a 600-second limit per case and 1,800 seconds for collection. The [initialization comparison](../scripts/segment_identity.py) stops after 15 preparations.

```text
python -B -m scripts.carried_middle --folder tmp/middle-repeat --output tmp/middle-repeat.json
python -B -m scripts.segment_identity --output tmp/identity-repeat.json
python -B -m unittest scripts.test_reverse_report scripts.test_segment_identity
node --test scripts/test_balance_view.js
```
