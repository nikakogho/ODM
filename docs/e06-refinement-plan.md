# E06: decision-relevance checks, declared before running

Compare body rise, peak tension, stopping outcome and accumulated interface
error at a finer timestep. The initial half-step idea was replaced, before
inspecting the final refinement results, by 0.1 ms versus 0.5 ms for the
clutch-opening, asymmetric-eye and weak-brake cases: the observed coarse
asymmetric interface error was about four times its limit, so a twofold
refinement was unlikely to suffice. This is a bounded output-convergence check,
not a change to the force law. Retain the E01 comparison budgets: 2 mm final
position and 2 N peak tension. Keep the existing 0.001 J body, 1e-8 J rotor
and 0.02 J interface energy gates; do not relax them after a failed fault.

Separately compare the static axial cable/termination stiffness with the
existing distributed linear axial-wave reference. Screen 3.4, 16 and 25 m
lengths, 0.015 and 0.05 kg/m line densities, 1.25 and 2.5 MN axial rigidity,
and 0.1, 1, 10, 50 and 100 Hz. Density is provisional, not a measured input.
The output is impedance, not a prediction of launch or impact peak tension.
Use 1% impedance discrepancy as a screening trigger for additional dynamic
detail; it is not a safety margin. Also report the implied discrepancy for
an 800 N small-signal force scale so its size is interpretable.

The slow supported ascent and a rapid disconnect/impact are different regimes.
A small low-frequency discrepancy cannot justify omitting waves from impact,
slack pickup, or long-line rapid braking. Do not promote an uncoupled linear
benchmark to a verified nonlinear moving-body model.

Compare 16 and 64 segment solutions against the closed-form continuum result.
Reject an apparent agreement that is only agreement between coarse meshes.
Any retained omission must be scoped to the screened regime.
