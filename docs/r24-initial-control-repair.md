# R24 initial supported-controller repair

Status: initial repair verified and checkpointed. This is not final R24 acceptance
for the future full launch/harness model.

## What changed

The old controller assigned one equal tension request to both lines. The new
opt-in `r24_control.ControlWorld` allocates total vertical force and one
left/right roll moment using actual line directions and moment arms. Tensions
remain nonnegative and bounded. Two lines cannot command an arbitrary 6D
wrench; other moments/contact remain the supported model's responsibility.

Within ascent/target settling, the velocity reference approaches the target
smoothly: clip(1.5 * position_error, +/-cruise_speed), followed by a bounded
4/s velocity feedback acceleration. Selected roll-rate damping is 30 Nm s/rad.
These are provisional controller gains, not hardware properties. The control
does not prescribe body position/velocity or alter the force integrator.

The generated owned kernel now has one explicit per-line allocation port.
Its default returns the original scalar unchanged, preserving the old
controller and legacy equivalence. The generator was regenerated and checked.
The candidate has a distinct source-bound restart envelope, rather than
allowing a new-controller snapshot to be mistaken for the old controller.

## Coarse-step results (0.5 ms)

All five cases pass the unchanged independent operation and numerical gates:

| Case | Final rise error mm | Maximum overshoot mm |
|---|---:|---:|
| Nominal 120 kg person + 40 kg equipment | 1.125 | 14.679 |
| Right eye raised 20 mm | 1.123 | 14.674 |
| 90 kg person + 40 kg equipment | 1.445 | 21.079 |
| 120 kg person + 20 kg equipment | 0.794 | 18.502 |
| Half axial rigidity | 0.840 | 15.712 |

Limits remain 4 mm final rise error and 61 mm overshoot. These are inherited
simulation performance gates, not validated human-use criteria.

![Recorded control results](../simulation/results/r24-control-v1/controller-results.png)

The figure was generated from actual recorded states and visually inspected.
It shows the short 0.5 m body-rise task, not the full 16 m line-duty requirement.

## Verification and known limits

- Focused 22 tests passed, including 2,000 seeded known-solution allocations,
  impossible-force/degenerate-moment cases, original controller equivalence,
  split-drive tests and before/on/after moving-controller-tick restarts.
- Initial full regression used system Python without SciPy: 1,139 discovered
  tests, 4 failures and 57 errors, retained as `r24-full-v1`. The replacement
  `.venv-reports` run `r24-full-v2` passes **1,296 tests**, no failures/errors/
  skips, exact test-ID coverage and unchanged source, in 661.72 seconds.
- Fine nominal (0.1 ms) also passes. Coarse/fine final-position difference is
  0.0284 mm and peak-tension difference 0.0861 N, below unchanged 2 mm / 2 N
  budgets, with the same terminal outcome. Asymmetric-eye and soft-line fine
  cases also pass: position differences 0.0311 / 0.0262 mm and peak-tension
  differences 0.0823 / 0.0847 N. Sources were unchanged during all campaigns.
- Five fault cases pass: hold power loss, moving power loss, remote loss,
  left clutch open and slow local brake. Low friction still exits at the
  unsupported-slip boundary. Weak brake descends about 212 mm at coarse step,
  also failing the interface-energy limit. Its fine-step run passes numerical
  gates but still fails descent; coarse/fine differences are 0.702 mm and
  0.903 N, with the same terminal outcome. It remains an inadequate-brake case.
- The allocation solver reports an unattainable moment, but integrated output
  still needs that diagnostic surfaced explicitly. Broad geometry acceptance
  is not established by the single changed-eye case.
- Gains are currently code constants; editable controller settings and broader
  integrated mass/geometry/sensor sweeps remain final R24/R30 work.

## Reproduction

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_r24_campaign.py --output simulation/results/my-r24 --only nominal asymmetric-eye 90kg-person 20kg-equipment soft-line
.venv-reports/Scripts/python.exe simulation/scripts/run_r24_campaign.py --output simulation/results/my-r24-fine --dt 0.0001 --only nominal asymmetric-eye soft-line
.venv-reports/Scripts/python.exe -m unittest simulation.tests.test_r24_control simulation.tests.test_e04_split_drive -v
```

The runner refuses to overwrite saved output. Read acceptance and numerical
gates separately from execution completion. The existing 3D viewer can load
the campaign by its folder name; it still depicts only the reduced mechanisms.
