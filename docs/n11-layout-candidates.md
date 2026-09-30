# N11 layout candidates: address clearance and external moments together

This is a necessary-condition design screen, not an N11 completion, harness
solution, launch mechanism or new qualified trajectory. The old N09 supported
route and its failures are retained unchanged. Reproduce using
`python -m work.n11_layout_candidates --output <fresh-directory>`.

The original equipment has a large fore/aft offset between body/equipment COM
and its outgoing rope. Rotating the equipment layout 180 degrees around the
vertical shaft direction moves both rope exits toward the body side while
preserving the existing coaxial topology. Rotation alone introduces additional
body intersections, so it is explicitly rejected as a finished modification.

The latest candidate in `work/n11-layout-candidates-v3` additionally:

- increases drum lateral half-spacing from 0.20 m to 0.32 m;
- relocates the battery, ESC/cooling and brake-release supply;
- moves the right guide's carriage/screw to its outboard side and rebuilds the
  connecting transmission envelope; places launchers/projectiles outboard;
- lengthens the existing crossbars with corresponding derived mass;
- chooses a provisional fore/aft body/harness position to align the suspended
  payload COM with the two outgoing line planes for the 120 kg static screen.

Equipment mass rises from 52.701 to **53.151 kg**, before the unresolved real
mounting/yoke/connector/guard inventory. The 40 kg provisional target still
fails. No catalogue fit, price or structural rating is inferred.

For the declared 0.40 x 1.70 x 0.25 m rigid body box, the final candidate has
no equipment/body box intersections in the screened nominal pose. An earlier
0.30 m half-spacing candidate still intersects both disc proxies by 1.6 mm
and remains rejected. Equipment/equipment, rope, route, articulation, fit and
motion clearances are separate unfinished checks; no final packaging claim.

The two-line *static necessary balance* yields positive unequal line shares
(about 50.3/49.7 percent) and cancels the approximate fore/aft weight moment.
These values are not imposed on a dynamic model. The calculation excludes the
deployed rope/projectile and less than 3 g of internal rope; it is a coarse
load-line decision, not exact distributed equilibrium. Changing person mass
without moving the already chosen geometry leaves a residual moment; the test
deliberately does not refit the body or rest lengths for each sample.

**Single-line upright balance still fails:** its lateral moment is about
544 N m. A rigid combined assembly would need roughly 44 degrees of tilt to
put its COM below that pickup. That is not a prediction of the actual person
pose or a claim the groove retains an off-axis rope. A real harness allows
relative motion and may need another pickup/guide arrangement for one-line
operation. This screen does not solve that remaining requirement.

Next: connect the existing routed-yoke/contact laws to a complete inventoried
mount and solve actual carrier/person equilibrium with slack and contact. Then
repeat guide retention, structural, clearance and dynamic checks. No hidden
angular constraint or automatic equal line split is permitted. The current
two point straps remain in the candidate input only as an explicit unresolved
placeholder, not as a newly accepted harness.

## Eight-branch port reuse check

`work/n11-eight-branch-mount-v2` applies the existing Stage 9B-1 nonnegative
wrench solver to eight ideal body-fixed attachment nodes in the current
variational state. All forces are tensile (approximately 108–184 N), and
rest lengths are sized once then fixed in the normal input schema. The person
force/moment residual is below 3e-11, total internal force/moment cancel, and
the elastic body tangent is locally restoring **with the carrier fixed**.
This verifies compatibility of the reused load-sharing law and current ports.

It does not supply the rigid members connecting those eyes to the machine,
resolve strap/equipment intersections, distribute forces through real webbing
around skin, or prove free suspension. The ideal eyes may occupy equipment
envelopes; routing and actual members must precede acceptance of this mounting.
Do not add its mathematical pass to a hardware-feasibility tally. It is the
port-level starting point for the actual N11 structure/contact join, not an
alternative finished wearable design.
