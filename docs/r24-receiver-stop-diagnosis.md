# R24: compliant-receiver stopping diagnosis

The earlier ideal-anchor stop cannot be inherited by the finite receiver.
All three cases in `work/r24-person-receiver-stop-v1` reach approximately
29.899 mm rise at 0.7 s but fail the unchanged 1 mm/s endpoint speed
requirement. All other fifteen gates pass, including numerical refinement,
energy, current, clutch capacity, closure and ten unit tests. The independent
physical-state audit also correctly fails stopping in all three cases.
Reaching the position target is not a substitute for stopping.

The 0.7 s horizon and 1 mm/s quietness limit are development checks, not
user-specified product requirements or a physiological safety threshold.
Failure does not by itself make the architecture unbuildable. A separate
finite-brake application while residual motion exists is a legitimate future
simulation branch, but must be named and assessed as dynamic transfer, not
passed off as transfer from an already stopped system.

## What is being checked

1. Finish the original three-case, same-geometry 0.7 s campaign. Preserve any
   failure; do not begin brake transfer from an unqualified moving endpoint.
2. Independently audit the physical saved states rather than trusting the
   plotted person-height signal or controller reference.
3. Examine local dynamics without replacing the plant by the controller's
   four-state cable/strap/receiver approximation.
4. Explore longer settling with unchanged hardware, damping, controller,
   physical state, global clock, heat and original energy reference.
5. If longer settling is useful, verify it across meshes/tolerances and a
   sustained quiet interval before joining the brake-transfer branch.
   If it is inadequate, investigate control design and current headroom.

## Local dynamics, not a stability certificate

`receiver_local_dynamics.py` retains the exact clutch coordinate map, free
terminal, distributed cable, rotating equipment, articulated person and
electrical/control states. It removes only passive heat coordinates. Central
differences are taken in physical increments at three step sizes. Three unit
tests cover a known linear oracle, invalid settings, and untouched ledgers.

`work/r24-receiver-local-modes-v2` records both 8 and 16 cells and the full
complex eigenvalue spectrum. The first version is retained as an exploratory
artifact; V2 expands provenance and saves the full spectrum, not just the
first twelve displayed modes. Sources were unchanged during V2.

At 16 cells, example oscillatory modes are approximately 2.934 Hz with real
part -2.220 /s and 9.656 Hz with real part -4.036 /s. Several slower and more
weakly damped modes also exist. Finite-difference step changes leave these
frequencies essentially unchanged. This is consistent with residual motion
being a physical-model/control effect rather than a coarse solver setting.
It does not establish which mode dominates the observed trajectory.

Important limits: the initial supported state has electrical drift, so this
is a frozen-time sensitivity, not an exact equilibrium linearization.
Closure invariants and neutral coordinates remain. A small positive real
eigenvalue near 0.000149 /s is retained in the full spectrum, not silently
discarded or interpreted as global mechanical instability. Mixed-unit RHS
norms are diagnostic only, not engineering error metrics. Capacity changes,
saturation excursions, delayed sensors and nonlinear basin stability are
not established by these eigenvalues.

## Unchanged-controller settling probe

`run_receiver_settling_probe.py` starts from an actual completed 0.7 s case,
requires exact model/controller/original-reference equality, and continues
to 1.5 s. The predeclared exploratory criterion requires all four speed
signals below 1 mm/s at each 20 ms sample in the final 100 ms, together with
energy, geometry, current, clutch-load and taut-strap checks. This is sampled
quietness, not proof of continuous dwell. `qualified` is always false for
this one-case probe. The original 0.7 s failure remains a failure.

No physical measurements or human action are needed to do these next checks.
R24 and R40 remain open.

## Results and next physical-design question

The 8-cell unchanged-controller probe to 1.5 s **fails** sampled settling;
all seven other probe checks pass. Its independent audit passes five unit
tests and reproduces the failure. Final maximum speed is 1.874 mm/s.
At that time the equipment velocity in world XYZ is approximately
(-1.728, -0.0735, -0.720) mm/s: mainly sideways. The person velocity is
(-0.886, +0.479, -0.369) mm/s. It is therefore not justified to keep extending
the same vertical-control run and assume vertical settling solves everything.

The original two strap points lie on one diagonal. A fresh four-corner
candidate halves each connector's stiffness/damping, preserving the same
total vertical stiffness/damping and initial support force/energy/derivative.
It preserves the controller coefficients too. Three unit tests pass, including
the vertical-extension contribution to roll/pitch stiffness changing from
rank one to rank two. This is a limited geometric observation, not a claim
that the original full preloaded stiffness was singular.

`work/r20-four-point-support-probe-v1` tests that candidate from the original
stationary supported state, not by teleporting attachment points mid-motion.
It also fails at 1.5 s (maximum speed 2.113 mm/s), so it is not promoted as a
settling fix. Its independent audit passes eleven tests and confirms failure.
Four connectors remain massless idealized straps;
real routing, pressure distribution, structural mounts and fit are not solved.

The 0.7 s stopping plot is in
`work/r24-receiver-stop-visual-v2/receiver-stop.png`; V2 fixes the first draft's
title spacing and sets the zoomed speed panel's scale from the visible data.

An explicitly still-moving brake-application probe starts from the
baseline's actual 1.5 s state. It retains the powered controller and applies
the existing assumed 50 ms capacity ramp. Both integration tolerances pass
the probe checks. The subsequent powered unloading transfers load to the
brake; neither result erases the failed quietness gate or qualifies hardware.

## Settling refinement confirms the motion

`work/r24-receiver-settling-refinement-v1` compares the entire saved extension
at 8 cells/1e-7, 16 cells/1e-7 and 16 cells/1e-8. All numerical gates and nine
tests pass: maximum position difference 3.35e-7 m, speed difference 8.57e-7 m/s,
rotation difference 1.08e-7 rad and rotation-rate difference 8.97e-7 rad/s.
The fine-mesh temporal full-state difference is 3.60e-7.

The overall result remains **FAIL**, because the sampled quietness criterion
fails in every case. The fine endpoint maximum speed is 1.874725 mm/s. Mesh
and timestep error do not explain away the residual motion. This criterion
remains a development check, not a human safety threshold or a user-imposed
product stopping deadline.
