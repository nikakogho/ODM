# Can two compressive contacts keep the simulated load upright?

**Yes, after a separate calibration for each mass.** All five simulations completed the preattached half-metre ascent, stop and hold. Neither contact lost pressure. The point where the combined wall force acted moved as the contacts compressed, without a command telling it where to go.

**Keep this contact law for further modelling.** The calibration used each case's known initial balance. Both the starting compression and the positions of the virtual tips in the lower body's own coordinates varied with mass. These results leave open whether one adjustable arrangement can cover different people.

| Simulated person | Final rise | Peak rise | Lowest share of either row | Height of combined force above mass centre |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 495.5 mm | 569.2 mm | 42.72% | 9.2–44.1 mm |
| 90 kg | 496.9 mm | 561.3 mm | 37.74% | 96.9–161.0 mm |
| 120 kg | 497.7 mm | 555.8 mm | 15.08% | 266.1–340.3 mm |

The table uses the 0.5 ms runs. The largest overshoot was 69.2 mm against the existing 75 mm limit. All five runs missed the separate feet-only screen. No ground or brace force contributed.

## Two different questions

The [protocol](../work/contact-rows-v1/protocol.json) was committed in `4802da7c` before the runs. The [earlier comparison](contact-passive.md) showed that holding a single reaction at its original height above the moving centre of mass led to excessive tilt. Here two reactions can change independently as the body moves. Their distribution determines where the combined force acts.

**Can the recorded forces be split between two points?** The [inverse calculation](../scripts/contact_inverse.py) followed two markers attached to the rotating lower body across 3,697 saved frames at seven simulated person masses. Both rows could push while matching total normal force and pitch moment in every frame. The [smallest share](../work/contact-rows-v1/inverse.json) was 15.11%. Tiny lateral offsets reached 0.114 micrometres, so this reconstruction matches the vertical-plane balance only. It does not predict the forces the contacts would produce.

**Can the contacts produce a useful motion on their own?** The [forward simulation](../scripts/contact_rows.py) starts each case from its original prepared equilibrium, with 66.743 kg of equipment modelled separately. The two initial heights borrow only the vertical offsets from the [static comparison](../simulation/configs/contact-fixture-v1.json). The initial force split sets each row's compression once, including a correction for its initial closing speed. This calibration differs by person mass and assumes the original equilibrium is already known.

After initialization the model uses the full 3D lower-body pose and angular velocity. Both free tips rotate with the lower body. Each row receives half the [original model's](../simulation/scenarios/integration_i2_supported_transition_3d.json) normal stiffness, closing damping and force cap. A separated tip contributes zero. A compressed tip generates force from its own penetration and closing speed. The two forces act normal to the wall at their projected points. No controller selects the contact height during motion. The ascent controller and brake logic remain active.

## Checks and limits

Halving the timestep to 0.25 ms changed final rise by 0.0087 mm at 60 kg and 0.0105 mm at 120 kg. Peak tension changed by 0.0024 N and 0.203 N respectively. Both pairs agree within the [original limits](contact-first-contract-2026-10-23.md) of 2 mm and 2 N. The 90 kg result has one resolution.

- The initial frame, equilibrium preparation and model inputs matched their archived counterparts. The largest discrepancy in any initial force or moment component was below 1.5 × 10⁻¹¹ in SI units.
- The lowest row share across all integration stages was 15.0845%, above the 10% screening threshold. The forward calculation retained lateral effects. Maximum yaw moment from the wall was 0.000162 N·m.
- Maximum body, rotor and interface energy discrepancies were below 0.000015 J, 1.6 × 10⁻¹¹ J and 0.00335 J respectively. The summed tip power matched the combined wall force and torque power to within 3 × 10⁻¹⁶ W. This checks the simulated accounting only.

The forward runs cover three nominal mass cases with a straight preattached start. They do not test start-up from an unknown pose, off-centre loading, power loss, other masses, physical compliance, contact dimensions, long-term stability, fitting or human use. Only the two initial vertical offsets came from the static fixture. Its other geometry and its results do not transfer.

## Reproduction

The [saved report](../work/contact-rows-v1/summary.json) records each trajectory's checks, energy diagnostics, row contact audit and endpoint timestep comparison. The [controls](../scripts/test_contact_rows.py) also check initial position and loading, unilateral separation, rotational velocity, torque and work rate. Run from the repository root with a fresh output path for the five concurrent trajectories.

```powershell
python -B -m unittest scripts.test_contact_rows
python -B -m scripts.contact_rows --output tmp/rows-replay.json
```
