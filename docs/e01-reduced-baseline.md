# E01 — reduced supported-motion baseline recovered

Status: **complete within the E01 recovery scope**, 9 September 2026.
No new physics is enabled. This is not an R13 seal or hardware validation.

We reran the existing force-driven, articulated 3D supported ascent, including
its reduced elastic lines, motor/gear/brake and energy accounting. Both runs
use a 120 kg person plus a separate 40 kg equipment allocation. Receivers are
retained; the body interacts with the wall. Launch and capture are not part
of this trajectory, and its supported initial condition is reconstructed.

## Fresh numerical evidence

| Output | 0.5 ms step | 0.25 ms step |
|---|---:|---:|
| Simulated duration | 10.48 s | 10.48 s |
| Final rise, requested 0.5 m | 0.497000 m | 0.497005 m |
| Maximum overshoot | 60.561 mm | 60.532 mm |
| Peak line tension | 803.200 N | 803.162 N |
| Peak motor phase current | 24.231 A | 24.222 A |
| Maximum body speed | 0.15049 m/s | 0.15049 m/s |
| Maximum body energy residual | 9.24e-6 J | 3.83e-6 J |
| Maximum interface work mismatch | 0.003227 J | 0.001522 J |
| Measured run time | 68.24 s | 108.36 s |

Final position changes by 5.0096e-6 m, below the inherited 2 mm numerical
budget. Peak tension changes by 0.037552 N, below the inherited 2 N budget.
All 16 declared recovery checks pass with unchanged sources. The 24 focused
tests cover existing cable/rotor limits and the new comparison logic. This
does not claim a fresh full-repository regression, fault campaign or restart
campaign; those historical results retain their original source bindings.

Setup took 16.94 s; total measured driver work before plotting took 193.62 s.
These are shared-host measurements, exclude Python startup/imports and are not
interactive-performance claims. Both cases fit the new exploration budget.

![Supported ascent and sampled line load](../simulation/results/e01-reduced-baseline/baseline.png)

The plot was visually checked. Its lines show output samples; tabulated peak
loads are internal-step maxima. Almost coincident timestep curves demonstrate
this comparison, not physical accuracy. The roughly 61 mm overshoot and the
oscillation during final holding are retained issues, not fixed by the reset.
This slow half-metre ascent does not establish rapid ODM-like movement.

## What is still missing

- General editable dimensions/masses through a consistent initialization path.
- Comparison of drum versus capstan/storage architecture and actual duty targets.
- Fully coupled launch/capture, disconnected drivetrain, and electrical faults.
- Validated dynamic harness/contact loads and physical rotor housing reactions.
- Measured cable, friction, hardware and structure inputs; independent physical validation.
- A user-facing interactive 3D design interface.

The complete inherited omission list is retained in the run summary. Missing
details will be prioritized by their effects on engineering outputs, not by
whether they can be modeled at arbitrarily high resolution.

## Next: E02

Build an explicit input adapter around this model. Separate person/equipment
mass, routing and mount geometry, and candidate hardware parameters. A change
must propagate to derived properties and initial equilibrium; historical
sealed scenarios must stay unchanged. Establish a small reproducible scenario
interface before architecture sweeps or controller improvements.

Reproduce from the repository root:

```powershell
& ./.venv-reports/Scripts/python.exe simulation/scripts/run_e01_reduced_baseline.py --output simulation/results/e01-reduced-baseline-new
```

Evidence: `simulation/results/e01-reduced-baseline/summary.json`,
`simulation/results/e01-component-tests/tests.json`.
