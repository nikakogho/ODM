# Connected-battery diode event defect

The first combined inverter/pilot-power-loss continuation fails immediately
after the 0.8 s injection. The accepted physical state is retained at 0.8 s;
no post-fault trajectory is credited. `work/n10-combined-power-loss-v1` records
the failure and unchanged sources. A reference-backend local reproduction
in `work/n10-diode-root-diagnostic-v1` fails in 9.111 s at endpoint validation.
The rejected trial has positive 118.21 A while retaining the negative diode
branch. This is an invalid numerical trial, not a predicted device current.

Code inspection identifies a Python closure issue: `diode_event` captures
the variable `sign`, which the later battery-event construction loops reuse.
When the battery is connected, those loops leave `sign=+1`, so a negative
current extinction has the wrong event function/direction. The existing
inverter tests largely use `bms_open=True`, which skips those loops and
therefore misses this combination.

`scripts/test_n10_diode_battery_scope.py` now checks both current signs with
the battery both connected and disconnected. Before the repair, exactly the
connected/negative subcase errors; the other three succeed. The source-frozen
receipt is `work/n10-diode-battery-scope-failing-v1`. This is not a numerical
tolerance problem and does not justify changing the physical diode law.

The intended minimal repair is to bind the diode branch as a function default
when constructing its event. Apply it after the current source-frozen nominal
and pneumatic-fault campaigns finish, then run the new four-subcase regression,
existing diode/battery/dump tests and the retained local failure. Afterwards,
repeat the combined-loss continuation at both tolerances. The first failure
and this test gap remain in the record. The parallel pilot-only probe does
not enter the unpowered inverter branch and can be assessed independently.

## Separate pilot-only result and independent mechanical check

`work/n10-pilot-power-loss-v1` completes the 0.4-to-1.3 s diagnostic in
257.854 s with unchanged sources. Power is removed from the brake pilot at
0.8 s, while the inverter remains powered. The brake locks at 0.907775 s;
by 1.3 s it has generated 0.794130 J friction heat and the controller still
draws approximately -45.77 A actual motor current. The payload remains in
motion at -0.181154 m/s even though the drum is held. This is not a safe-stop
or nominal mission pass, and routine rated brake duty is not established.

The saved environment explicitly has zero air density and strain viscosity.
For this taut straight one-cell, fixed-length boundary, the independent scalar
equation has inertia `m + rho*L/3`, gravity mass `m + rho*L/2`, and stiffness
`EA/L`. Its closed-form oscillation matches all 41 held-tail observations:
maximum position error 2.89e-15 m and velocity error 1.344e-13 m/s. Frequency is
7.43045 Hz, displacement amplitude 3.89413 mm and speed amplitude 0.181805 m/s.
This diagnoses behavior of the declared undamped model, not numerical
instability or measured behavior of an actual rope. It does not authorize
inserting convenient damping to claim a stop.

The oracle and its three elementary checks are in
`scripts/n10_held_payload_oracle.py`, `work/n10-held-payload-oracle-v1`, and
`work/n10-held-payload-oracle-tests-v2`. Its first artifact attempt selected
both sides of a zero-time event by clock alone and rejected the
pre-event slipping row; selection now starts at the actual post-event row.
Power-loss probes now request a full 91-point actual-time grid for future
refinement. Seven focused sampling/injection/comparison checks pass; their
synthetic orchestration fixtures are not new physical simulation evidence.

## Minimal event repair and fresh campaign

The event now binds its diode sign at construction. Twenty-two focused
diode/battery/dump/thermal tests pass in `work/n10-diode-event-repair-tests-v1`
(80.526 s, unchanged sources), including the previously failing connected-
battery negative-current case. No current clamp, sign tolerance, diode law or
acceptance threshold was changed.

`scripts/run_n10_power_loss_campaign.py` creates a fresh 0.41 s service prefix
under this runtime and branches from its actual 0.4 s motion checkpoint. It
then runs combined loss, no-loss control, pilot loss and inverter loss at
1e-7/1e-8 tolerances, retaining 91 samples per diagnostic and comparing actual
event sequences. Each case has a 600 s review budget. Only compiled code is
reused; no case inherits another case's physical state. Nine orchestration,
sample-grid, injection and comparison tests pass before the physical campaign.
Physical fault outcomes remain separate from its numerical pass field.
