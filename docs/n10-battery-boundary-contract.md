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
