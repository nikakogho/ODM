# Off-axis loaded swivel: static design screen

`work/n09-swivel-offaxis-equilibrium-v1` solves nine fresh supported states of
the same owned 55.21448 kg equipment / 120 kg person package. The receiver
position is rotated around the incoming tangent; yaw is seeded near that
angle but remains a free coordinate in the actual balance solve. Every cable
node and both supported vertical body positions remain free. These are static
solutions, not an animation or physical motion between the poses.

All nine states satisfy the force, acceleration and receiver-weight gates.
Every active contact sample is in the groove interior, with no rim/corner
samples. The earlier fixed-guide 30-degree unguided result is not erased; this
is a changed architecture with its additional real mass and yaw degree of freedom.

| Receiver rotation | Solved yaw (approximately) | Brake demand | Static guided hold |
|---|---|---|---|
| 0 degrees | 0 degrees | 76.599 N m | Pass |
| +/-15 degrees | +/-15.052 degrees | 79.362 N m | Pass |
| +/-30 degrees | +/-30.052 degrees | 88.685 N m | Pass |
| +/-45 degrees | +/-44.899 degrees | 108.685 N m | Pass |
| +/-60 degrees | +/-59.250 degrees | 151.265 N m | **Fail: exceeds 145 N m** |

The opposite-angle load demands match to numerical precision. The higher-angle
failure is brake insufficiency, not loss of guide contact or a failed static
solver. The actual receiver rotation and solved yaw are different quantities.
No continuum of angles is qualified from nine points.

Total runtime is 127.65 s, including 120.11 s first compilation. Sources were
unchanged. `work/n09-swivel-offaxis-audit-v1` subsequently checks the actual
saved rope against the added hollow pivot, yoke and brace material: all nine
poses clear. Both +/-30-degree equilibria also pass local stiffness symmetry,
derivative refinement and independent potential-curvature checks. This is
finite sampled clearance and supported local stability, not continuous motion.
The keeper, actual joints, free-body attitude and dynamic retention remain open.

## Dynamic boundary remains unchanged

The distinct state-unit impulse investigation in
`work/n09-swivel-jacobian-probe-v3` still fails the 120 s interval budget. It
reaches internal trial time 10.34061 ms of 20 ms with 36,500 mechanics calls
and 41 Newton matrices; no interval or heat audit is accepted. Its altered
numerical allocation is recorded explicitly, including the actual per-state
absolute tolerances. Twelve focused checks pass in
`work/n09-swivel-newton-tests-v3`; those do not turn the motion failure into a
pass. The original uniform-allocation failures remain retained.

The next bounded comparison uses the already available BDF integrator on this
loaded (not the earlier slack) transient, with the same physical laws, state
units, force/reaction-equivalent optimizations and 120 s budget. A BDF success
would still need refinement and independent energy/output checks.

The BDF result is now retained in `work/n09-swivel-jacobian-probe-v4`:
it also fails the 120 s budget, at internal 7.02752 ms of the requested 20 ms,
with 14,839 mechanical evaluations, 144 Newton matrices and 51,984 force-only
evaluations. There is no accepted interval, heat audit or tighter-time case.
It is not promoted over Radau.

## Execution-order adjustment after the bounded comparison

N09 stays open. The tested static swivel architecture is useful, but the
disturbed-yaw/slack runtime and full cable qualification remain unresolved.
Do not launch another unbounded local stencil/tolerance/solver sweep. Advance
the independently necessary N10 physical drivetrain/thermal integration, using
existing qualified reduced witnesses where their scope applies. This is
ahead-of-N09 work, not completion of N09 or qualification of a full mission.
Return to N09 before N13/N16/N18 release gates. This ordering avoids making
every independent machine feature wait on one difficult diagnostic, while
retaining all failed cases and the final distributed-physics obligation.
