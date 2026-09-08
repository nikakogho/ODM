# R13 simultaneous drivetrain friction contacts

Status: integrated mechanical contact substep; R13 is not sealed.

The evolving articulated/material model can now include independent dry torque
links between explicitly owned, aligned relative rotor coordinates. Rope
traction, the traction brake, clutch-like links, storage constraints and the
body joint share one mass matrix and acceleration solve. Contacts may stick,
slip or release independently; pressure is not frozen before the added torque
loads are applied. Restart configuration includes the link ownership/capacities.

## Evidence

- Four new tests cover simultaneous force/power balance, common constraints,
  evolution, exact restart, source/configuration rejection, zero-capacity release,
  velocity projection and invalid ownership, axes and capacities.
- A 20 microsecond soft-material run at 2 and 1 microsecond timesteps completed
  all nine campaign gates. Both runs localized the first clutch sticking event
  to `[4.524886131286621, 4.5248870849609375]` microseconds.
- Both midpoint restarts replayed exactly. Maximum final packed-state difference
  was `4.44e-16`; energy residual stayed below `1e-8 J` (observed about `1.7e-13 J`).
- The plot uses output-sample dots and the actual localized event time. Connecting
  coarse output samples across the jump would falsely suggest different event
  times even though the solver event brackets are identical.

Evidence: `simulation/results/r13d-dry-links/campaign/summary.json` and
`dry-links.png`. Full regression passed all **995 tests**, no failures/errors/
skips, exact discovery/execution IDs and unchanged sources, in 310.6 seconds.
The report is `simulation/results/r13d-dry-links/full-verification/regression.json`.

## Not established

This test is very short and uses provisional soft material. It is not an
electrically powered retrieval, realistic-stiffness endurance run, supported
ascent, multi-turn qualification, or physical calibration. The second friction
link is not a mechanically latched disconnecting limiter. That behavior and the
electrical/gear energy join remain required before R13 closure.

See [drive join contract](r13-drive-join-contract.md) for the next equations,
ownership rules and fault/event gates.
