# R30.g4: next equilibrium/initialization work

This is the engineering integration contract, not a completed solve.
The current explicit-input path preserves data and exposes acceleration; it
does not promise that arbitrary supplied poses and harness lengths can hold
still. The 50 ms tilted-input witness is deliberately not in equilibrium.

23 September: [bounded coupled vertical examples](r30-coupled-vertical-operating-point.md)
now pass g4.b-c input-ownership and operating-point checks at two meshes,
with selected g4.d refusal tests. General-layout qualification and g4.e remain open.

## R30.g4.a completed: dimensioned residual audit

`stationary_receiver_residuals.py` separates rates, accelerations, cable-field
derivatives, current/bus derivatives, closure and locked-port slip into
explicitly dimensioned targets. These are declared development diagnostics,
not certified safety or control-performance tolerances. The helper summarizes
a supplied RHS; `run_stationary_receiver_audit.py` first validates fresh input
geometry/domains and then obtains that RHS from the actual coupled model.

`work/r30-stationary-residual-tests-v1` passes five tests, including derivative
partition oracles, moving-but-unaccelerated rejection, capacity/closure/slip,
negative physical heat, invalid data and nonzero heat/chemical drain. The
controlled partition fixtures are not physical equilibrium demonstrations.

The source-frozen actual-model audit `work/r30-stationary-residual-audit-v1`
completes on two unchanged inputs, but **neither meets all hold targets**:

| Input | Equipment translation acceleration maximum | Cable acceleration maximum | Other failed targets |
|---|---:|---:|---|
| Original reference | 0.00011394 m/s2 | 4.90500004 m/s2 | Cable-gradient derivative, 0.00037994 per s |
| Tilted compact-inertia input | 0.00091732 m/s2 | 4.90500004 m/s2 | Equipment/person rotation, payout/rotor acceleration, person translation, cable-gradient derivative |

The nominal reference's current derivative is zero and its bus derivative is
about 3.38e-12 V/s, but its modeled motor, ESC and battery heat rates are
618.746, 41.250 and 18.409 W, and chemical OCV rate is -0.0070353 V/s.
These are provisional circuit-model outputs, not measured heat or cell data.
They illustrate why zeroing every ODE derivative is the wrong hold criterion.

The boundary-cell residual must be understood before requesting an exact
stationary solve. Existing transient/replay comparisons remain transient
evidence; they are not retroactively declared equilibrium qualification.
The [independent boundary diagnosis](r30-hydrostatic-boundary-diagnosis.md)
now reproduces and explains the residual across five mesh sizes and two fluxes.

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
