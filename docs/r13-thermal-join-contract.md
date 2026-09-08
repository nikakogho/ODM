# R13 common-stage thermal join

The common-stage material solver now evolves motor/gear temperatures and
signed cooling alongside electrical, viscous and gearbox loss ledgers. These
are lumped provisional models, not measured component temperature fields.

The implemented bounded model is:

- Motor: `Cmotor * dTmotor/dt = Pmotor_loss - Hmotor * (Tmotor - Tambient)`.
- Gear: `Cgear * dTgear/dt = Pgear_loss - Hgear * (Tgear - Tambient)`.
- Signed cooling ledgers integrate the heat exchanged with the environment.
- A declared optional resistance/temperature coefficient can couple motor
  temperature back into winding resistance, with resistance required positive.

The resistance measurement-reference temperature must be a separate parameter
from ambient temperature. Changing the environment must change cooling, not
silently reinterpret the same hardware resistance measurement. The first
implementation used ambient as that reference. The corrected model has a
separate `motor_resistance_reference_temperature` (default 25 C), and the
ambient-independence test checks equal resistance but different cooling.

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

## Evidence and limits

The first implementation passed 1,024 full regression tests (exact IDs,
unchanged manifest) in `simulation/results/r13d-material-thermal/full-verification`.
Its four-run campaign passed all seven gates with ambient/reference both 25 C;
that evidence is retained without overwriting it. The reference-temperature
correction passed 15 focused tests, including frozen pre-thermal trace equality,
thermal partitions, refinement and exact restart, in `reference-verification`.
The corrected campaign is saved separately in `reference-campaign`.

Both campaigns cover only 0.1 ms, initial motor/gear temperatures 80/50 C and
10/15 C, timesteps 2 and 1 microseconds. They check the join and accounting,
not useful-duration heating. Motor resistance coefficient 0.004/K, capacities
and cooling conductances are provisional. Battery, ESC and dump temperatures,
thermal supervision/damage, and long-duration qualification remain open.
