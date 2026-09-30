# N10D.2e battery energy boundaries — next electrical correction

The existing finite chemical-capacitance battery model limits actual charge/
discharge current. Its state validator also rejects OCV outside the empty/full
range. These are different mechanisms: a validator exception is not a physical
BMS response, and current below its trip threshold can still exhaust or fill
the modelled battery.

The next correction localizes full/depleted energy boundaries on the shared
clock and opens the modelled latched battery connection. Initial full charging
and empty discharging states must open immediately; initial full discharging
and empty charging states remain allowed. Exact zero current at a boundary
must not generate a false trip. An opened connection stays latched; no automatic
reclosure or actual bought-controller protection behavior is inferred.

The trip changes topology, not capacitor voltage, motor current, shaft velocity
or accumulated heat. Bus capacitance, regeneration, dump and snubber remain
physical energy paths. Opening a BMS does not by itself eliminate bus overvoltage
or remove motor kinetic energy. Dump open/short and inverter/control loss remain
subsequent separate tests, not covered by this battery-boundary correction.

Verification contract: use the analytical two-capacitor/resistor charge-exchange
limit in both directions, with event-time error <= 1e-7 s; source-bound restart
before/after protection; no instantaneous energy change at trip; frozen chemical
state after opening while other physical states continue; full/empty inward
directions and exact zero-current counterexamples; applicable existing current-
limit, mechanical and thermal regressions. No voltage clipping or inflated
battery capacity may substitute for the event. The chemical-capacitance model
and thresholds remain provisional, not a calibrated cell or BMS model.

The implementation canonicalizes a located full/empty root to its exact boundary
only within 64 machine epsilons of voltage scale. It rejects larger offsets and
reports the resulting chemical-energy roundoff correction separately. This is
not clipping an overcharged trajectory back into range. BMS current and energy
events latch the returned common state immediately, with all other stores and
mechanical velocities retained.

## Checkpoint result

`work/n10-battery-boundary-tests-v1` passes 51 explicitly selected tests, no
failures/errors/skips, unchanged sources, 208.432 s including compilation.
Five battery-boundary tests cover both analytical RC directions at two
tolerances, full/empty inward/outward/zero-current states, immediate actual
overcurrent trips, exact latched restart, and actual spinning-motor regeneration
through full-charge and charge-current trips. After either trip, regeneration
can continue raising bus voltage while chemical state stays fixed. Thus opening
the battery is not presented as adequate overvoltage protection.

The selected receipt also includes the legacy R14 electrical transfer and
variational electrical modules under their actual test IDs. The regression
runner now explicitly accepts those repository test namespaces and fingerprints
their test sources; no tests are hidden behind wrapper or duplicate IDs.
This checkpoint does not qualify complete descent/service duty or dump faults.
