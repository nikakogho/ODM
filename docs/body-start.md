# Can the model reuse the original start?

**No. At 110 and 120 kg, the original prepared pose fails both acceleration checks when the lower segment’s share of the modelled person mass changes from 50% to 55%.** The earlier [change in tilt outcome](body-balance.md) includes fresh preparation. This comparison cannot attribute the improvement to the mass split alone.

| Simulated mass | Original 50% | 55% in the original pose | Recorded 55% after rebalancing |
| --- | --- | --- | --- |
| 110 kg | Pass, 20.74% | Fail, 20.74% | Pass, 35.29% |
| 120 kg | Pass, 15.14% | Fail, 15.14% | Pass, 27.31% |

Percentages show the smaller contact’s share at time zero. The frozen points carry the same forces because their pose and velocity remain unchanged. The centre of mass moves when the split changes, so the [initial equilibrium model](../simulation/src/odm_sim/integration_i2_supported_transition_3d.py) now expects a different wall reaction. Both frozen starts clear the 10% share check but miss the [required force and moment match](../scripts/contact_rows.py), whose component tolerance is 10⁻⁷ in SI units.

| Frozen start at 55% | Excess normal force | Pitch error | Peak segment acceleration | Peak angular acceleration |
| --- | ---: | ---: | ---: | ---: |
| 110 kg | 113.39 N | −12.54 N·m | 0.681 m/s² | 3.617 rad/s² |
| 120 kg | 127.22 N | −26.27 N·m | 0.844 m/s² | 4.621 rad/s² |

The last two columns use the active equilibrium law, as the [original initialization checks](../simulation/src/odm_sim/e02_engineering_inputs.py) do. Their limits are 0.05 m/s² and 0.05 rad/s². Speed, angular speed and joint gap still pass. As a separate diagnostic, substituting the actual frozen contact forces also exceeds both thresholds, giving 0.0814 m/s² and 0.6870 rad/s² at 110 kg and 0.0929 m/s² and 0.7847 rad/s² at 120 kg.

The [calculation](../scripts/body_start.py) used the two archived 0.25 ms controls. It reproduced the original line tensions, accelerations, contact points and force and moment checks to stored precision. It took no simulation steps and solved no new registration. The [55% record](../project/body-balance.json) preserves its pass flags and contact residuals, but lacks the full rebalanced starting pose and numerical acceleration values. Testing the old registration on that different pose remains unresolved.

**Follow-up.** [Reproducing the missing starting poses](body-registration.md) matched both saved initialization hashes. All four swaps failed.

[Results](../project/body-start.json) · Run `python -B -m unittest scripts.test_body_start` for checks. With both original traces in `tmp/span-motion-v1`, these also repeat the calculation with integration and registration solvers disabled and verify the wall reaction independently.
