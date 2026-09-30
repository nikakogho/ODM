# N10D.2f.2 inverter control-power-loss contract

Zero command, loss of gate/control power, and physical phase isolation are
different. The current runtime owns powered zero-current control and the
explicit isolated-phase snubber. The opt-in equivalent-DC rectifier now adds
passive diode conduction after loss of gate/control power, with a provisional
1.2 V aggregate forward drop and 0.01 ohm path resistance. It is not a detailed
three-phase or bought-VESC model and does not prove a real controller's fault
behavior. Mechanical and inductive energy cannot disappear at the switch.

Actual phase current selects its extinguishing diode branch. At zero current,
back-EMF versus bus plus diode drop decides whether the bridge blocks or
regenerates. Localize current-zero and voltage-onset events on the shared clock;
retain branch-side memory at exact boundaries. Semiconductor loss remains in
the inverter/ESC heat owner. Motor isolation retains precedence and its separate
snubber owner. The optional dump is explicitly independently bus-powered; its
control supply is not silently identified with the inverter's gate supply.

Checks: both current and rotation directions, diode blocked/conducting limits,
analytic fixed-rotor current extinction, current/energy continuity versus a
powered zero command and isolation, regenerative bus charging after gate loss,
onset from zero current, event refinement, exact restart and invalid branch
rejection. Event-root rounding corrections must be separately reported, never
claimed as physical dissipation. Coupled loss of multiple control supplies is
an explicit later fault scenario, not a free safe-stop assumption.

Checkpoint result: `work/n10-inverter-join-tests-v1`, 41 selected tests pass,
zero failures/errors/skips, sources unchanged, 94.406 s. Six inverter checks
include analytical current extinction in both directions, actual rotating
regeneration in both directions at two tolerances, voltage onset and grazing
departure, distinct zero-command/diode/snubber outcomes, restart and explicit
step bypass rejection. Surrounding battery, dump, valve, thermal-capacity,
restart and legacy electrical tests also pass. This is not a full regression.

An initial test incorrectly expected the isolated snubber current to remain
positive at 0.5 ms. The actual rotating motor's back-EMF reverses that current
through the resistive snubber; the corrected test requires negative current
and owned snubber heat. No physical law or acceptance tolerance was altered
to make that expectation pass. These short reduced traces do not establish
longer loaded service stopping or actual controller behavior.
