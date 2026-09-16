# R12 — directional cable-flux screen

This is a numerical-discretization candidate, not a new material law or a
replacement of the running lifecycle. The retained Rusanov model damps all
directions at the axial wave speed. For a lightly stretched cable, transverse
waves travel far more slowly; this explains excessive transverse attenuation.

## Passive face construction

For fixed material cells, the physical fluxes are minus velocity and minus
tension. Let S denote material tension, v material velocity and Z a symmetric
positive-definite impedance. The new face flux is

    F_gradient = -average(v) - 0.5 inverse(Z) jump(S)
    F_momentum = -average(S) - 0.5 Z jump(v)

In a periodic domain the central terms telescope in the semidiscrete energy
equation. Each face removes energy at the rate

    0.5 jump(S)^T inverse(Z) jump(S) + 0.5 jump(v)^T Z jump(v).

This is nonnegative for positive-definite Z. It is **numerical dissipation**,
not rope friction, heat or an adjustment of the physical energy. Conservation
of material gradient and linear momentum follows from shared face fluxes.
Time integration still needs independent checks; this identity alone does
not establish positivity, fully discrete stability or angular momentum.

Z uses longitudinal and transverse eigenvalues of the radial-elastic tangent,
with a declared 1e-6 axial-speed floor for invertibility in slack material.
The floor is numerical, not physical rope stiffness. Antiparallel face geometry
has an explicit direction fallback. Neither rule establishes accurate slack
pickup, curved-boundary contact or moving-material transport.

## Evidence

`work/r12-impedance-wave-v1/summary.json` passes all prospective gates:
eight tests, two tension levels, 32/64/128 cells and tighter-solver repeats.
The material remains EA 2.5 MN and density 0.015 kg/m. Quarter-period transverse
wave errors decrease from 14.25% to 7.41% to **3.78%**. At 128 cells the
old scalar-flux linearized prediction is 32.10% error at stretch 1.01 and
78.50% at stretch 1.000628. Those comparison values are analytical predictions,
not new nonlinear runs of the old method.

An independent exact semidiscrete Fourier mode agrees within 3.9e-10 of the
wave amplitude; tighter-solver complete-state differences normalized by wave
scales are below 1.2e-8. This separates ODE error from the remaining first-order
spatial error. Saved energy increases remain below the unchanged 1e-9 J bound.
The 128-cell cases take roughly 0.2–0.9 seconds on this host; this is not a
full-system runtime claim.

The eight focused tests include 100 seeded mixed slack/taut instantaneous
passivity/momentum cases, covariance under rotation, uniform-state recovery,
axial Rusanov recovery, a transverse-mode derivative oracle, increment parity,
antiparallel slack states and invalid inputs. These do not replace evolving
finite-amplitude slack/reversal tests.

Next: qualify finite-amplitude periodic slack transitions and moving-material
ports before any adoption into the supported drive. R09–R13 remain open;
the old rotating-model mesh failures remain retained and unresolved.

## Slack-interface revision and retained failures

The first nonlinear slack run exceeded its 30,000-RHS budget (retained in
`work/r12-impedance-slack-v1`). A face with one taut side could receive nearly
zero longitudinal impedance when its mean stretch was slack. The revised
flux keeps longitudinal impedance at the axial value and takes the larger
adjacent stretch for transverse impedance. This remains a passive numerical
flux, not an introduced physical slack stiffness. A direct mixed-face test
checks the bounded correction.

The wave rerun v2 still passes. Nonlinear slack runs now finish and pass
time-integration/energy checks, but spatial checks fail on both 32/64/128 and
64/128/256 cells. The latter finest velocity difference is 0.02226 m/s against
0.02 m/s. These failures are retained in v2/v3; a finer 128/256/512 screen
keeps the original criteria. See also the independent
[endpoint comparison](r13-directional-endpoint-screen.md).
