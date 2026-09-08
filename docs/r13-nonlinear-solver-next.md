# R13 nonlinear runtime work still needed

The compiled span kernel reduced cost, but the common material solver still
recomputes configuration-dependent inertia and elastic forces at every stage.
A current one-cell profile assigns most evaluation cost to the 19 integral
calls used for exact contracted derivatives; circular-arc polynomial setup and
repeated geometric basis evaluation are significant remaining Python work.

Two different jobs must not be conflated:

1. Cache only pure geometry/basis functions or compile equivalent expressions.
   Verify numerical equivalence and source-bound restart. Such caching cannot
   hide evolving material state or retain a solver history across restarts.
2. Establish a nonlinear stiff integrator with independently checked accuracy.
   The exact fixed-linear R12 block is not valid for changing inventory/geometry.
   An implicit method cannot simply suppress contact guards at Newton trials
   and then claim its converged interval had no events. It needs explicit
   admissible-state, event, constraint and energy checks, including refinement
   of the peaks relevant to this project.

Large timesteps that damp away real tension waves are not an accepted speedup.
Before a reduced/quasi-static model is used, its intended bandwidth and error
against a resolved dynamic reference need to be established. Smooth single-mode
implicit comparisons may be useful substeps, but do not seal the switched
electrical/material/contact runtime by themselves.
