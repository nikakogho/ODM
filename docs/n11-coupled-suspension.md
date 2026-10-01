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

In progress. Root compliance is an explicit six-component connection to the
old frame. Both load demands and assumed stiffness are to be retained. Any
local disturbance result must include flexible supports, not only a rigid
re-export of the new pose.

## S3: continuous free-body mission

Not yet admitted. It requires a passing S2 representation joined continuously
to launch/retrieve/stop/hold, with no reset to the static solution and no
silently omitted flexible state. The prior supported mission and failed
free release remain controls, not substitutes for this run.
