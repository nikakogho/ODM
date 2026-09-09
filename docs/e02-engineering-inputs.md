# E02 — editable reduced-model inputs

Status: **E02 complete for the reduced supported input interface**.
Implementation checkpoint `d72a207`; original four-case campaign `ea21e3d`.
This is not full-system/hardware qualification or approval of every design.

Edit `simulation/scenarios/e02_supported_reference.json`, preferably a copy.
The schema rejects missing/unknown fields, Boolean numbers, nonfinite values,
inconsistent cell voltages, unavailable cable length and unsupported upward
line geometry. Historical scenario files and their validators are unchanged.

## What propagates

| Input | Updated model state or property |
|---|---|
| Person/equipment masses and lower-body allocation fractions | Separate mass ledger, lower/upper segment mass, gravity loads, inertia, drive moving mass and rebuilt pretension |
| Body radii of gyration and joint offsets | Diagonal inertias and common-joint pose at the requested world centre of mass |
| Left/right harness eyes in lower-body coordinates | Actual cable force application, moment arms and rebuilt free lengths |
| Receiver positions in world coordinates | Receiver geometry and retained projectile pose move together; no old absolute attachment position remains |
| Initial COM and wall plane/standoff | Reconstructed supported pose and wall interaction; not a translated prerecorded motion |
| Cable EA/damping, termination stiffness/damping, available length | Length-dependent series cable law, exact zero-speed pretension inversion and inventory screen |
| Capstan radius, ratio, efficiencies, output inertia, brake/limiter and traction inputs | Drive mechanics, angle/length conversion and derived output-side quantities |
| Battery cell counts, cell voltage/resistance/capacity, pack current limits, SOC | Pack voltage, resistance, capacity, regen thresholds, initial bus voltage and cell-count-scaled thermal capacitance |

The bought motor remains Flipsky 63100 140 KV. Its model coefficients are
editable provisional calibration inputs; changing coefficients is not claiming
that the motor itself changed. Battery cells, gearbox and capstan remain
unbought candidates, not recommendations to purchase.

## Coordinates and physical assumptions

Distances are metres. World +Y is up. Receiver positions are receiver origins,
not rope attachment points. The known seated projectile offset/orientation is
preserved relative to each moved receiver. Eyes and joint offsets use the
existing lower/upper body local frames, not world coordinates.

Inertia is `I_i = segment_mass * radius_of_gyration_i^2`. Holding these radii
fixed while changing mass assumes an unchanged normalized mass distribution.
They are not body exterior radii. Measured principal inertias can be converted
using `k_i = sqrt(I_i / mass)`. Off-diagonal inertia and arbitrary principal-axis
rotation are not supported by this reduced body kernel. Exact strap geometry,
pressures, chassis CAD and physical rotor housing reactions remain later work.

Equipment mass includes the yoke and all carried components, not an additional
mass added on top of it. This adapter does not independently estimate purchase
part mass. Detailed geometry that the model does not consume is not accepted
as a cosmetic field.

Battery thermal capacitance scales with cell count using the reference cell
assumption. Cooling resistance and other thermal coefficients still inherit
the reference. Cell-count adaptation is not a validated thermal pack design.

## Initialization and verification

Every run loads an unchanged reference seed, copies it, rebuilds the body pose
and line lengths for the new inputs, then performs supported settling. Paid
length is inverted from the actual cable-plus-termination series law, rather
than using a stale equivalent stiffness. State and configuration are bound
together; a restart from different inputs is rejected.

Before motion, require linear acceleration <= 0.05 m/s², angular acceleration
<= 0.05 rad/s², COM speed <= 0.005 m/s, segment angular speed <= 0.01 rad/s and
joint position gap <= 1e-7 m. These are development initialization gates, not
human-use limits. Failure does not automatically increase settling time or
weaken a gate. Asymmetric/large geometry changes may be valid inputs but fail
this supported configuration.

Run one configuration:

```powershell
& ./.venv-reports/Scripts/python.exe simulation/scripts/run_e02_engineering_inputs.py --config simulation/scenarios/e02_supported_reference.json --output simulation/results/my-e02-case
```

Append `--campaign` for the fixed four-case verification set: reference,
90 kg person + 20 kg equipment, both eyes 20 mm forward, and 12S3P/12:1 drive.
Outputs retain the complete input for every case. A changed case must be
recomputed; neither initial equilibrium nor old motion is reused as its result.

Sixteen final focused tests pass, covering propagation, strict validation,
no mutation of the seed, joint closure, actual pretension, geometry consistency,
and restart/configuration binding. This is not full fault or uncertainty
qualification; E03–E05 retain those broader responsibilities.

## Completed campaign and remaining issues

| Configuration | Final rise | Peak line load | Peak phase current | Overshoot |
|---|---:|---:|---:|---:|
| 120 kg person + 40 kg equipment reference | 0.49700 m | 803.20 N | 24.23 A | 60.56 mm |
| 90 kg person + 20 kg equipment | 0.49432 m | 550.46 N | 16.77 A | **75.48 mm** |
| Both harness eyes 20 mm forward | 0.49699 m | 802.55 N | 24.21 A | 60.62 mm |
| 12S3P battery and 12:1 gearing | 0.49700 m | 803.01 N | 31.73 A | 60.56 mm |

All four initializations pass the declared settling gates; all four motions
complete with retained receivers, wall support, terminal brakes and inherited
energy budgets. The input-interface audit passes. **The lighter case fails
the unchanged 4 mm final-rise-error and 61 mm overshoot targets.** It is not a
passing controller design. The audit explicitly reports
`all_motion_targets_passed=false`; no limits were relaxed or controller retuned.
The CLI now uses separate input-execution and motion-target flags rather than
the original smoke campaign's ambiguous `passed` completion flag.

The rebuilt nominal final position differs from E01 by 3.53e-6 m and its peak
line tension by 0.00408 N, below the existing 2 mm / 2 N numerical recovery
budgets. Changed-case timestep qualification is not claimed here; it remains
necessary for later engineering acceptance. The complete campaign took 207 s
including reference preparation, with each case under 50 s on this host.

![Recomputed body motion and line loads](../simulation/results/e02-input-audit/comparison.png)

The plot was visually inspected; curves show sampled traces, while the table
uses internal-step peaks. Increased phase current with lower gearing is visible
in the saved results even though its controlled body trajectory nearly overlaps
the reference. This is a useful tradeoff for E03, not a purchase recommendation.

Evidence: `simulation/results/e02-input-campaign/summary.json`,
`simulation/results/e02-input-audit/summary.json`, and
`simulation/results/e02-final-focused/tests.json`. Campaign sources were frozen.
The final principal-inertia validation and reporting separation were added
after the numerical campaign; they do not change its force/integration code.

E03 is next: compare winding drum versus capstan/storage under a common duty
and parameter envelope. Controller adaptation exposed by the lighter case
remains on the E04 work list.
