# N10E.1a pressure-resolved numerical derivative

The physical model remains the same ideal-gas / isentropic-nozzle reference.
The failed compiled service tail had 0.000901 Pa chamber-to-ambient pressure
difference, but its internal-energy and piston-position perturbations sampled
substantially different flow regimes. Repeated Newton/Jacobian work, not ledger
quadrature, dominated runtime. This checkpoint tests that specific explanation.

The shared centered derivative can now accept explicit absolute column steps.
For an active flow branch, pneumatic internal-energy and piston-position
perturbations are capped to produce approximately 1% of the nearest relevant
pressure difference. Reservoir/chamber supply equality and either direction of
chamber/ambient venting are considered. Inactive paths do not impose a cap.
Unrelated columns retain the previous physical-unit steps. Within 1e-6 Pa of
equality, keep the original symmetric numerical secant: the ideal law has no
finite derivative there, and round-off must not select an artificial one-sided
branch. Away from that region, a 32-ulp-scale state floor keeps the reduced
perturbations representable. Neither rule is a physical flow cutoff/deadband.
At the ideal law's nonsmooth boundary this remains a finite-difference
approximation, not a claim of an exact analytic Jacobian.

No pressure, mass, force, energy, flow area or integration/acceptance threshold
is changed. The old derivative result remains in its original failed trace.

## Declared bounded checks

- Low-pressure vent mass-rate derivative versus an independently derived
  small-pressure-drop limit at 0.001, 0.01 and 0.1 Pa: relative error below
  0.001. Verify that the old broad derivative actually fails this comparison.
- Inactive-flow and invalid-step cases; retain the pad-contact derivative
  and actual pressure/capacity/valve conservation regression checks.
- Fresh experiment at the saved 2.63 s physical holding state: same plant and
  state, 2 ms horizon, old derivative at 1e-7 and new derivative at 1e-7/1e-8.
  Keep the original source-bound restart untouched. Hash the input artifact
  and label this a fresh numerical experiment, not a validated cross-source
  restart. Report compilation separately and retain every failure.
- Compare accepted endpoints: q below 1e-8, v below 1e-6, circuit, pneumatic
  state and thermal-store absolute component differences below 1e-7 in their
  existing SI layout. Retain actual errors rather than merely a pass flag.
  Existing independent heat, thermal, pneumatic-mass and energy checks remain.

A faster isolated tail is not a long-hold or full service-mission pass. The
corrected controller and full retrieve/descend temporal campaigns must follow.

## Retained failed development variants

The first adaptive rule resolved the saved tail, reducing 135 Jacobians to
one with mechanically matching endpoints. However,
`work/n10-pressure-derivative-tests-v1` failed one of 38 checks: the exactly
pressure-balanced worn-brake motion exhausted its interval budget. It treated
floating-point equilibrium noise as a one-sided branch of the nonsmooth law.
Increasing a finite-difference pressure floor did not repair that (a focused
five-test run retained one timeout at internal 0.140 ms). The accepted candidate
instead preserves the old symmetric secant only at the equality boundary.
The physical state/flow and conservation thresholds are unchanged.

## Accepted scoped checkpoint

`work/n10-pressure-derivative-tests-v2`: 38 selected checks pass, no failures,
errors or skips, sources unchanged, 77.843 s. Derivative limiting checks cover
both inflow and outflow pressure signs; the pressure-balanced worn-brake case
also passes.

`work/n10-pressure-tail-v2`: after separately priming compilation, the same
2 ms saved-state experiment takes 0.155 s with the new derivative versus
15.855 s with the old derivative, at the same 1e-7 integration tolerance.
The refined new run takes 0.141 s. New runs use 1 Jacobian / 171 total calls;
the old run uses 135 Jacobians / 18,589 calls. Both endpoint comparisons pass:
maximum mechanical velocity difference versus the old result is 1.895e-15,
and maximum pneumatic-state component difference is 1.090e-8 in the declared
SI layout. The new normal/refined pneumatic difference is 4.861e-12.
This is about 102 times faster **for this tail interval**, not a whole-mission
speed claim. Source hashes and the original physical seed are retained.
