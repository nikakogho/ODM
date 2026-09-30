# N10D.2f.3 dump thermal protection contract

This checkpoint asks whether overheating the braking-resistor assembly removes
the actual electrical energy sink, and whether regeneration then raises the bus.
It is an opt-in, provisional one-temperature controller model, not the measured
switch/resistor temperature distribution of a selected product.

Use the existing dump thermal store (node 3) and shutdown temperature. Add an
explicit positive recovery hysteresis in kelvin. Trip on upward temperature
crossing; recover on cooling below shutdown minus hysteresis. No current,
voltage, cumulative heat or temperature reset is permitted. Preserve the trip
memory in exact restarts. A disabled chopper still cools physically.

Fault precedence matters: an open switch never conducts; a shorted switch
continues conducting through the resistor even when the controller trips.
Thermal control cannot magically break a welded/shorted switch. The model does
not include a separate thermal fuse or independent series disconnect. Default
legacy dump inputs retain their previous behavior unless this protection is
explicitly configured, and protection requires its owned thermal model.

Before accepting the join, test analytical capacitor-to-resistor heating and
cooldown, both event directions and restart, normal/open/short fault precedence,
initial hot states, invalid inputs, and continuing regeneration through thermal
trip to the existing terminal bus-voltage boundary. Compare two time tolerances,
require energy and thermal partition errors below 1e-6 J in these reduced
witnesses, and reject explicit steps that skip a thermal transition. Synthetic
small heat capacities/threshold offsets accelerate tests and are not candidate
hardware values or a physical duty qualification.

Scope: this closes a missing fault path. Full service stopping/descent, repeated
mission duty and part selection remain separate N10/N15 deliverables.

## Checkpoint result

`work/n10-dump-thermal-tests-v1`: 46 selected checks pass, no failures/errors/
skips, sources unchanged, 103.440 s. The five new thermal tests include both
Radau and BDF heating-root checks, analytic cooldown/recovery/retrip, exact
restart, fault precedence and actual rotor regeneration through thermal trip
to the terminal bus limit at two tolerances. Legacy dump, inverter, battery,
thermal, restart and electrical checks are included, not a full suite.

Development checks exposed strict native-boolean conversion and optional-field
restart issues; both were repaired. The solver's default absolute event-time
tolerance also left a temperature residual in the synthetic tiny-capacity test.
The accepted implementation refines the same dense polynomial inside the
integrator step using a tighter root time, keeping the original temperature
and energy gates. Any final floating-point thermal-store canonicalization is
reported separately as `thermal_boundary_correction_J`; it is not dissipation.

The observed overvoltage is a correctly simulated failure, not a protection
success: opening the dump removes its heat generation while rotor energy
continues charging the bus. A shorted switch remains conducting even with
thermal-trip memory set. Neither path establishes a safe hardware response.
