# Discrete-gradient tangent scale experiment

The finite-difference tangent originally used 10 nm coordinate perturbations.
Such a perturbation can cross a tension-only spring's activation boundary when
its extension is very small, producing an inaccurate Newton tangent even when
the nonlinear residual/energy checks are strict. This experiment reduces the
perturbation to 0.1 nm; it changes no constitutive parameter or residual gate.

Fourteen focused tests pass. Colored columns are independently matched at both
perturbation scales. All four 32/64-mesh, 31.25/15.625 us cases in
`r13-six-turn-tangent-scale` complete with exact restarts, physical energy closure
and unchanged sources. The original 10 nm study exceeded its 300-second budget
on both 64-mesh cases. Timings overlap other processes and are not a controlled
speedup benchmark.

The finer perturbation changes when the retry wrapper subdivides a step. Thus
trajectories are not bitwise identical, and the experiment does not qualify the
physical motion: the one-percent time/spatial audit still fails. The 32-mesh
final spin changes from 2.383 to 0.663 rad/s across its timesteps; the 64-mesh
values are 2.686 and 0.890 rad/s. A smaller finite-difference perturbation is not
a substitute for time, mesh, and solver-sensitivity qualification.
