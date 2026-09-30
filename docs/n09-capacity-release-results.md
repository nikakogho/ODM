# N09 actual routed brake release and recapture

The supported EA=810 kN disturbance now continues through its actual brake
capacity event, rather than stopping the experiment there or increasing the
145 N m rating. This is a simulation-only result for the provisional route.

## Completed development suffix

`work/n09-capacity-continuation-v1/summary.json` starts from the exact saved
state at 0.346275229819639 s. The physical model and equations match the
retained prefix. The changed event adapter and driver have explicit source
provenance; this is not a claim of identical whole-program source history.

- The outgoing mode is selected by the existing Coulomb complementarity
  calculation after independently checking that the incoming held reaction
  really is at capacity. An arbitrary state cannot request this override.
- No time, position, velocity, material or electrical-state jump is inserted.
  No increased brake rating or constraint substitutes for the brake.
- The brake slips until 0.372343293053323 s, then selects holding again.
- Material payout during the suffix is **1.26350 mm**. Brake heat increases
  by **4.02579 J**. Slip lasts **26.0681 ms**.
- The suffix completes to 0.4 s. Its maximum sampled accounted-energy error
  is 2.36e-8 J against the unchanged 0.000860105 J whole-case gate. Independent
  heat quadrature also passes at each interval.
- Wall time is 236.71 s, including 100.63 s warmup. Sources remain unchanged.

This does not yet establish temporal or spatial convergence of the complete
810 kN case. Nor does a brief successful recapture establish brake thermal
duty, wear, an independently rated holding system, or safe human suspension.
The supports remain visible model boundaries; this is not free-wearable motion.

## Qualification in progress

`work/n09_capacity_campaign.py` repeats the whole 0.4 s disturbance from the
same original, already-impulsed initial state at 1e-6 and 1e-7 tolerances.
It uses the parity-checked exact held response only while material is held;
slipping material retains the full moving equations. This is one physical
runtime, not a different cable law. Every accepted boundary is saved.

The protocol retains the existing body/endpoint/material/guide/load-vector
gates, 0.1 ms event agreement, independent heat audit and whole-case energy
gate. Common-clock observations come from solver dense states. The reviewed
budgets are 600 s per case, 120 s per interval and 1800 s for the complete
campaign, including warmup and postprocessing. A timeout remains a failure.

The 250 kN stronger-disturbance slack/re-tension failure is **unchanged and
open**. Solving a different capacity-release case does not close it.

Focused regression `work/n09-capacity-release-regression-v2` passes all 20
selected tests in 113.07 s with unchanged sources. It covers capacity-root
guards, no-hop state continuity, rejected deficient comparisons, the existing
zero-slip join, supported-equilibrium/explicit-reference checks, and independent
heat quadrature. This is not a full-suite or physical-validation claim.
