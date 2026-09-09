# R14/R15 enabling benchmark: continuous 1D transfer

Status: a fixed-fixture interface benchmark, not completion of R14 or R15 and
not the final 3D launcher/capstan model. It exists to test continuous state and
energy through a phase transition before joining the expensive 3D model.

## One state, no equilibrium reconstruction

The state owns projectile position/velocity, paid length, output and separate
drive rotor speeds, capture event tick, drive work and four heat ledgers.
The launch spring's initial stored energy is 78.75 J. It is not refilled at
capture. A unilateral elastic/damped line couples projectile and rotating
payout. The retained ideal receiver spring keeps the same potential at the
capture transition; projectile velocity is not zeroed. Engagement follows an
explicit delay and capacity ramp. Slip transfers momentum and dissipates heat
using the tested R03 friction element. Retrieval takes up actual spool overrun
before building 100 N of line tension. All phases share the same time/state.

The boundary is a stationary fixture, not a moving human. The launcher is the
existing toy force/travel law, not a manufactured mechanism. The ideal receiver
captures at a plane and has a bounded compliant travel; it does not replace A6
contact geometry or establish real retention. The line is massless with a fixed
axial stiffness, so flight-wave peaks are not qualified. The constant-radius
line/rotor kinematic constraint is an ideal positive-grip interface, **not proof
of traction-capstan grip**. The dissipative tail/guide force is not static tail
preload or powered storage takeup; a real capstan/storage join still needs both.
Motor torque is a prescribed bounded port; no electrical/thermal qualification
or moving-housing reaction claim is made.

## Failure retained and corrected

The first coarse run (`r14-transfer-coarse-v1`) failed: 0.688 J energy residual
against the preregistered 0.01 J bound, nonzero apparent steady retrieval speed
and excess artificial clutch heat. Fivefold refinement reduced the error but
did not justify accepting the coarse algorithm. This reproduced the known
failure of split-only friction at a common locked state.

The correction integrates a feasible common-speed constraint directly, after
checking required transmitted torque at RK stages. It produces no friction
heat while locked. Infeasible stages fall back to independent rotors with
resolved friction coupling. Nonsmooth switching still requires refinement;
conservation alone is not sufficient.

The corrected coarse run (`r14-transfer-coarse-v2`) reaches 100.016 N after
20 s, with 0.00000759 m/s line speed, maximum energy residual 0.000193 J and
171.972 N peak tension. Capture occurs at 0.2337 s. No state reset bridges the
approximately 3 m flight, overrun, engagement and retrieval phases.

Twenty-eight dependency-focused tests pass, exact coverage and unchanged source.
They include capture potential continuity, nonzero retained velocity, actual
engagement delay, moving friction-state JSON restart, impossible states,
insufficient-energy noncapture and a zero-slip-heat static holding benchmark.

## Gates before claiming this substep verified

- Fivefold timestep comparison: final paid-length and projectile-position
  differences <= 2 mm, peak tension difference <= 2 N, capture time difference
  <= 1 ms, same capture/transfer outcome.
- Each run: global energy residual <= 0.01 J; no negative dissipated heat;
  finite inventory, receiver travel, source hashes and restart contract valid.
- Transfer: final tension within 2 N of the commanded 100 N and line speed
  below 0.01 m/s. This is a benchmark criterion, not a lifting proof load.

The corrected fine run is recorded separately. The benchmark must not be used
to close the missing 3D attachment, distributed cable, real storage routing,
body/harness, housing reaction or electrical interface gates.

## Refinement and adverse cases

The corrected 20 us run passes. Against 100 us, projectile position differs
by 8.79e-9 m, paid length by 2.63e-8 m, peak tension by 0.000222 N and capture
time by 40 us. Both source manifests and all other parameters match. Drive
work and drag heat differ by approximately 0.060 J; this separate accumulated-
quantity discrepancy is reported, not confused with each run's conservation
residual. The fine maximum conservation residual is 1.19e-6 J.

![Actual continuous transfer states](../simulation/results/r14-transfer-refinement-v2/transfer.png)

The figure was visually inspected. Orange paid length exceeding projectile
position is actual overrun/slack in this reduction, not fabricated flight.

The adverse campaign preserves no launch, insufficient launch, clutch never
engaging and high payout drag as non-transfer outcomes with passing numerical
gates. A one-second engagement delay **fails the 20 s transfer expectation**:
about 17 m remains paid out. This expectation has not been rewritten to make
the report green. The separate 80 s observation checks whether it eventually
recovers; it cannot retroactively satisfy a 20 s requirement.

Fifty focused tests pass after adding seven independent refinement-audit tests
and the analysis helper tests. The audit rejects self-comparison, changed
parameters/source, shorter runs and failed individual numerical gates.

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_r14_transfer_1d.py --output simulation/results/my-transfer
.venv-reports/Scripts/python.exe simulation/scripts/run_r14_transfer_1d.py --output simulation/results/my-transfer-fine --dt 0.00002
```
