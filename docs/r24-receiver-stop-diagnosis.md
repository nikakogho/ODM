# R24: compliant-receiver stopping diagnosis

The earlier ideal-anchor stop cannot be inherited by the finite receiver.
The first two completed cases in `work/r24-person-receiver-stop-v1` reach
approximately 29.899 mm rise at 0.7 s but fail the unchanged 1 mm/s endpoint
speed requirement. The tight-tolerance third case is still running at this
checkpoint. Reaching the position target is not a substitute for stopping.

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
