# R09 material-interface experiment — not promoted

This work proceeds outside the source-frozen electrical checkpoint. The files
in this directory are experiments, not an enabled replacement for the runtime.

The fixed reel outlet is the first ALE node. With paid reference length L,
cell width h=L/N, payout speed u and first-element tangent/stretch vector g,
its material velocity is u*g while its spatial position remains fixed.
An outlet reaction is solved together with reel acceleration, rather than
prescribing payout from a second simulation. The hook mass augments the last
node mass; it is not duplicated as another projectile state.

Writing J/r² as M, the effective reel acceleration mass is M+m0*(g·g),
where m0 is the outlet half-cell material mass. Reynolds transport contributes
the free-cut strain-energy density plus rho*u²*(g·g-1)/2 to the reel generalized
force. That term matches the free-side material-energy flux with the wound
side export; omitting it would only close the unstretched special case.
The free-rope and wound-rope masses always sum to rho*total_length.

The first experiment is a 0.02 s, 1% stretched straight strand with 0.1 m/s
initial payout and a 1 N hook load. At 2, 4, 8 and 16 cells, the maximum
energy discrepancies are respectively about 4.96e-9, 2.86e-9, 1.57e-9 and
8.27e-10 J. Halving dt from 10 to 5 microseconds changes none materially:
this is the first-order ALE spatial error, not a new physical heat term.
This small smooth test does not establish wave/launch/capture accuracy.

`r09_closed_reel_independent.py` eliminates the redundant constrained outlet
coordinates. Reconstruction occurs before evaluating a stage; it is not a
post-step velocity reset or an energy correction.

## Known issue before any promotion

The first prototype's derivative of the outlet tangent uses the payout
upwind branch. During retrieval the adjacent node uses the other donor,
so the bias acceleration must instead use that node's actual ALE position
derivative. Retrieval and spatial perturbations are therefore required
counterexamples. This initial experiment is retained to make that correction
auditable; **it is not a successful bidirectional interface checkpoint**.

Required next gates: payout/retrieval tangent derivative, independent momentum
and energy checks, nonuniform velocity and spatial rope cases, dt/mesh
refinement and runtime budgets, no projection/recreated states, finite
inventory guards, then join actual electrical/gear/clutch/brake states.
The closed spatial rope dynamics must still feed back onto a moving body and
harness before R13/R14/R25 can be closed.

## Subsequent correction and scope audit

The retained payout-only formula gives an independently measured 0.0024 m/s²
outlet-acceleration error in a perturbed retrieval fixture, versus below
1e-10 m/s² on payout. The corrected expression differentiates the actual ALE
node position rate and cell width. Both donor branches now pass the same
2e-8 m/s² independent finite-difference check. Six experiment tests cover
that derivative, eliminated constraint coordinates, straight transport energy,
fixed total rope/hook mass, spatial rotational covariance and domain guards.
An exact-equality test initially differed by one floating-point unit because
its multiplication/division order differed; its expression was parenthesized
to test the intended identical reconstruction, not given a looser physics gate.

The outlet remains an **ideal conservative material transition**. Wound rope
is represented as unstrained annular storage, while the first free element can
be strained. The energy-derived material force is therefore a constitutive
boundary assumption, not proof of an actual finite elastic feed/contact zone.
Passing a total energy check does not independently qualify that transition's
momentum distribution, local stress or dissipation. A physical outlet may have
stored preload, a resolved stretching region, slip and local heat. These must
be bounded with stiffness/transition sensitivity or resolved where they change
a design decision. Do not call this an experimentally validated reel contact.

The launch experiment uses provisional EA=6000 N, replacing the older constant
2000 N/m spring with EA/L. A matched massless comparator uses that same EA/L
potential and its full derivative with respect to paid length. This avoids
misattributing a constitutive-law change to distributed rope mass. In
particular, comparing the approximately 322 N new peak directly with the old
257 N peak would not isolate the effect of rope mass.

The first launch sweeps use 2/4/8/16 cells and a further 32-cell run. Their
10/20 microsecond **caps** do not halve every timestep: the same Courant bound
controls the initial launch transient. Identical peaks in those paired runs
must not be presented as independent timestep convergence. A subsequent run
must halve the Courant fraction too. These cap-only runs remain exploratory.
All cases finish within the 10-minute per-case investigation budget (32 cells:
about 199 s on the current host). Maximum energy discrepancy is 0.00535 J,
but its nonmonotonic mesh trend requires the genuine timestep refinement;
it is never relabeled as physical damping.
