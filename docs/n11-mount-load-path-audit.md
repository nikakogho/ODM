# N11 dependency audit: current mounting cannot hold the upright carrier

Status: early load-path audit only; N09 remains open and N11 is not complete.
This finding explains a limitation of the free-support diagnostic fixture.

The current configuration connects the carrier to the person with two
tension-only axial straps. Their carrier endpoints lie on one transverse
line, about 0.20 m behind the assembly origin. Rotation about that line
leaves both carrier attachment points fixed. Therefore, regardless of strap
tension, those two forces cannot provide a moment about that axis.

For the retained upright, supported direct-route equilibrium, the independent
potential-gradient/virtual-work calculation gives **471.666 N m** net torque
about that mounting line. A separately transformed Cartesian force/moment
calculation agrees. Endpoint velocities under unit pivot rotation are below
3e-17 m/s; strap virtual powers are at most 1.5e-14 W. A finite rotation
identity also checks that both endpoints stay on the same fixed axis.

Evidence: `work/n11-mount-pivot-audit-v1/summary.json`; reproduce with
`python -m work.n11_mount_pivot_audit --output <fresh-directory>`.
The imported physical equations, input/model and retained state are verified;
no new dynamics law or support was introduced. The existing artificial
attitude constraints supply a missing moment in that supported fixture.

## Consequence for the next mounting design

The upright two-strap geometry is rejected as a complete free-wearable mount.
Do not try to make it look stable by changing solver tolerances, adding an
unlabelled rotational lock, or pretending a larger motor/brake solves the
missing external mounting moment. Its eventual free hanging pose remains
unknown; this audit is not a dynamic-instability or human-injury finding.

The N11 candidate must provide an explicitly modelled load path through
non-collinear attachments and, where used, body/backplate contact, or change
the pickup/mass arrangement so the required moment is reduced. More straps
alone are not proof: check force directions, unilateral contact, slack,
clearance, static equilibrium, posture and actual available moment capacity.
Internal mounting reactions still cannot cancel the whole-system external
moment identified by the COM/load-line audit; both balances are required.

The supported N09 retrieval remains a useful cable/drivetrain witness.
The free-support release is a stress test of this incomplete mounting, not
evidence for a finished harness. Keep its numerical failure visible, but do
not make reproducing prolonged motion of this rejected upright mounting the
only route to useful whole-device integration. A corrected N11 mounting is
an explicit prerequisite for a representative free-wearable mission.

No physical experiment, hardware order or human-load trial is authorized or
qualified by this audit. Parameters and mechanical contact predictions remain
provisional until later external evidence.

## Reuse and integration decision

The earlier `stage09b1_routed_static_harness_3d.py` already contains an
eight-branch rigid pelvic-yoke topology, a nonnegative six-dimensional wrench
solver, surface routing, friction checks and mirrored/rigid-transform audits.
Reuse those laws and tests, not their old trajectory or old load magnitudes.
Its `_solve_frame` balances the inherited cable wrench; it does not include
the present 52.7 kg equipment inventory, its COM, moving guide or shaft loads.
Calling the old yoke result the answer for the current machine would repeat
the integration gap.

The selected variational runtime already supports arbitrary numbers of
point-to-point tension springs and a separate six-DOF person. Its four-strap
tests verify force/moment transfer and conservation, not routed skin contact.
The stationary-plane body-contact module uses a different articulated state;
adapting its law requires an explicit two-moving-body Jacobian and ownership
check, not a direct import with incompatible indices.

The next N11 sequence is therefore:

1. Fit the existing yoke topology around the current configurable body and
   equipment proxies. Inventory every added rigid member and connection.
   Screen body/equipment and rope/structure intersections before dynamic runs.
2. Solve carrier and person force/moment balance together, including component
   weight and actual line pickup(s). Keep single-line hanging posture distinct
   from upright supported motion and from a two-line tension solution.
3. Map the existing routed unilateral strap/contact laws into the selected
   runtime, preserving action/reaction, elastic energy and friction heat.
   Set real rest lengths once; do not resize straps at each timestep.
4. Check rank/available wrench cone, slack cases, body pose, contact/clearance,
   mirror/frame covariance and free equilibrium. Only then resume representative
   free-wearable missions. Finite equilibrium is not dynamic stability.

N09 supported cable qualification can continue in parallel with this design
dependency. The failed 0.09 s old free-release prefix remains a retained stress
test; passing it is not a prerequisite for accepting a different mounting.

## Body/package proxy screen

`work/n11-body-package-screen-v1` checks the actual supported equilibrium
using oriented-box separating axes. It finds intersections between the
declared body box and `battery`, `left_caliper_-0.145`, and
`right_caliper_-0.145`. Both original carrier strap endpoints are inside that
body box. Separated/overlapping-box limits and rigid-transform covariance pass.
This rejects the present proxies as a clearance-complete wearable layout;
an occupied-box intersection is not proof that detailed manufactured solids
or a measured human surface intersect. Resolve it using declared geometry,
not a blanket exemption or an unexplained narrower body.

Potential changes are battery relocation, greater lateral caliper clearance,
and an explicitly external yoke/backplate with routed straps. Any move changes
COM, tensor, component clearance and required moments, so it must regenerate
the package and equilibrium and repeat affected dynamics. Simply moving the
body farther behind the pack may clear a box while worsening the load-line
offset; this is not adopted as an automatic fix.
