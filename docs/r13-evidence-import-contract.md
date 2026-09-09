# Early measurement contract work supporting R13 and later R33

Status: computer-side import scaffolding only. R13 remains open; this is not
completion of R30, R33 or any physical-data gate. No physical test is requested
or authorized by this document.

The current friction/elasticity investigation exposes why actual evidence must
be tied to the configuration and loading history rather than a generic rope
diameter. The new `measurement_record.py` accepts exact JSON bytes and retains
their SHA256. File import also checks the SHA256 of the separately supplied
tested configuration. Parsed documents returned to callers are independent
copies. No parameter fitting, inferred damping or automatic unit conversion
occurs during import.

Local inspection command (substitute actual input paths):

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/inspect_measurement_records.py --configuration tested-configuration.json --output inspection record-one.json record-two.json
```

The output directory must not exist. The command retains exact input snapshots,
configuration bytes, source hashes and a format/partition summary. Each call
groups records from one tested configuration; a cross-configuration campaign
still needs its consolidated partition audit. Missing or mismatched evidence
is rejected before creating the output directory.

## Required record contents

Each record identifies the experiment group, specimen, procedure, acquisition
timestamp with timezone, source/operator, tested-configuration hash, evidence
origin and declared partition. All synchronized channels share a strictly
increasing seconds array. A channel declares its physical quantity, exact SI
unit, values, standard uncertainty, sensor and calibration IDs, coordinate
frame and positive direction. Different sensor clocks must be synchronized
explicitly before this format is produced; absent samples cannot be filled by
the importer. Raw unsynchronized files must also be retained by the acquisition
process for a later clock-alignment audit.

Unknown fields, duplicate JSON keys, unsupported units, nonfinite/boolean
samples, missing metadata, channel-length mismatch and non-increasing times
are rejected. Uncertainty is a declared standard uncertainty in the channel's
unit, not a claimed confidence interval. Physical records cannot assert zero
uncertainty. Synthetic records are restricted to the diagnostic partition.

The partition audit rejects repeated IDs/identical byte streams and prevents
one experiment group from appearing both held-out and elsewhere. This depends
on honest group assignment: renaming or falsifying metadata can evade a format
audit. It cannot establish authenticity, sensor calibration, independence,
absence of cherry-picking, or physical validity. The returned count is explicitly
the number of *declared* physical held-out records.

## Evidence needed before physical constitutive fitting

| Mechanism | Required evidence contents | Important separation |
|---|---|---|
| Cable axial response | Actual specimen dimensions/construction, gauge length, force and extension histories, conditioning/preload, temperature, rate and recovery history | Elastic tangent, constructional extension, hysteresis and creep must not be collapsed into an arbitrary numerical damper. |
| Cable/guide traction | Actual surfaces and rope state, wrap/radius/pitch, both endpoint forces, surface and material speeds, temperature and direction | Near-stick resolution, sliding response and uncertainty in normal/contact geometry are distinct. |
| Termination and connector | Geometry, assembly condition, displacement/load history and retained/failure outcome | Elastic compliance, irreversible slip and loss of retention are distinct states. |
| Drivetrain | Exact motor/gear/ESC variants, rotor inertias, current/voltage/speed/torque and temperature histories | Electrical input, mechanical output, stored energy and heat require independent accounting. |
| Brake/clutch/limiter | Actual topology, timing, relative speed, load, travel/state and temperature | Command transitions are not proof of mechanical engagement, release or holding. |

Before collection/fitting, freeze the applicable procedure, operating envelope,
instrument uncertainty budget, sampling/clock requirements and acceptance
metrics based on the converged simulation's intended outputs. Do not derive
acceptance thresholds from already viewed held-out outcomes. Split entire
experiment groups before fitting; retain failed and interrupted runs with
their reasons. Reserve genuinely independent conditions for held-out checks.

Numerical qualification comes first: finite mesh/time/regularization errors
must be reported separately from measurement uncertainty and model discrepancy.
No physical validation claim can be made by comparing two synthetic runs.
The full R33 protocol still needs per-component executable analyses, all other
system mechanisms, procedure-specific sampling/acceptance requirements and a
consolidated provenance/partition audit.
