# R13 tiny battery updates: numerical correction, not an energy credit

The first passive-support campaign failed its 1e-8 J energy gate at the finest
step. Saved-state attribution found a -9.9476e-14 V OCV difference between the
1 and 0.5 microsecond runs. In the declared battery surrogate that accounts for
-9.5923e-9 J of the -9.6625e-9 J balance difference; the remainder is -7.01e-11 J.
Both pad contact directions show the same result. The diagnostic uses the
factorized difference of squared voltages, avoiding subtraction of large
nearly equal chemical-energy values.

`compensate_battery_updates=True` now enables Kahan accumulation of the small
RK voltage increments. The default remains false for exact historical replay.
Its `ocv_roundoff` is signed numerical state, bounded to a voltage ULP and
included in source/configuration-bound snapshots. It is not part of the ODE
vector, a physical charge source, heat, or an energy-balance adjustment.
Clearing it changes no reported instantaneous energy. Disabling the option
while retaining a nonzero accumulator is rejected rather than dropping history.

Tests compare 10,000 small positive, negative and randomized updates with
independent `math.fsum`, verify exact restarted continuation, invalid-state
rejection and unchanged pre-boundary/pre-thermal traces when disabled.
Nineteen focused tests passed. Separate BMS, dump-engagement and diode-extinction
comparisons passed five gates: the expected event sequences are unchanged,
physical states agree within 1e-10, and each numerical mode restarts exactly.

The original failed campaign remains committed. The rerun uses the same
physical inputs and unchanged energy gate; only this explicit numerical option
is enabled. This does not address model uncertainty, long-duration heating,
other accumulation errors or practical stiff-solver performance.

The corrected six-run support campaign passed all eight original gates.
Maximum energy error is 6.98e-10 J, with exact restarts through onset/release.
The three timesteps remain 2, 1 and 0.5 microseconds over 0.1 ms.
