# N09 return: modal participation diagnostic

The five prior 20 ms loaded-yaw integration attempts remain failed on runtime.
No new tolerance sweep is authorized by this diagnostic. Question: in the
conservative linearization of the saved supported equilibrium, how much of a
1 rad/s yaw impulse enters short-cell high-frequency modes, and what conservative
modal-sum bounds do they give for carrier/person/receiver displacement and rate?

Rebuild the current model from the saved parameter input, retain exactly its
mechanical/electrical parameter values, reconstruct the explicitly supported
environment and use the saved positions as a candidate equilibrium. Require a
fresh force residual <=0.001 N and acceleration <=1e-4. This is a new static
check, not acceptance of an obsolete source-bound dynamic restart. New optional
N10 plant features must remain disabled, not silently added to the N09 fixture.

Use the existing mass and conservative force, two centered derivative steps
(1e-7 and 5e-8 metre-equivalent), mass-normalized generalized eigenvectors,
independent modal-energy reconstruction and modal participation at fixed
100/1000/10000 Hz cutoffs. Preserve all eigenvalues; no modes are dropped from
the physical runtime. A 300 s review budget includes compilation. Check
symmetry, positive mass/stiffness and eigen/energy reconstruction. Report
derivative sensitivity rather than mistaking eigenvector sign changes for
physical disagreement.

This is a conservative local linear diagnostic, not a finite-yaw, damped,
contact-switching, slack, moving-material, keeper or free-body qualification.
Small high-frequency endpoint contributions, if found, would justify testing
a representation designed for the required outputs; they do not waive the
historical node-velocity gate or themselves authorize a reduced final cable.

## Result and next method question

`work/n09-swivel-mode-participation-v1` passes its diagnostic gates in 138.556 s,
sources unchanged. The saved pose remains a current equilibrium: force residual
2.145e-9 N and maximum acceleration 6.201e-5. The 87 conservative modes span
up to **440,159 Hz**, whereas the 1 rad/s yaw impulse has only 0.000407351 J.
Modes above 1 kHz contain 0.00772% of that energy; modes above 10 kHz contain
0.00000548%. Above 100 Hz, the modal-sum receiver transverse displacement bound
is 4.412e-8 m, giving 0.004412 N in the 100 kN/m linear receiver spring.
These are bounds within the *local conservative linear model*, not a bound on
finite-motion contact changes. Three analytical oscillator/coordinate-change/
rejection checks pass (`work/n09-mode-participation-tests-v1`).

This supports a different bounded method test: retain every coordinate but
propagate the stiff linearized part with a matrix exponential, correcting the
nonlinear remainder. Do not remove modes or lower material/contact stiffness.
Use the existing full physical RHS and retained 20 ms, 1 rad/s impulse, with
1/0.5/0.25 ms steps, no added damping, 300 s total review budget including
compilation. Check endpoint/history refinement, actual nonlinear energy and
sampled brake reaction. A successful diagnostic would still require independent
heat quadrature and full event handling before adoption in the main runtime.

The first exponential diagnostic fails its 1 mJ investigation guard after
149.240 s including compilation; it is not adopted. Its three analytical
operator/refinement tool checks pass, which does not repair the actual loaded
failure. The runner failed to retain the intermediate trajectory at that guard,
so the next action is to preserve failure-state diagnostics and all three
already-declared step sizes, not claim a speedup from an incomplete result.

The retained V2 run fails on the first step at all three declared sizes
(`work/n09-swivel-exponential-v2`, 146.506 s). Accounted-energy errors are
5.457, 2.716 and 1.355 mJ at 1/0.5/0.25 ms. The dominant term is an explicit
heat increment during unresolved initial sliding; mechanical energy also
increases, so overwriting the heat ledger would not repair the method.
The initial yaw energy is only 0.407 mJ. The rest-state linearization has a
decay rate as large as 1.349e9 /s, and the imposed impulse is outside its
small-slip regime. This frozen-linear/explicit-remainder method is parked.

One bounded alternative will test fully implicit two-stage Radau IIA
collocation, retaining the full nonlinear RHS and all heat states. This is
a restricted held-state diagnostic, not a second general-purpose simulator.
Use 1/0.5/0.25 ms steps over the same 20 ms and the same energy/output gates;
require nonlinear-stage convergence, analytical stiff-limit tests, and retain
every incomplete case. Budget: 300 s including preparation. The question is
whether implicit nonlinear stage treatment resolves the initial sliding layer
without accepting an explicit heat overshoot. No event or spatial qualification
is granted by this test, and no default runtime is changed.

The first implicit diagnostic fails Newton's line search on the initial step
at all sizes (`work/n09-swivel-implicit-v1`, 164.191 s). No physical interval
is accepted. Four analytical stiff/nonlinear/heat checks pass, which does not
resolve that loaded failure. One specific correction follows: initialize the
implicit stage solve with the rest-linear implicit solution rather than the
unrelaxed impulse at both stages. This is a Newton predictor only; the exact
nonlinear residual, heat equation and acceptance gates remain unchanged.

With that predictor, both 1 and 0.5 ms cases complete 20 ms, but fail the
1 microjoule diagnostic energy gate (3.369/2.337 microjoules). Their maximum
rate discrepancy is 0.01362, above 0.001; coordinate discrepancy is 5.266e-6.
The 0.25 ms case reaches 11.75 ms before the overall 300 s budget. V2 is
therefore **failed**, not adopted. It does demonstrate a completed nonlinear
trace with much smaller energy error than the explicit-remainder candidate.
The next decision needs error localization and runtime accounting before
another method/step change; no blind extension or tolerance sweep is justified.
