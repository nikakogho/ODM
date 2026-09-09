# R13.03: resolution problem, not merely a root problem

## Confirmed results

The original 128-elements-per-turn endpoint campaign at 1.25 and 0.625 us
completed both full 10 ms pulses and exact saved-state replays. Source and
fixture guards pass. Nevertheless, its final velocity field differs by
**4.7814%** and displacement by **0.2169%**. The one-percent velocity gate fails.
The raw campaign is retained in `simulation/results/r1303-finer-time-128`.

The assembled acceleration candidate independently passed **1233 tests**, with
zero failures, errors or skips and no source changes during the run. It took
2854.959 seconds on the concurrently loaded host. This result belongs to the
source manifest in `r1304-candidate-full/regression.json`, not to arbitrary
later main-branch source. It does not override the failed convergence gate.

## Diagnostic scales, not proof of the cause

`simulation/scripts/r1303_resolution_scales.py` evaluates the unchanged
provisional benchmark. At 128 and 256 elements per turn:

| Quantity | 128 | 256 |
|---|---:|---:|
| Radial chord sagitta | 9.788 um | 2.447 um |
| 40 N continuum penalty indentation scale | 1.231 um | 1.231 um |
| Sagitta / indentation scale | 7.953 | 1.988 |
| Largest conservative linearized frequency | 16.26 million rad/s | 32.53 million rad/s |

The geometric estimates are `R*(1-cos(pi/N))` and `T/(R*k_line)`.
The frequency calculation uses the actual prepared-state conservative Hessian
and lumped masses, excluding the fixed node. Its eigenpair relative residuals
are below 1e-8. It excludes frictional constraint dynamics and does not establish
stability. The normal oscillator scale `sqrt(k_line/density)` is about
258,199 rad/s; the axial wave speed `sqrt(EA/density)` is about 12,910 m/s.

These values explain why "a very small timestep" is not an accuracy argument.
The model contains much faster scales than the rotor motion. They also make
spatial contact resolution worth investigating. They do **not** establish that
every high-frequency mode is appreciably excited, or that chord sagitta equals
dynamic error: static preparation already compensates part of that offset.

No stiffness, mass, damping, friction law or acceptance threshold has been
changed. The normal stiffness remains an unmeasured provisional input. An axial
rope modulus is not sufficient evidence to calibrate transverse contact stiffness.

## Decision

Continue the already-running finer endpoint cases and inspect their field
errors before choosing the next window. Preserve the failed windows. The
midpoint time-integrator exploration is stopped after retaining its completed
cases, because its coarse temporal velocity comparison failed by 86.55%.
Stopping that exploration is a resource decision, not proof it cannot converge.

R13.03 and R13.04 remain open; R13.05 has not been started.
