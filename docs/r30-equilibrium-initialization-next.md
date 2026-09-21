# R30.g4: next equilibrium/initialization work

This is the next engineering integration contract, not a completed solve.
The current explicit-input path preserves data and exposes acceleration; it
does not promise that arbitrary supplied poses and harness lengths can hold
still. The 50 ms tilted-input witness is deliberately not in equilibrium.

## Exact substeps

1. **R30.g4.a — stationary residual audit.** Evaluate the actual joined model
   at the supplied pose, command and cable state. Report equipment, terminal
   and articulated-body accelerations; cable-gradient and material-velocity
   derivatives; current and bus-voltage derivatives; closure and static-port
   residuals. Retain units and separate tolerances. Do not compress all these
   into an unexplained mixed-unit norm.
2. **R30.g4.b — declared free-variable contract.** Name every variable the
   solver may change, its units, bounds and provenance. Pose, rest lengths,
   anchor geometry, cable state and circuit state are distinct ownership
   categories. Fixed values remain unchanged, with an explicit before/after
   comparison of their canonical representation.
   No inferred permission to change measured geometry or bought components.
3. **R30.g4.c — bounded feasibility solve.** Solve only the declared problem.
   Explicitly fix coordinate gauges, report rank/conditioning using stated
   scaling, and refuse inconsistent or underdetermined requests. Successful
   numerical termination alone is not acceptance: re-evaluate the unscaled
   physical residuals and all parameter/geometry/port constraints afterward.
4. **R30.g4.d — feasible and impossible fixtures.** Recover an independently
   checkable symmetric case, then perturb mass and harness position. Include
   slack straps, inadequate support, incompatible geometry, insufficient
   electrical/port capacity, gauge freedom, invalid bounds and immutable-field
   tests. Preserve rejected outcomes. Check spatial refinement where the
   cable discretization affects the stationary residual.
5. **R30.g4.e — controller handoff.** Initialize command/controller state from
   the accepted physical operating point without an unexplained force or
   current jump. Compare uninterrupted/split continuation and apply a small
   commanded motion before moving to the R30.g5 sensitivity campaign.

## A powered hold is not a zero derivative of every state

At a stationary powered hold, resistive losses still accumulate heat and the
battery's chemical state changes. Therefore solving every derivative of the
complete ODE to zero would request an impossible operating point whenever
holding consumes power. Mechanical stationarity and approximately steady
current/bus voltage are an instantaneous operating-point condition; heat and
chemical-state rates must remain physically nonzero and explicitly reported.
This does not authorize resetting those states during continuation.

Likewise, a stationary cable state must be tested against the actual spatial
operator, not just a total-weight force balance. Numerical flux and gravity
discretization may leave residuals even when a hand calculation balances the
end loads. Do not hide such residuals by inventing cable motion, changing
gravity, removing cable mass or relabeling a transient as exact equilibrium.
If a stationary discrete solution is unavailable under declared constraints,
record that result and investigate the spatial operator/refinement explicitly.

No equilibrium constructor, controller qualification or new hardware rating
is established by this plan. The physical and electrical parameters remain
provisional until the later evidence gates are met.
