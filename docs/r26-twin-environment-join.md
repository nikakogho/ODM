# R26 twin environmental load join

`scripts/twin_environment.py` assembles two explicitly owned line environments
onto the same twin generalized coordinates. Line springs must identify their
own hook. Common person/carrier/world springs are a separate collection applied
once; placing a common spring in a line collection is rejected. Matching local
mechanical specifications are required, including each outlet and the assembly
mass fractions. Fractions remain an assembly device, not two physical people.

`scripts/two_drive_circuit.py` now includes those forces at every shared-current
RK stage, environmental potential in the accounted energy, and an independent
nonnegative environmental heat ledger. The existing 16 electrical states retain
their meaning. Disabled environment behavior is checked for exact parity.

Four new focused tests cover ownership/invalid states, independent potential
gradients and once-only common loads, asymmetric actual-current energy/momenta
and timestep refinement, and external world-force/moment reactions. The existing
six shared-circuit and three static-port tests also pass. The source-frozen full
experimental regression passes **214 tests** with no failures, errors, skips or
expected failures in 104.33 s (`work/r26-twin-environment-regression-v1`).

Scope: rigid independent person, one shared battery, two actual currents,
editable line loads and common springs, existing exact static ports. This does
not yet add dual dynamic slip/capture, inter-line contact, articulated twin-body
coupling, or a full launch/retrieve/stop campaign. No R26 completion claim.
