# R13.d — partial stick/slip and evolving event reference

This reference now evolves the closed storage/rope/carrier system through
partial slip and a finite-brake rotor stop. It is not yet the articulated
supported-body/electrical runtime, and R13 remains open.

## Force and event checks

The Coulomb force kernel solves acceleration-dependent normal reactions and
static/kinetic limits simultaneously. Dependent contact rows may redistribute
forces; a failed minimum-norm distribution is not incorrectly treated as
physical infeasibility. A finite brake is another dry contact, not an infinite
kinematic lock. Open and insufficient-brake cases behave differently.

One hundred fifty randomized comparisons recover the earlier independent
three-rotor force solver. Another 150 frozen-geometry event cases check energy
and continued/restarted flow. An analytic acceleration-dependent-pressure
case stops at its known time. Frozen geometry is only an event-solver reference,
not a substitute for the evolving model.

The evolving RK4 reference brackets contact zero crossings and capacity changes,
projects only resolved velocity constraints, and records projection work in a
separate numerical ledger. Small work caused by static-constraint drift is
also separate from physical friction heat. Changing a brake command reselects
the physical mode at the interval boundary. A test initially failed because
it applied Python `abs` to a tuple; correcting that test expression confirmed
that the holding kernel itself had passed.

## Saved campaign

The 0.4 ms manufactured stop case uses a provisional 1e-4 kg m2 traction rotor,
initial speed 2 rad/s and a 1 N m brake. All eleven declared gates pass at
20, 10 and 5 microsecond timesteps. Five mode events occur: rope contact points
reverse slip, then the brake sticks at about **0.19215 ms**. The rotor stops,
but **rope slip continues in this case**; this is not a claim of complete
rope/body arrest or a successful person-support scenario.

Source/configuration/NumPy/SciPy-bound JSON restarts include material state,
mode history and every ledger. Restarting halfway reproduces the final state
exactly for all three timesteps. Event brackets are under 1.01e-10 s.
Energy residuals stay below 1.7e-15 J, momentum errors below 4.1e-12,
projection work below 4.5e-17 J and position-constraint gaps below 2.8e-16 m.

The velocity differences are 1.02e-14 then 2.43e-8 in generalized coordinates.
The latter passes the declared 1e-7 absolute budget, **not an observed monotone
convergence order**. Event-time tolerance refinement remains a useful follow-up
before broader integration. These soft-cable, short-reference results do not
qualify physical peak loads or any hardware rating.

Forty-nine focused dependency tests pass with unchanged sources. The most
recent full regression before this extension was 931 tests; it is not being
relabeled as a full run of the newly added hybrid tests.

Evidence: `simulation/results/r13d-hybrid/summary.json`, `partial.json` and
`verification/`. The saved-state plot distinguishes rotor motion from the
separate rope-contact modes.

![Saved hybrid event history](../simulation/results/r13d-hybrid/hybrid-events.png)

Still required: event-time refinement and broader transitions, finite storage
end events, distributed free-span refinement, unrestricted orientation in the
production body representation, and the actual drive/body/supported-runtime
join. The current rotation-vector reference rejects its chart limit rather
than pretending that it covers unrestricted rotation.
# Independent event-time refinement

The subsequent campaign holds the mechanical step at 5 us and tightens event
localization from 1e-10 to 1e-11 to 1e-12 s. All eight gates pass, including
unchanged sources, exact mid-run restart and stable event sequence. Successive
final velocity differences fall from 2.295e-8 to 4.086e-9. This resolves the
previous nonmonotone timestep-only result by testing the independent event
error budget rather than loosening the state tolerance.

Zero-crossing checks now use a machine-scale dot-product bound, not a physical
1e-10 speed deadband. Restart validation also rejects event brackets that extend
beyond the returned state time. Evidence:
`simulation/results/r13d-hybrid-event-refinement/summary.json`.
This still demonstrates rotor arrest with continuing rope slip, not person support.
