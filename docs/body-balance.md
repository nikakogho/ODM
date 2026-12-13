# Does the simulated climb depend on how the mass is split?

**Yes. Both disturbed climbs went from a tilt fault to completion after the change. The 120 kg case still failed the contact balance check.** Its less loaded contact carried as little as 4.23% of the total wall reaction, below the [existing 10% screen](../work/contact-rows-v1/protocol.json). The result makes the assumed mass distribution and preparation consequential uncertainties. There is no evidence here that 55% describes a real person.

| Positive disturbance | First contact loss at 50% | First tilt fault at 50% | Peak angle at 55% | Minimum contact share at 55% |
| --- | ---: | ---: | ---: | ---: |
| 110 kg | 2.42 s | 5.28 s | 0.007862 rad | 12.78% |
| 120 kg | 2.18 s | 4.00 s | 0.008876 rad | **4.23%** |

Neither changed case lost either contact or reached the model’s 0.20 rad trigger. They experienced the same disturbance waveform as their respective archived cases. Total exposure differs because the runs ended at different times.

All seven undisturbed controls completed at both splits. Peak angles fell slightly at 60–110 kg and rose at 120 kg. A change that removes a simulated fault need not reduce tilt in every condition.

| Mass | Peak at 50% (rad) | Peak at 55% (rad) |
| --- | ---: | ---: |
| 60 kg | 0.001328 | 0.001274 |
| 70 kg | 0.001537 | 0.001445 |
| 80 kg | 0.001805 | 0.001654 |
| 90 kg | 0.002154 | 0.001915 |
| 100 kg | 0.002597 | 0.002243 |
| 110 kg | 0.003111 | 0.002650 |
| 120 kg | 0.002016 | 0.003119 |

## What changed

Follow-up checks kept the [original pose](body-start.md) and then [swapped the contact points](body-registration.md) between both sets of independently settled poses. All four matched starts passed. All four swapped starts failed. The successful runs depend on separate preparation.

The [study plan](../scripts/body_balance.py) changes the lower segment’s share of the modelled person mass from 50% to 55%. That transfers 3–6 kg between segments while keeping total mass, the equipment split, geometry inputs and radii of gyration fixed. The five percentage point change is a sensitivity probe. It has no measured anatomical interpretation.

The [initialisation](../simulation/src/odm_sim/e02_engineering_inputs.py) recalculates inertia and segment positions and settles the model again. The [same rigid pair](../scripts/contact_span.py) is rebalanced at each start and held fixed during motion. The result includes that preparation. It cannot isolate the effect of inertia or predict what an unchanged setting would do. The original `matched_start` flag stays false when the prepared state changes.

Each archived control has a new counterpart at the same integration step, 0.5 ms at 60–100 kg and 0.25 ms at 110 and 120 kg. The two heavier models also repeat the archived [positive pitch disturbance](../scripts/span_disturbance.py), which begins 1.50 s into the simulation. The changed control and disturbance must have identical saved frames through onset. No negative direction, further splits or finer timesteps were added.

## Reading the records

All nine new simulations met the energy checks and completed within 204 seconds per case. Each disturbed start matched its new control through all 76 frames up to onset. The 4,732 frame and sensor pairs agreed on time, centre of mass, velocity and fault code. Reconstructed contact forces summed to the recorded wall reaction in every pair. Seventeen incoming phase labels differed from the corresponding controller labels. Each difference is recorded.

The [controller](../simulation/src/odm_sim/stage12a2_owned_kernel.py) checks [lower segment orientation](../simulation/src/odm_sim/integration_i2_supported_transition_3d.py) relative to its original settled reference. The angle is a three-axis rotation magnitude. Peaks stop at the first recorded fault, or the end of the run if none was recorded. Times reflect the saved 20 ms samples. The first recorded loss means one of two reconstructed wall reactions rounds to zero at six decimals. This is separate from the simulation’s accounting over all force evaluations.

The [historical disturbances](../work/span-disturbance-v1/verified.json) retain sensor events and forces but lack full local orientation records at these steps. Their peak angles stay blank. The original strict verification failed, so the historical events are descriptive comparisons. The [later timing audit](phase-boundary.md) distinguishes an incoming frame label from a controller reading at the same instant. Both are retained here whenever they differ.

The [results](../project/body-balance.json) contain case hashes and diagnostics. Run `python -B -m unittest scripts.test_body_balance` for offline checks. With the original seven full controls in `tmp/span-motion-v1`, the tests also reconstruct the old peaks independently from quaternion dot products. Reproduction requires those files and a fresh output path with `python -B -m scripts.body_balance --output tmp/body-balance-repeat.json`. The nine new trajectories are reduced in memory. Compare their frame and sensor hashes, excluding wall-clock durations.
