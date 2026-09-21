# Motor convention audit: the active branch is still a proxy

The manufacturer's 140 KV curve was already used in Stage 3. This is not a
newly discovered source. The current rotating branch instead uses an
energy-consistent reciprocal scalar motor, with ideal KV-derived torque/back
EMF constant, 0.15 ohm equivalent resistance and assumed viscous drag.

`work/r07-motor-convention-audit-v1` compares that **motor-only, steady, 48 V**
proxy against the historical curve inputs. It excludes ESC, battery, gearbox
and control, and does not claim to reproduce an entire joined trajectory.

| Quantity | Published curve input | Active scalar proxy |
| --- | ---: | ---: |
| No-load speed | 6500 rpm | 6698.4 rpm |
| No-load current | 1.5 A | 1.0284 A |
| Current at 6078 rpm | 22.5 A | 30.5714 A |
| Shaft torque at 6078 rpm | 1.5114 N m | 2.0216 N m |

This is enough discrepancy to prohibit claiming the active branch is
curve-calibrated. It is not proof that real losses have been over- or
underestimated by a fixed factor. The current convention, commutation and
temperature dependencies still need explicit treatment.

The curve's 0.0335 ohm **phase resistance** must not replace an equivalent
terminal resistance without a convention mapping. Stage 3 already distinguished
these: its equivalent resistance is 48/323.1 = 0.1485608 ohm, quite close to
the active 0.15 ohm. Its separately fitted torque and back-EMF constants cannot
simply be copied into the reciprocal conservative motor port either: any
difference in converted power needs an explicit physical/loss interpretation.

Three tests pass: reciprocal power balance in motoring and regeneration,
rejection of unconverted phase resistance/nonfinite inputs, and the analytic
no-load root. These verify this comparison code, not the hardware model.
No existing physical parameters or saved trajectories were changed.

Next computer work: a declared motor-equivalent parameter family with loss
ownership and passivity checks, followed by sensitivity runs. Actual current
convention and thermal calibration remain unmeasured. Neither the curve's
extrapolated stall point nor its 163 A maximum-output point is a permitted
continuous operating rating.

Source: [manufacturer 48 V curve](https://cdn.shopify.com/s/files/1/0011/4039/1996/files/63100-140KV-48V.pdf?v=1735636721),
also recorded in `simulation/scenarios/stage_03_electrical_1d.json` and
[Stage 3](stage-03.md). This audit does not resolve the user's exact motor
shaft variant or ESC revision.
