# Exact pickup-front check and the nonlinear convergence boundary

The retained periodic slack screen passes its finest absolute spatial limits,
half-step agreement and independent Radau/DOP853 agreement, but **fails** its
strict pointwise-gradient monotonicity condition. The post-failure diagnostic
places the maximum gradient difference in slack material. Mean gradient,
reconstructed position, mean tension and peak tension differences decrease.
This observation does not retroactively pass the original campaign.

An independent exact 1D shock supplies a better diagnostic of front physics.
For S=EA max(g-1,0), taut material on the left and slack material on the right,
the right-moving pickup front has

    c = sqrt(S_left / (rho * (g_left - g_right)))
    v_left = -c * (g_left - g_right), v_right = 0.

These states satisfy both Rankine–Hugoniot jump conditions. Their entropy loss
rate is 0.5 S_left c (1-g_right), which is positive. Two tests verify the jump
conditions and an independent expression for that loss, plus invalid inputs.

The 64/128/256/512-cell screen has independently declared mean-error, front
location and entropy-loss limits. At 512 cells it passes all of them: mean
gradient error 7.56e-5, mean speed error 1.15 mm/s, front-position error 1.40 mm,
and energy-loss discrepancy 2.72e-4 J. Mean errors decrease at every refinement.
The exact front moves 0.158114 m in 10 ms. Evidence:
`work/r09-pickup-oracle-v1/summary.json`.

Even against this known discontinuous solution, maximum gradient error rises
from 64 to 128 cells before decreasing. Thus strict pointwise monotonicity at
every finite resolution is not a general consequence of correct shock
propagation. It must not replace front location, integrated/mean error, peak
force and impulse checks. Smooth-wave convergence still needs its own tests.

## Physical interpretation and limits

This is an entropy-admissible weak solution of the idealized tension-only
continuum, not a measured rope response. Its limiting mechanical energy loss
is nonzero. Numerical diffusion captures that admissibility loss plus excess
mesh diffusion; it cannot all be called vanishing truncation error, nor can it
be assigned to measured rope heat without a physical dissipative model.
Dispersion, actual material hysteresis, bending and unresolved slack geometry
can change real pickup behavior. Those remain explicit modelling/validation
questions. The periodic nonlinear failure stays in the ledger; this separate
oracle does not close R09 or qualify arbitrary 3D pickup.
