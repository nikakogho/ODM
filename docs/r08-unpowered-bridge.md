# Electrical ports and unpowered-bridge boundary

Battery disconnection, active zero duty, an isolated motor with a resistor, and
an unpowered diode bridge are different circuits. The old opt-in R08 network
only represents the first three specified switch combinations; it never proved
the actual purchased ESC's off-state behavior.

The new read-only port observer checks motor KVL and bus KCL and reports motor
terminal voltage, phase current, DC current and isolated-resistor power. Missing
hardware limits remain `unknown`, never `passed`. With a -100 A current and the
assumed 2 ohm isolation resistor, the model predicts +200 V at the motor port,
20 kW instantaneous resistor power and 5 J initially stored in inductance. A
50 V DC bus does not bound that isolated motor-port voltage. This is not a
claim about actual transistor voltage or a verified protection circuit.

## Separate diode-off model

An optional **DC-equivalent** passive bridge port now directs inductive current
back to the DC bus, with explicit diode/resistive heat. At zero current it blocks
unless motor back-EMF exceeds the assumed bus-plus-diode clamp. A separate
motor/gear/finite-capacitor component localizes current-zero and bus-domain
events. It does not silently short a blocked motor or reset current at power loss.

This is still not a resolved three-phase inverter, switching/parasitic model,
automatic BMS/dump controller, or cable-coupled fault simulation. Diode drop and
resistance are editable assumptions, not measured parts. It stops when the
declared 80 V bus-model domain is reached; that is not an intervention that
protects real hardware.

Preliminary retained cases show +/-100 A coil current returning energy to the
bus, raising it from 50 V to about 57.59 V before current reaches zero. A
1000 rad/s back-EMF case reaches about 73.31 V and completes; an initially
1500 rad/s overspeed case reaches the declared 80 V domain in about 4.078 ms and
must stop. These are fault-reference speeds, not intended operating points.

The first overvoltage unit test incorrectly expected the 1000 rad/s case to hit
80 V. The observed 73.31 V result was physically consistent with that initial
back-EMF. A separate, stronger 1500 rad/s fault case tests the unchanged domain
boundary; no voltage or energy threshold was relaxed.

The first eight-case campaign's individual runs are retained, but its summary
writer failed on a NumPy boolean. Its report is incomplete until a fresh run
with tested numerical JSON serialization is complete.

The fresh v2 campaign passes all eight case/refinement checks. Maximum state
difference is 5.69e-8, domain-stop time difference 9.08e-13 s, and absolute energy
residual 5.01e-9 J. The large-overspeed cases correctly remain incomplete physical
trajectories because they reach the declared domain limit; the campaign passes
because that is its expected fault outcome.

An ideal-diode, exact-threshold equilibrium exposed a zero-time event. Diode
turn-on now uses a documented machine-roundoff voltage tie-break (32 machine
epsilons times voltage scale), not a physical hysteresis band. The corresponding
blocked equilibrium and adjacent states remain passive. Invalid initial OCV is
also rejected. Numerical report serialization now explicitly normalizes NumPy
scalars/arrays and rejects nonfinite or unsupported data; this is not a migration
or relaxation of source-bound checkpoint contracts.

The source-frozen regression now passes 372 experimental tests with no
failures/errors/skips in 177.900 s. Report:
`work/r08-unpowered-bridge-regression-v2/summary.json`. The earlier 368-test
snapshot is retained separately; it did not verify the repaired report writer
or the new exact-threshold edge case.
