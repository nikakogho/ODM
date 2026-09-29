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
