# Alternative drive architecture: open comparison, not a selection

The capstan/controlled-tail/launch-clutch candidate is unbought. It may be
replaced if a simpler architecture meets the actual deployment and supported
motion requirements. Solver difficulty alone is not a reason to call another
design feasible or to omit necessary physics.

One candidate for a later quantitative comparison is a directly driven winding
drum with a prepared flaked launch buffer between its wound inventory and the
projectile. The drum can remain locked during deployment until that buffer is
exhausted. This could remove the rapidly disengaging launch clutch and the
separate capstan-tail traction mechanism, but it does not remove:

- variable radius/inertia, level winding, termination loads and finite capacity;
- an independent, appropriately located load-holding and stopping path;
- retrieval of unused slack before load transfer;
- motor/gear limits, regeneration, structural loads and body/harness dynamics;
- the need to prepare the buffer before another launch.

The slack delay is a material operational tradeoff. For example, an ideal
25 m flaked buffer with only 8 m deployed leaves 17 m to retrieve before the
rope becomes taut: at 0.5 m/s this alone takes 34 seconds, ignoring bends,
acceleration and sag. A range-matched smaller buffer could reduce this delay
but creates a buffer-exhaustion hazard and a preparation requirement. It is
not automatically equivalent to the current launch/retrieve workflow.

Market cross-check on 2026-09-09: Neugart's official PLE family page lists
two-stage 25:1 and 32:1 ratios. Its PLE 120 two-stage continuous input-speed
range is 2,100–3,500 rpm; the much higher mechanical maximum is not a continuous
operating rating. A design cannot pair a family torque maximum with a different
ratio's speed limit. Exact order-point data and duty-cycle evaluation remain
necessary. The family data are an existence/constraint reference, not evidence
of low price, suitability for lifting, or a selected supplier.

Source: [Neugart PLE official technical data](https://www.neugart.com/en-us/gearboxes/economy-gearboxes/ple).

No architecture has been changed by this note. R13's existing integration gate
remains open; any replacement must explicitly update the owned rotor/topology
contract and pass its own fault, energy, restart and supported-motion checks.
