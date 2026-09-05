# Stage 4C — Event-driven traction drivetrain

**Development simulation:** PASS  
**Hardware-prediction gate:** OPEN  
**Human-use gate:** OPEN / NOT APPROVED

This 1D simulation joins the previously separate architectural pieces in their
intended load-path order:

`motor → load-disconnecting torque limiter → spring-applied brake → 16:1 gearbox → bistable tooth clutch → supported traction capstan → low-tension storage spool`

It explicitly resolves slack-to-taut pickup, line elasticity and damping,
capstan traction/slip, clutch engagement state, brake timing, torque-limiter
trip, capstan/output inertia, storage radius, and an energy ledger. It does not
yet include the Stage 5 sampled controller, electrical transients, regeneration,
thermal state, backlash, or empirically measured rope/capstan friction.

## Case results

| Case | Peak tension (N) | Peak current (A) | Slip (m) | Final height (m) | Limiter trip | Energy residual |
| --- | ---: | ---: | ---: | ---: | :---: | ---: |
| nominal_takeup_and_ascent | 1820.1 | 53.3 | 0.000 | 0.720 | no | 0.11% |
| low_friction_contamination | 816.3 | 49.7 | 0.571 | 0.000 | no | 0.27% |
| power_loss_fail_safe_stop | 1967.2 | 53.3 | 0.000 | 0.318 | no | 0.23% |
| snag_torque_limiter_trip | 3498.5 | 91.8 | 0.000 | 0.313 | yes | 1.01% |

The low-friction case is intentionally a detected failure, not a passing way to
lift: at `μ = 0.08`, six wraps and a 40 N tail provide only about 816 N of
traction, less than the 1,569 N static weight of the 160 kg moving mass. The
nominal `μ = 0.12` assumption must eventually be replaced by a conservative
measured rope/capstan friction map.

## Event times (seconds)

| Case | Clutch locked | Line taut | Lift-off | Power loss | Snag | Limiter trip | Capstan stopped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| nominal_takeup_and_ascent | 0.4000 | 1.1380 | 1.2852 | — | — | — | — |
| low_friction_contamination | 0.4000 | 1.1380 | — | — | — | — | — |
| power_loss_fail_safe_stop | 0.4000 | 1.1380 | 1.2852 | 3.0000 | — | — | 3.0604 |
| snag_torque_limiter_trip | 0.4000 | 1.1380 | 1.2852 | — | 3.0000 | 3.1572 | 3.2812 |

## Component loading represented

- 250 N m Mönninghoff Type 556 size-23-class bistable tooth clutch; the model
  limits engagement to near-zero relative speed and applies a 1.5 torque factor.
- 9.8 N m Mayr ROBA-servostop-class spring-applied brake on the gearbox input,
  equivalent to 144.3 N m at the output after the assumed gearbox efficiency.
- 6.5 N m Mayr EAS-compact size-01-class load-disconnecting limiter on the input,
  equivalent to 95.7 N m at the output.
- Neugart PLE080-class 16:1 gearbox basis: 102 N m declared continuous output
  screen and 192 N m catalog maximum screen. The snag transient reaches 144.3
  N m through the stopped load path, above the continuous figure but below the
  maximum; duty-cycle and emergency-stop-energy approval remain vendor questions.

## Development checks

- [x] `nominal_clutch_engages_only_at_low_relative_speed`
- [x] `nominal_ascent_reaches_half_metre`
- [x] `nominal_current_stays_inside_motor_limit`
- [x] `nominal_line_tension_stays_inside_operating_limit`
- [x] `nominal_capstan_does_not_materially_slip`
- [x] `clutch_torque_in_all_cases_has_required_safety_factor`
- [x] `low_friction_case_exposes_slip_and_prevents_lift`
- [x] `power_loss_brake_stops_with_small_drop`
- [x] `brake_torque_never_exceeds_rating`
- [x] `all_transient_output_torque_stays_below_gearbox_maximum`
- [x] `snag_trips_limiter_and_applies_stop`
- [x] `energy_ledger_closes_within_two_percent`
- [x] `nominal_time_step_refinement_is_converged`

## Numerical check

- Base-to-fine final-position change: `0.00004231 m`
- Base-to-fine peak-tension change: `0.1499 N`
- Deliberate moving engagement probe rejected: `True`

The result is a credible architecture-development model, not evidence that a
particular assembled mechanism is safe. Exact order codes, interfaces, dynamic
test data, and component-vendor approval are still unresolved.
