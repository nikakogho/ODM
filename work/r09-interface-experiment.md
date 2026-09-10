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

## Translating carrier and actual-driver experiments

The carrier now translates in three dimensions, with orientation constrained.
Its instantaneous carried mass includes the wound rope and decreases as the
free cable gains that same mass. The carrier momentum equation includes the
material flux reaction `-rho*u²*g`; omitting it breaks momentum conservation
and changes results when the entire initial system is given a velocity boost.
The carrier acceleration and reel acceleration are solved in one 4-by-4
symmetric mass system, with the outlet half-cell's cross-coupling retained.

Tests check both transport directions, a Galilean velocity boost, uniform
free fall and the correct total-weight impulse. A further experiment joins
the real-current driver through a separate gear output rotor and finite
clutch. Its clutch impulse uses the **coupled material/carrier mobility**,
not the bare drum inertia. Thus a clutch impulse changes carrier velocity
as well as drum speed while preserving total linear momentum. Motor inertia
is again owned only once. Open-clutch current changes leave rope motion
unchanged; locked common-stage energy/momentum and a 0.5 s static-load test
pass without artificial slip creep. An explicit friction-event lock result
is used rather than comparing a multiply/divide round-trip angular speed.

These remain unpromoted experiments. They do not yet include the output brake,
capture lifecycle, rotations, articulated body, harness, collision or a full
end-to-end acceptance campaign. Orientation constraints mean no claim of free
angular-momentum conservation. All prototype inputs are provisional.

## Genuine launch refinement and next runtime gate

The further 16/32-cell run halves both the timestep cap and Courant fraction.
At 32 cells the 0.6 s launch costs about 377 s, with maximum energy discrepancy
0.00533 J. Tension peaks barely change under this genuine temporal refinement,
but the 32-cell final payout speed changes by approximately 0.0108 m/s.
The 16-to-32-cell refined hook-speed difference is approximately 0.0106 m/s.
Small final-position differences therefore do not establish converged
velocities or capture-phase behavior. No full launch qualification is asserted.

A straightforward 64-cell / further refined reference risks exceeding the
10-minute per-case budget. The next R12 enabling action is a compiled version
of the **same declared equations**, checked against the independent readable
reference on derivative, energy, momentum, switching and whole trajectories.
This cost/benefit decision is recorded before extending the campaign. It is
not permission to change damping or widen an acceptance threshold. Before
promotion, require 2 mm endpoint/paid-length, 2 N peak-tension and 0.01 m/s
endpoint/payout-speed refinement gates, with numerical energy discrepancy
below 0.01 J; retain failures and refine until those gates are genuinely met.

## Compiled-backend failure retained

The first compiled attempt passes 36 seeded instantaneous derivative/energy/
momentum/mobility comparisons, short bidirectional trajectories and inventory/
collapse guards. But its full 0.6 s 16/32-cell trajectories fail the declared
1e-6 complete-state / 1e-5 N peak comparison gate. Maximum full-state differences
are 0.280 and 0.331, concentrated in internal rope velocities, despite peak
tension differences below 3e-10 N. It is **not enabled or accepted**.

At 16 cells, endpoint-speed difference is about 0.00624 m/s and paid-speed
difference about 0.000424 m/s; at 32 cells they are about 0.000376 and
0.00335 m/s. Those smaller output differences do not erase the failed full-state
gate. Evaluation of the compiled derivative at the actual retained final
reference states differs by less than 8e-10 in any component. Arithmetic-order
sensitivity in this zero-viscosity tension-only case is a hypothesis, not
yet an established explanation. The next diagnostic compares on a shared
timestep sequence and includes an independently perturbed reference run.
Reference execution remains available; no damping parameter or tolerance is
being changed to force backend acceptance.

The shared-clock probe confirms substantial sensitivity in the readable
reference itself: a one-ULP initial paid-length change produces a 0.211
maximum complete-state difference by 0.6 s. The backend/reference difference
on that same clock is 0.158. This establishes sensitivity of this discrete
undamped benchmark, not a claim that every real rope has the same behavior.
Matching several arithmetic associations in backend version 2 still fails
the unchanged complete-state gate (0.147/0.326 at 16/32 cells).

One concrete remaining source is identified: the reference constructs the
free interval as `total - (total - paid)`, while its reel and outlet use
`paid` directly. For short spans this subtractive cancellation makes the
same supposedly owned length differ by a few floating-point units between
interfaces. The homogeneous cable evaluator depends on interval length,
not the arbitrary absolute material-coordinate origin. A local material
coordinate origin can therefore expose exactly the owned paid length,
without changing force laws, damping, flux velocities or acceptance gates.
This proposed numerical-coordinate repair must get fresh reference and
backend runs; old full-state failures remain retained.
