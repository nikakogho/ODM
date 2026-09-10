# Closed-material brake/capture scenario construction

Next implementation should build on `r14_closed_material_drive`, not recreate
the electrical or material dynamics in an independent trace.

- Add the independent output brake using the same coupled mobility as the
  clutch. Include static constrained reactions inside the RK stages; the
  split zero-speed brake operator alone cannot hold a continuously loaded
  output without numerical creep. The earlier fixed-fixture repair is the
  regression pattern.
- Add stage-dependent force callbacks and stage-integrated environment heat.
  A launcher acts with equal/opposite forces on hook and carrier. A receiver
  acts on the actual hook endpoint; ground/support acts on the actual carrier.
- Distinguish a compliant fixed test restraint from a person-lifting case.
  A freely translating 160 kg carrier cannot maintain a static 100 N horizontal
  line load without another force. Do not secretly pin it or reconstruct an
  equilibrium to make the old fixed-fixture target pass.
- For a gravity/ground case, initial support preload is an explicitly declared
  initial equilibrium, not a post-capture reset. Subsequent foot/support release
  is governed by contact forces. The 100 N proof phase is not enough to lift
  the 120 kg person plus equipment.
- A capture latch may be discretized at a bracketed crossing only if its pre/
  post potentials coincide at the crossing and refinement resolves its timing
  and peak force. No velocity reset or removal of stored rope energy.
- Current mechanical accounting subtracts externally supplied force work.
  When those supplied forces become internal launcher/receiver/support
  potentials, whole-world accounting must add that work back, include those
  potentials and their actual dissipations, and avoid counting either twice.
- Persist environment heat, capture event state/time, brake/clutch state,
  electrical latches, all cable nodes, carrier state and inventory together.
  Use an actual physical clock with adaptive substeps; no fake fixed timestep
  state conversion for switching.

After a fixed/compliant-fixture transfer regression, exercise a translating
gravity case, actual capture failure, weak brake, early disconnection and
finite inventory. Then extend the carrier to the existing articulated 3D body
and harness with shared rotational mass/momentum, as recorded separately.
