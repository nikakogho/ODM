# Does the retained equipment estimate change the 120 kg result?

**The disturbed 120 kg simulation still fails the 10% contact-share check.** Reducing the assumed moving equipment by 4.6 kg raised the smaller contact's minimum share from 4.23% to 8.60%. That leaves a 1.40 percentage point shortfall. Both contacts stayed loaded and the model completed the climb in both cases.

| Simulated person | Quiet, 66.743 kg equipment | Quiet, 62.143 kg | Disturbed, 66.743 kg | Disturbed, 62.143 kg |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 39.59% | 38.35% | 40.12% | 41.20% |
| 90 kg | 46.36% | 45.04% | 26.05% | 28.20% |
| 120 kg | 26.48% | 31.63% | **4.23%** | **8.60%** |

The table shows the minimum fraction of total wall reaction carried by the less loaded contact over all force evaluations. The lighter comparison improved this minimum in all three disturbed cases. It reduced the minimum in the 60 and 90 kg quiet controls. The result depends on the condition.

## What is held fixed

The [previous analysis](body-balance.md) assigned 55% of the simulated person's mass to the lower body. The [existing screen](../work/contact-rows-v1/protocol.json) requires at least 10% at every force evaluation. This is a simulation criterion. A completed climb alone cannot settle it.

Both alternatives keep 55% of the simulated person and 45% of the equipment on the lower body. The [historical ledger](climb-scope.md) gives 66.743 kg originally and 62.143 kg for the retained entries. Both comparisons treat all included mass as moving. Applying the same fractions reduces the lower segment by 2.07 kg and the upper by 2.53 kg. This proportional allocation is an assumption. The ledger gives no measured distribution for the removed mass.

At each mass, the model recomputes inertia and settles a new equilibrium with the existing two-contact method. The contact positions then stay fixed relative to the lower segment. The result includes this preparation. No setting transfers between equipment masses. The raw `matched_start` comparison against an earlier 50% person split stays false by design. Initialization and starting frames are checked independently against the quiet case with the same mass allocation.

## Does the 120 kg conclusion survive a different time step?

**Yes for the contact-share criterion.** A [separate replay](../project/carried-step.json) repeated only the two 120 kg retained-equipment cases at 0.5 ms. Both repeated the original 0.25 ms starting states and contact registrations. Both completed the motion, retained positive reactions and passed the individual numerical checks.

| Retained 120 kg case | Share at 0.5 ms | Share at 0.25 ms | Absolute change in final rise |
| --- | ---: | ---: | ---: |
| Quiet | 31.63180% | 31.63145% | 0.00382 mm |
| Disturbed | 8.60048% | 8.59999% | 0.00381 mm |

The disturbed result changed by less than 0.0005 percentage points. Neither time step reached the 10% threshold. In both comparisons, the sampled peak angle differed by less than 0.00000034 radians and the rise difference remained below the existing 2 mm budget. The primary record omitted peak line tension. A [four-case rerun](carried-peak.md) reproduced the archived records and recovered both peak comparisons. The largest difference was 0.032 N, within the 2 N tolerance. The separate contact-share failure remains.

## Scope and reproduction

All four available [archived cases](../project/body-balance.json) reproduced exactly, including the three quiet controls and the disturbed 120 kg case. All twelve runs completed the modelled motion and passed their numerical checks. The two disturbed 120 kg cases failed the separate contact-share check. Their sampled peak angular deviations were 0.008876 and 0.008690 radians respectively, both below the model's 0.20 rad tilt threshold.

Each disturbance matched its quiet control through the first 76 frames. Across all runs, 6,356 frame and sensor pairs agreed on time, centre of mass, velocity and fault code. Fourteen phase labels differed. Both retained 60 kg recordings repeated their final frame. These recording exceptions remain visible in the results.

Each simulated person mass has two equipment totals and two conditions. The positive pitch disturbance follows the [earlier waveform](../scripts/span_disturbance.py) from 1.50 seconds. The primary step is 0.5 ms at 60 and 90 kg and 0.25 ms at 120 kg, identical within each comparison.

The [script](../scripts/carried_balance.py) runs at most twelve unoccupied integrations with the existing 600-second case and 1,800-second investigation limits. It retains [reduced results](../project/carried-balance.json), including numerical checks, hashes, both label streams where they differ, reconstructed load errors and failed screens. No recorded body motions, individual proportions or measured equipment geometry enter this two-body model.

Run `python -B -m unittest scripts.test_carried_balance` for offline checks. Full reproduction needs the original local 60 and 90 kg controls at 0.5 ms and the 120 kg control at 0.25 ms in `tmp/span-motion-v1`. Use `python -B -m scripts.carried_balance --output tmp/carried-balance-repeat.json` with a fresh path. Compare the hashes and outcomes separately from wall-clock durations.

The additional check uses the archived 120 kg control at 0.5 ms. Run `python -B -m unittest scripts.test_carried_step` for offline checks or `python -B -m scripts.carried_step --output tmp/carried-step-repeat.json` for the two coarse cases only.
