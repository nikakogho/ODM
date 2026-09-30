# Output-side synchronization brake: conditional candidate

Motor-only damping cannot directly remove output-gear motion inside an open
backlash gap. Test a separate small brake on the gear/output-disconnect input,
upstream of the main clutch. It is not the downstream load-holding brake and
must not be credited with supporting a person. Its stator reaction belongs to
the housing; its rotor inertia, coil supply and heat must be owned.

## Public part comparator, checked 30 September 2026

[Kendrion 86 62103H00-0001](https://www.kendrion.com/en/productfinder/group/product/brakes/86-62103h00-0001)
lists 0.4 Nm static torque, 0.07 kg, 24 V / 6.2 W, 38.5 mm outer diameter,
9 mm inner diameter and 18.2 mm length. The
[PM Line brochure](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes/202407_kendrion_ib_broschu__re_pm_line_englisch_low.pdf)
table and drawing were rendered and visually checked. Type-200 armature
inertia is at most 0.01 kg cm2 = 1e-6 kg m2. Its customer-supplied hub must be
non-magnetizable; the listed mass/geometry are not a mounted assembly.
Local source: `work/n10-sync-brake-source/pm-line.pdf`, SHA256
`4bb5629d4cad83665980c45c179fead08078beebf6f27e67d4af8c1542401d3b`.

This is a power-released holding/emergency brake, not a demonstrated routine
synchronizer. Static torque is not a measured dynamic-friction curve. The
13/27 ms catalogue switching entries are not worst-case loaded bounds or
first-order time constants. Routine micro-slip lifetime, mount/shaft extension,
protection, release sensing, supply and price remain unresolved. In particular,
an unintended application during powered retrieval needs a fault response;
its 10 J emergency-stop value is not a continuous-slip rating.

## Bounded independent experiment

Use the previously parity-checked open-clutch rotor/current equations, add
1e-6 kg m2 to the output rotor and own a separate synchronizer heat integral.
This is a **new-design experiment** seeded with prior final kinematics, not
an uninterrupted history in which a rotor acquires mass. A later common-runtime
mission must include the new rotor from initialization and redo affected work.

Provisional smooth capacity rises after 50 ms over another 50 ms; these are
declared sensitivity assumptions, not catalogue timings. Sweep 0, 0.004, 0.04
and 0.4 Nm, plus a 2.5 s delayed-application negative control. Retain the same
two-second window, final-100-ms speed/current/mesh guards, 1 nJ energy check
and two reference tolerances. Total budget 120 s. Smooth friction uses 1e-4
rad/s regularization; no ideal static lock or erased velocity is introduced.

An energy-valid readiness result can justify integration and a geometry/mass/
power dossier. It cannot qualify that catalogue brake for this duty or close
the finite main-clutch, moving-housing or measured-signal obligations.

## Independent result

`work/n10-output-sync-reference-v2` completes all ten runs (five scenarios,
two tolerances) in 29.038 s with unchanged sources. All energy/refinement
checks pass. The 0.004/0.04/0.4 Nm assumed applications satisfy the final
readiness window, while absent and too-late application do not. Additional
synchronizer heat is about 0.627 microjoule in this small residual-motion
experiment. That does not set a lifetime rating or cover powered engagement.
Three passivity/ramp/analytical-damping/heat tool checks pass independently.

V1's final serializer rejected a NumPy boolean, losing its uncommitted
in-memory campaign result; no completed campaign is credited to that attempt.
V2 writes each completed run immediately and uses a Jacobian that explicitly
has zero feedback from heat/work counters. This removes the zero-column
finite-difference overflow problem without changing physical equations.

Keep this as an architectural fallback pending the corrected controller's
continuous-cycle results. Do not add hardware just because the old controller
left residual motion. If required, the common runtime must own actuator state,
housing reaction, dedicated heat and added inertia from initialization, then
repeat the affected mission; the reference alone does not satisfy those joins.

Before adding that hardware, test a no-new-part sequencing comparator. The
actual old retrieval's isolation checkpoint has zero output-gear velocity
while the existing clutch and brake still hold it, but motor velocity is
0.805 rad/s. Electrical and mechanical isolation have previously been issued
together. Keeping the mechanical clutch closed while the electrical snubber
settles the motor could prevent exciting output backlash after opening.

Use that actual pre-opening state in the independent rotor equations, constrain
the output only through the existing held clutch/brake for 0.1/0.3/0.5/0.7 s,
then release the constraint without changing any state and continue to two
seconds. Record its reaction (zero work at zero output speed), all heat and
the final readiness window. Require both reference tolerances, <1 Nm holding
reaction contribution and 1 nJ energy agreement; total budget 120 s. This is
an alternative history from the earlier checkpoint, never a rewritten old
passing cycle. Common-runtime actuation sequencing is still a separate join.

The sequence reference completes all eight runs in 15.121 s. Holding for
0.1 or 0.3 s fails the unchanged final speed guard (~0.001024 rad/s); holding
for 0.5 or 0.7 s passes both temporal resolutions with zero final gear speed.
Maximum held-reaction probe envelope is 0.851 Nm and energy residual is below
3e-13 J. The similar shorter-hold outcomes are not a history reset: the motor
can still cross the backlash after those early release times. The successful
longer holds dissipate about 64.8 microjoules through the existing isolated
motor/loss paths, with no added brake or electrical work source.

Three source-frozen tool tests cover unchanged input/history, exact held
coordinate, positive owned heat/zero input work, unsupported initial motion,
invalid timing and the short-hold counterexample. This is a promising
no-new-part sequence comparator, still not a finite-actuator/common-runtime
pass (`work/n10-sequenced-disconnect-reference-v1`,
`work/n10-sequence-tool-tests-v1`).
