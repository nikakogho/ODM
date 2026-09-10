# R12 material-coordinate mesh comparison

Before reading the new two/four-cell result, the comparison is fixed in
`scripts/cable_mesh_compare.py`. It samples 65 common deployed material labels
on the two cables. Material velocity includes the payout transport term;
interpolating raw moving-node velocities would not compare the same quantity.

Required limits are 1 mm maximum coordinate-component difference, 0.05 m/s
material-velocity-component difference, 2 N tension difference, 1e-4 s capture
time difference and 0.05 J accounted-energy error. Shared body/drive coordinate
and rate limits remain 0.001 and 0.05 in their respective units. Two meshes
alone cannot establish the asymptotic convergence regime.

The comparison rejects partial runs, changed/mismatched source manifests,
different physical/controller/solver inputs and different horizons. It checks
common material labels even when deployed lengths differ. Three unit tests
verify affine material motion across different lengths and meshes, undeployed
and nonfinite rejection, and incomplete/source-mismatched run rejection.

This is a new spatial diagnostic, not a replacement for the existing temporal
limits or an assertion that two/four elements are adequate.

## Result: failed, retained

Fresh same-source runs completed: two elements in 224.66 wall seconds and four
in 584.79 seconds. Maximum energy errors were 1.09e-7 and 2.31e-8 J. Nevertheless
the comparison fails: cable position 0.06912 m, material velocity 6.2924 m/s,
tension 33.36 N and capture time 0.0013966 s. Shared non-cable coordinates/rates
also fail (these maxima include drive angles, not just person displacement).
See `work/r25-adaptive-reduced-mesh-comparison-v1/summary.json`.

The undamped two/four-element cable is not spatially resolved. The result does
not by itself identify whether a particular omitted physical mechanism is the
cause. Future constitutive/contact additions must be declared changes of the
physical model and independently verified, not presented as numerical fixes
to this undamped case. Higher-resolution runtime remains an engineering issue.
