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
