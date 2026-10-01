# N11-S1/S2/S3 execution record

Simulation only. These substeps do not replace the master N11 acceptance
criteria or qualify hardware. Inputs remain provisional and mass-heavy.

## S1: coupled static suspension

The new reference solves support deflections, six person-pose coordinates,
carrier inclination and finite-guide tangent geometry together, with **all
eight strap rest lengths unchanged**. Structural mass is owned once, using
consistent beam interpolation and three-point quadrature for its gravity and
first moment. Person and whole-system force/moment residuals are checked.
The carrier's position/yaw reference is a coordinate choice, not an applied
holding force. Root constraints connect the members to the carrier only.

The 40 mm candidate equilibrates with 16.52 mm maximum support displacement,
about 17.36 mm person translation, and positive 1.83--470.99 N strap loads.
The 50 mm candidate gives 8.14 mm displacement and 11.69--470.58 N loads.
Both pass the nominal deformed-clearance screen. This explains why the old
one-pass all-slack result was not a final equilibrium.

The 25 mm cantilever fails the small-rotation and all-taut design gates.
Adding simple planar or spatial braces is not automatically a solution:
both examined variants conflict with the left traverse belt guard; the
spatial version also loses a strap's positive load. These failures remain
in `work/n11-coupled-campaign-v2` alongside the passing heavier candidates.

An initial clearance audit reported false body penetrations of order
1e-16 m at transformed surface attachments. The correction snaps only
32-machine-epsilon surface uncertainty in body-local coordinates. Tests
still reject a genuine 1e-9 m inward offset and an inward-running strap.
It does not add an engineering clearance allowance. Initial output v1 is
retained, not silently replaced.

The centreline envelope uses cubic beam interpolation and a bound on chord
deviation. Joint interfaces and strap/body contact patches remain explicitly
excluded, not declared fitted. Small-strain elastic beams and rigid person
geometry remain reductions; no large-deformation or anatomical claim.

Evidence: `work/n11-coupled-static-v1`, `work/n11-coupled-campaign-v2`, and
`work/n11-s1-tests-v1` (27 selected tests pass, unchanged producing sources).
Independent controls cover a second initial guess, consistent gravity versus
potential derivative, mass replacement, positive beam stiffness, transformed
attachment handling, deformed body collision and brace ownership.

**S1 nominal reference checkpoint is complete at this stated scope.** The
50 mm option is carried forward as a diagnostic because the 40 mm option's
minimum tension leaves little disturbance margin. Neither is a selected
cheap/light build. S2 must not assume infinitely stiff root joints.

## S2: interfaces and local motion

**Not accepted.** Root compliance is now explicit in all six components.
The 50 mm tube candidate passes static/clearance with rotational interfaces
of 1e6 or 1e5 Nm/rad, but loses a taut strap at 1e4 Nm/rad. Root demands are
about 641 N and 388 Nm at the stiff setting. These are demands, not ratings.
The 1e3 case does not converge and must not be interpreted as an equilibrium.

The four listed old frame bars cannot justify those stiff settings. Treating
their inventory envelopes as solid aluminium proxies (assumed E=69 GPa),
fixing their far ends and translations, and even using a generous polar
torsion bound gives a largest corner rotational stiffness of only
9,109 Nm/rad. This is a necessary screen of the bars alone, not a complete
frame FE model. Unknown parallel load paths receive no credit. The selected
stiff-interface reference therefore requires an explicitly inventoried
stronger structure; it is not the current frame validated by simulation.

The new floating reference has 84 mechanical coordinates: carrier 6, person
6, and support 72. Neither body is held in the world. Owned tube mass,
cross-section rotary inertia, exact finite body rotations, geometric inertia
bias, gravity, elastic strain and tension-only damped straps are included.
The guide is frozen relative to the carrier, the world cable anchor is fixed,
and winding/launch dynamics are absent. That boundary is deliberate.

Tiny linear releases pass, but finite linear disturbances encounter slack
and leave the linear regime. The nonlinear 0.2 s midpoint releases complete
and replay exactly after deterministic step subdivision. Energy plus strap
heat closes within 5.4e-6 J, but the normal/tight velocity comparisons fail:

| Initial disturbance | Max position difference | Max material-point velocity difference | Max strap-force difference |
| --- | ---: | ---: | ---: |
| Carrier sideways 0.05 m/s | 5.29 micrometres | 0.00348 m/s | 0.902 N |
| Carrier roll 0.1 rad/s | 3.13 micrometres | 0.00242 m/s | 0.700 N |

The velocity gate is 0.001 m/s. Raw generalized rates also fail, by more.
Good energy and replay do not override these failures. One/two straps become
slack, respectively; they are not allowed to push. Sampled deformed clearance
at 50 ms intervals passes, but is not continuous collision qualification.
The first Radau attempt was stopped without an accepted interval; it is not
counted as a passing trajectory. Midpoint v1 iteration failures are retained.

Evidence: `work/n11-interfaces-v1`, `work/n11-existing-frame-interface-v1`,
`work/n11-floating-release-v1`, `work/n11-midpoint-release-v2`, and
`work/n11-release-geometry-v1`. `work/n11-s1-s3-tests-v2` passes 53 selected
tests with unchanged sources. These test equations, inertia/energy identities,
mass ownership, deterministic restarts, clearance and fail-closed admission;
they do not make the failed engineering cases pass. Regression v1 retained
one exception-type error; explicit nonfinite-state guards corrected it.

## S3: continuous free-body mission

**Not admitted and not run.** It requires a passing S2 representation joined continuously
to launch/retrieve/stop/hold, with no reset to the static solution and no
silently omitted flexible state. The prior supported mission and failed
free release remain controls, not substitutes for this run.

`work/n11-s3-admission-v1` records three failed prerequisites: the actual root
load path, nonlinear disturbance convergence, and mission-runtime ownership
of the flexible states. The current N04 input contract rejects the elastic
support extension. Exporting just the equilibrium into it would silently
discard 72 coordinates, their forces/inertia/energy and restart state.

### Remaining repair sequence (computer work, not a human-only blocker)

1. Bound the stiff-mode numerical failure with an independently tested
   stiff-decay method; preserve the same error gates.
2. Replace/reinforce the actual frame and explicitly model its connected load
   path, mass, deflection, interfaces and occupied volume. Do not assign an
   unsupported root spring to the old bars.
3. Re-solve static equilibrium and repeat nonlinear disturbances/clearance
   for that actual candidate. Reject geometric or structural failures.
4. Join the accepted flexible state into the mission runtime, with consistent
   port forces, inertia/bias, energy and saved-state replay. Test the join.
5. Only then execute a fresh continuous launch/retrieve/stop/hold mission,
   including paired tolerances, disturbance/fault cases and deformed clearance.

No cheap/light final architecture, hardware qualification or physical-world
feasibility certification follows from this checkpoint. Master N09/N10 joins
and the broader N11 acceptance criteria remain open.
