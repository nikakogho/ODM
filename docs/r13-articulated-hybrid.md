# R13.d — evolving common articulated/material system

The new state owns the distributed material coordinates, upper-body quaternion,
lower-body position/quaternion/velocities, additional rotor angles/speeds,
contact modes, event history and every work/heat ledger. One RK stage evaluates
all body, material, storage and contact forces together. There is no body step
followed by a rope correction using outdated guide pressure.

Friction modes remain fixed within a trial interval. Zero-slip and capacity
transitions bracket that interval, project only resolved velocity constraints,
and reselect a physically admissible mode. Projection work and static/resolved-
zero contact roundoff work are numerical ledgers, not physical friction heat.
Joint damping has its own physical heat ledger.

Snapshots include the entire state and bind the physical configuration and
source dependencies. They preserve lower-body and additional-rotor state as
well as material state; restoring only the rope would not be a restart of this
system. Input callbacks may supply stage forces/torques, not hidden state or
changing inertia.

The first tests pass shared evolution, energy accounting, exact full-state
JSON restart/continuation, projection accounting, tamper rejection and timestep
guards. All **35 focused dependency/reporting tests** pass with unchanged
sources (11.90 seconds). Both 0.3 ms evolving runs complete and pass all twelve
report gates. They reproduce full-state restart exactly, agree on the six mode
transitions, and localize all event brackets below 1.01e-12 s. Maximum final
state difference between 10 and 5 us steps is 3.15e-10.

The rotor stops near 0.192102 ms. Another rope contact reverses slip afterward;
the rope has not been artificially locked to the stopped rotor. Energy
discrepancy is at most 1.61e-15 J. The body joint remains connected throughout.
Runs including restart replay took 250.2 and 289.6 seconds.

The completed raw runs survived a NumPy-Boolean summary serialization error.
A shared strict numerical JSON exporter now has explicit regression tests,
including rejection of NaN/infinity and unsupported values. A separately hashed
finalizer recovered the report without rerunning or replacing the raw data,
retained the original runner hash, and checked fixture inputs against the prior
full-regression manifest. Evidence: `simulation/results/r13d-articulated-hybrid/`.

![Saved common-state diagnostics](../simulation/results/r13d-articulated-hybrid/articulated-hybrid.png)

## Configuration correction found during campaign setup

The historical Stage 8 scenario record rejected zero gravity as part of its
scenario-specific input restrictions. The new force kernel now has an explicit
validated body-parameter record containing only the parameters it actually uses.
Zero gravity is allowed for conservation benchmarks; positive body masses and
inertias are still enforced. This removes a historical scenario-loader constraint,
not gravity from the actual supported design case.

This is not yet the electrical/gear/clutch/limiter connection, full multi-turn
geometry, finite end behavior or forward-wall supported-runtime seal. R13
remains open and R14–R33 remain pending.
