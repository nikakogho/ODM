# Explicit swivel package checkpoint

The extended-route candidate now owns both pivot assemblies, bearing masses,
steel yoke plates, three hollow aluminium brace members per side and small
weld-material allocations. Annular tensors use their actual bore rather than
bounding-box inertia. Only the active left side has a free yaw coordinate;
the right side is stowed. This is a supported, single-active-line candidate.

`work/n09-swivel-owned-package-v3/summary.json` records 55.21448 kg equipment,
175.21448 kg with the 120 kg person, 1.01510 kg active yaw mass and 2.09885 kg
active phased carriage mass. The added assembly is not massless. This package
does not include the separate N11 widened-frame candidate; their claims must
not be combined. Fasteners, real connection machining, guide axle/bearing and
keeper remain incomplete. Catalogue bearing rolling-element inertia is an
explicit uniform-annulus approximation.

## Clearance and regression

The first full partial-assembly screen retained three bearing/brace warnings.
The old brace upper plane penetrated the 42 mm bearing outer envelope by 1 mm.
Increasing its centre drop from 40 to 45 mm moves the upper surface to the
25 mm housing radius. An analytic support-plane test uses a solid cylinder
envelope for annulus-versus-box pairs: finding a plane certifies separation;
failure retains the warning. It does not sample a curved surface or waive an
overlap. Coaxial annular voids are handled separately.

`work/n09-swivel-assembly-clearance-v2/summary.json` has no unintended envelope
hits over 15 poses (0.6/8/16 m, active yaw -60/-30/0/30/60 degrees), but up to
40 named joint-envelope intersections remain unresolved. Contact at nominal
fits, housing saddle, flange/yoke connection, carriage interface and weld
envelopes are not manufactured clearance qualifications. The screen is not
continuous swept-volume proof, cable retention, load capacity or dynamics.

`work/n09-swivel-package-tests-v4/summary.json`: 22 checks pass, no skips or
errors, source unchanged. Tests cover mass ownership, annular tensors,
translation invariance and positive mass matrix at finite yaw, tube cross-axis
orientation, collision and separation counterexamples, and package regressions.
The old N11 test now regenerates its cheap static fixture; production rejection
of stale source-sealed receipts remains intact and is tested. Failed earlier
test/screen receipts are retained.

Next: fresh supported equilibrium with free yaw, then bounded loaded yaw and
retention checks. No old dynamic receipt qualifies this changed package.
