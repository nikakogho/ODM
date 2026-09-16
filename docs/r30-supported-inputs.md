# Explicit supported-startup inputs

`supported_scenario_inputs.py` accepts strict, complete JSON describing person
and carried mass separately, cable geometry/material, storage geometry, gearbox,
circuit, receiver, gravity, initial voltage and provenance. See the executable
example in `work/r30-supported-inputs-v1/example-input.json`. Duplicate mass
aliases, missing fields, invalid values and unsupported measured-data claims are
rejected. A configuration creates a new physical initial state; it never resets
an ongoing run to equilibrium. The 140 KV motor torque constant remains explicit.

Five source-frozen startup runs pass: 120+40 kg at 25:1, its half-step check,
120+20 kg at 25:1, 120+40 kg at 30:1, and a deliberately insufficient 40 A
command limit. The first four release after actual preload; the last retains
the brake. Actual peak currents are approximately 64.2, 64.2, 56.2, 53.6 and
40.7 A respectively. A command limit is not a hard physical peak-current clamp.
Mechanical half-step difference is 1.63e-7 in the mixed-unit state vector;
maximum energy discrepancy stays below 1.10e-8 J. Four focused tests pass.

Scope is preattached, vertical startup with exact-state feedback and a fixed
150 Nm brake supervisor. Geometry inputs really change the new model, but this
does not qualify all parameter combinations, temperatures, loads, sensors,
launches or harness layouts. Output is explicitly a compiled-backend diagnostic,
not a legacy-policy supervisor checkpoint. Catalogue/assumed provenance is not
physical calibration. R30 as a whole remains open.
