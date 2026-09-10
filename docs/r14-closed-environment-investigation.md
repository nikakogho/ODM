# R14 continuous closed-material fixture: failed acceptance retained

The launcher, compliant receiver and carrier restraint now act on the same
distributed-material/current/gear/clutch/brake state. Environment forces are
evaluated at each RK stage, and their heat is integrated on the same clock.
Capture is bracketed to a plane crossing without velocity, current, inventory
or cable-node resets. Short potential-gradient, reaction, energy, capture and
restart tests pass. This does **not** make the continuous scenario acceptable.

## Continuous result and unchanged numerical gate

`work/r14-closed-environment-initial-v2/summary.json` records eight seconds,
16 cells, EA 6000 N, 639,484 steps, 222 s wall runtime, unchanged sources.
Capture occurs at 0.239903623 s. The reel overspools, retrieves, but fails the
quiet 100 N hold condition. Maximum energy discrepancy is 2.30293 J, failing
the predeclared 0.05 J gate. Its saved plot displays this failure.

At 0.5 s, genuinely halving timestep/CFL gives 1.85396 J error versus about
1.8536 J in the initial run. Doubling the mesh to 32 cells gives 1.75009 J.
These are not an energy-converged pass. The initial cap-only refinement was
aborted because the material CFL still controlled its actual timestep.

The directional energy-derivative probe at the saved 0.5 s states finds a
nonzero semidiscrete residual independent of its finite-difference increment:
about -0.05467 W (16 cells) and -0.10452 W (32 cells). This confirms an error
already present in the spatial equations at those states; it is not cured by
a smaller time integrator step alone. It does not isolate every accumulated
error source or imply monotone mesh convergence.

An additional geometry diagnostic finds reversed axial elements (-0.206 m
and -0.084 m minimum edge respectively): the collinear cable is folding back
over itself after capture. No self-contact or physical bending model resolves
that overlapping configuration. Treating this fixture as a physically complete
slack storage/capture result would therefore be wrong even if its energy plot
were repaired. No artificial heat term has been added to cancel the residual.

## Next dependency, not an external blocker

The required next work is a spatial capture/slack/contact model and a verified
transport treatment for the represented regime. A tighter timestep alone, a
longer settling window, or arbitrarily tuned damping is not an adequate fix.
The current collinear result remains a useful adversarial test. Its ideal
receiver does not qualify real keeper retention. Body rotation/harness and
high-stiffness cable verification remain open, all computer-completable.

For formulation research, relevant primary publications include
[variational ALE cable integration](https://www.sciencedirect.com/science/article/pii/S0307904X24005730)
and [ALE cable/pulley finite elements](https://www.amm.shu.edu.cn/fileup/0253-4827/HTML/2017-12-1785.htm).
They motivate investigating discretizations; they are not evidence that this
repository implements or has validated those methods.

Focused evidence: `work/r14-environment-tests-v1`, separate from the historical
production regression. No parent R checkpoint is closed by this investigation.
