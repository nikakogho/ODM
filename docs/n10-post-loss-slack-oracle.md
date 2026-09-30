# N10 combined-loss post-brake slack check

The fresh combined-loss pair completes its bounded 0.4-1.3 s diagnostic and
passes the predeclared temporal comparison. This is not a settled-stop pass.
The drum locks at 0.95987388 s, but the moving elastic payload then enters
slack twice. The older taut-only closed-form oracle rejects this trajectory;
that rejection is correct and its domain was not broadened silently.

`scripts/n10_unilateral_payload_oracle.py` independently solves the held-line
one-cell limit. Effective translational inertia is `m + rho*L/3`; gravity
acts through `m + rho*L/2`. Above the unstretched axial length, motion is
harmonic about the gravity-stretched equilibrium. Below it, tension is zero
and acceleration is constant. Analytical crossings join position and velocity
without impulses or deleting energy. This uses neither the runtime integrator
nor its force/event routines. It is not a spatial cable convergence proof.

The actual 71 frame/sample observations from drum lock to 1.3 s agree within
1.7695e-10 m and 8.125e-9 m/s. The oracle predicts slack/retension at offsets
0.065568/0.112890 s and 0.215218/0.262540 s from drum lock. Its energy residual
is 1.07e-14 J. This establishes that the short-tail oscillations/slack are
consistent with the declared **undamped one-cell model**, not measured rope
behavior or proof that a human would be safely stopped.

Receipt: `work/n10-combined-loss-unilateral-oracle-v1`. Eight focused old/new
oracle tests pass in `work/n10-unilateral-oracle-tests-v2`: taut limit,
ballistic limit, event time, repeated slack energy, semigroup consistency,
invalid/folded domains and saved-artifact scope. The first artifact attempt
incorrectly required absent optional-owner records, while restart represents
them as disabled records; the corrected guard checks zero bending rigidity
and disabled self-contact explicitly. No physics or accuracy gate changed.

The scalar oracle requires fixed origin/lateral coordinates, no damping,
springs, bending or contact, and uninterrupted held material length. It cannot
justify free-body, routed, finite-node or moving-housing claims. The separate
N09 and full fault-stop qualifications remain open.

Saved-state figure: `work/n10-post-loss-figure-v2/post-loss-slack.png`, rendered
and visually inspected. It plots actual 10 ms motion/tension observations;
shading uses independently calculated post-lock slack intervals. The earlier
v1 figure is retained but v2 moves event labels clear of the data. No extension
of the simulated trace or fabricated smooth trajectory is shown.
