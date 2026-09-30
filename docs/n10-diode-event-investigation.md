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
