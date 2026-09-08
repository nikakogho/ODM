# R13 thermal join still required

Current accumulated loss ledgers track electrical, viscous and gearbox heat.
They do not yet evolve motor/gear temperature or cooling in the common-stage
material solver. The earlier drive component has lumped thermal parameters,
which must not be mistaken for enabled feedback in this newer joined path.

The intended bounded model is:

- Motor: `Cmotor * dTmotor/dt = Pmotor_loss - Hmotor * (Tmotor - Tambient)`.
- Gear: `Cgear * dTgear/dt = Pgear_loss - Hgear * (Tgear - Tambient)`.
- Signed cooling ledgers integrate the heat exchanged with the environment.
- A declared optional resistance/temperature coefficient can couple motor
  temperature back into winding resistance, with resistance required positive.

All temperatures and cooling states must be evaluated on the same integration
stages as current, gear motion and the body/material state. Cumulative dissipated
heat must not be added a second time as thermal stored energy: verify
`C*T + Qcooling - Qdissipated` is constant in each lumped thermal branch.

With resistance feedback disabled, the existing mechanical/electrical trace
must remain equivalent. Tests should cover hot/cold initial temperatures,
environmental heating (negative signed cooling), zero conductance, energy
partition, timestep refinement and exact restart. The cooling coefficients,
capacities and temperature coefficient remain explicit provisional parameters.

Temperature reporting is not an implicit shutdown/controller model. Actual
current limiting, thermal supervision and hardware failure behavior need their
own stated control/fault laws; arbitrary zeroing of current at a temperature
threshold is not an acceptable substitute.
