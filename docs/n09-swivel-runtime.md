# N09 finite-mass yaw integration checkpoint

Status: common-runtime mechanics integrated and locally verified; the proposed
relocated hardware package and loaded/slack missions are **not qualified**.

## What changed

The existing variational model now accepts one optional swivel coordinate,
after the sheave-spin coordinate and before person/motor/gear coordinates.
Zero swivel mass preserves the old state size. The new coordinate is finite
inertia, not a prescribed alignment rule.

`n09_swivel_body.py` replaces the yawing subset's reference kinetic energy and
gravity moment by its actual pose-dependent contributions. It does not add
that mass twice. The dry inventory already owns the reference mass/tensor;
the phased carriage already owns its translating reference position. The
sheave's axial rotor inertia is split out once and follows the yawed axis.
The assembled matrix and independently evaluated scalar kinetic energy agree.

The compiled mechanics includes the new mass/potential derivatives. Both
reference and compiled guide contact use the same moving centre and changing
axis, and apply equal-and-opposite load/moment through the yaw port. Relative
surface velocity includes swivel motion. Optional viscous/Coulomb bearing
losses enter the actual force and environment heat, not a reporting-only
channel. Their coefficients remain explicit hypotheses, not measured values.

The N04 configuration accepts an optional `swivel` object with inventoried
component names, pivot, axis and initial angle. Mass, COM and tensor derive
from those components. The guide must be in that set, and all yawing owners
must share the carriage phase if a traverse is present. Duplicate owners,
incompatible axes, invalid tensors and missing explicit swivel-friction fields
reject. Existing coaxial drivetrain owners cannot also be yawing owners.

Old non-swivel guide inputs may omit the three new bearing-friction fields;
these map to zero yaw friction with **no yaw state**, preserving their old
physical model. This is not permission to import old source-bound restart
files as new runs. Mechanical/environment dataclass fields and source hashes
changed; old receipts remain historical evidence and must not be relabelled.
New yaw restart roundtrips preserve the exact configured state and sources.

The old fixed-mass/held-guide and structured free-pose shortcuts explicitly
reject yaw. The full physical finite-difference interval path is available;
no constant-mass shortcut is silently applied to the pose-dependent assembly.

## Verification

`work/n09-swivel-body-tests-v1`: 17 focused checks passed. The broader
`work/n09-swivel-body-tests-v2`: **38 checks passed**, no failures/errors/skips,
with unchanged sources; 166.80 s including import/JIT overhead. Coverage:

- locked-zero-yaw recovery of the previous mass and potential;
- independent point-velocity differentiation and inertia/kinetic equality;
- compiled/reference acceleration, gravity and external-work agreement;
- full guide potential derivatives including the yaw coordinate;
- reference/compiled contact force and slip/bearing heat parity;
- pure translation mass invariance and internal-torque angular-momentum closure;
- owned N04 input/restart, duplicate/incompatible owner rejection;
- old N04, guide, sparse mass, Schur solve and phased-carriage regression.

The test fixture is deliberately small, not the newly selected hardware layout.
These checks cannot establish retention, adequate bearings or mission success.

`work/n09-swivel-dynamic-oracle-v2` runs the restricted common-model yaw mass
and gravitational potential for 10 seconds, with every other coordinate
explicitly supported and no rope/guide contact. An independently calculated
nonlinear pendulum period is 0.5172632732 s. Both cases measure 19 full periods;
the tighter tolerance and halved maximum step produce 776 rather than 390
accepted steps. Maximum period errors are 3.34e-12 / 1.39e-14 s; energy errors
are 1.33e-11 / 4.41e-14 J. The two histories differ by 3.25e-10 rad and
3.74e-9 rad/s. Total campaign cost is 1.45 s. V1, which tightened tolerance
without halving its already restrictive maximum step, remains retained.

This is an analytic limiting-case verification, not a loaded route trajectory.

## Immediate remaining joins

1. Rebuild material length, takeoff and contact partition for the larger
   outward relocation; do not merely translate the old saved cable.
2. Explicit bracket/retainer, housing/shaft interfaces and transmission geometry,
   plus owned mass/tensors and clearance at the actual reconstructed route.
3. Fresh supported equilibrium with yaw free; no old fixed-guide equilibrium
   masquerading as a new package state.
4. Actual off-axis/yaw perturbation, cable transport, slack/re-tension,
   capacity and launch joins, with output/time/mesh/event/energy gates.
5. Requalify useful acceleration shortcuts only after parity against this
   changing-inertia physical model. Viewer component poses must also follow yaw.

There is no human-only blocker at this checkpoint. N09 and N10-N18 remain open.

## Rebuilt extended route

The direct-route constructor now accepts a nonnegative incoming-tangent
extension; the package builder reconstructs both takeoff and guide placement,
material partition and belt envelope from it. A 120 mm extension adds 120 mm
to internal deployed rope and removes 120 mm from wound material. The takeoff
therefore moves axially. For this helical/vertical geometry its axial shift
exactly cancels the extension's axial component at the guide: the guide height
is unchanged. Simply translating the old guide along the incoming ray misses
that cancellation and is not the rebuilt input.

`work/n09-rebuilt-swivel-geometry-v1` repeats 600 poses with the newly derived
package and transmission envelope, additionally checking shaft and flange
envelopes. The 120/140 mm outward and 50/75 mm side candidates survive this
partial screen. A shaft extending all the way to the rope-entry point would
overlap the guide; its end is therefore explicitly set back 40 mm, with a
6 mm thick, 50 mm OD flange behind it. This is a changed provisional part,
not the old shaft subtotal being silently reused. Its shoulder/yoke/retainer
and connections are still to be inventoried and checked. The earlier long
uniform shaft mass is not a finished assembly mass.

Eighteen new/legacy route, partition, tangent, phase, and occupied-envelope
checks pass in 1.24 s at `work/n09-extended-route-tests-v2`. Old fixed-guide
motion receipts remain unchanged; no new equilibrium or mission is implied.
