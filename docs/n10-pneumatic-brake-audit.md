# N10D.2: selected brake reality check — 2026-09-30

The current provisional package inventories two PFS47-class calipers per drive,
two drives, and a 1 kg unspecified release-supply allocation. These are not
electromagnetic brakes. No pressure/valve/reservoir history currently exists in
the common runtime. The capacity input alone cannot represent that hardware.

## Public-source boundary

The [manufacturer series page](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series)
identifies spring application and pneumatic release, with 85 psi release
pressure. Its current indexed listing shows $677.28 for 4004-0222, not a firm
quote or verified local availability. Four at that listing would be $2,709.12
before associated parts, shipping and tax; the package has no cheapness pass.

The [manufacturer drawing](https://cdn.wcbranham.com/files/PFS47_Series_DimPrint021709.pdf)
lists 100 psi maximum, a 4.625-inch piston and 10 cubic inches of air volume to
retract. The reference condition of that volume is not established here; it
must not silently become geometric swept volume or free-air consumption.
The existing source-hashed catalogue JSON already contains its wear/force table.

The [manufacturer FAQ](https://blog.wcbranham.com/pneumatic-spring-applied-brakes-faq-fail-safe-stopping-and-holding)
limits the intended duty to intermittent emergency stops and holding, not
continuous/cyclic braking. It describes air release against the spring stack.
Its generic pressure statements are not wholly consistent; use the specific
drawing's maximum in the provisional contract, not a higher generic range.

These were fresh web-index checks. The individual item URL failed to fetch;
no newly downloaded PDF, drawing verification or supplier confirmation is claimed.

## Consequences for the simulation

1. Historical synthetic brake-slip/thermal tests remain numerical witnesses,
   not evidence that PFS47 is suitable as a continuous service brake.
2. Correct the provisional control architecture: routine controlled descent
   and stopping use the motor/regen/dump path. Spring calipers hold after
   transfer and supply the separately assessed emergency stop. A separate
   service brake is an alternative if that electrical path cannot meet duty.
3. Do not infer immediate brake application from electrical power loss. The
   actual valve must vent the release chamber. Trapped pressure or a blocked
   exhaust can defeat that response and must be retained as fault cases.
4. A finite carried supply must lose mass/energy during releases. Chamber
   pressure, release travel, vent delay, residual drag and pressure-dependent
   pad contact must affect physical brake torque. Valve flow and line/dead
   volume are provisional inputs until specified; no arbitrary response-time
   ramp can receive hardware validation by itself.
5. Wear must change the actual force. Using the existing interpolated catalogue
   model, two calipers on the 0.2032 m disc with assumed friction 0.35 provide
   255.801 Nm at zero wear but 143.180 Nm at 4 mm total wear. Thus even the
   old 145 Nm scenario capacity cannot be treated as wear-independent.
6. Do not expand the 1 kg allocation into an unlimited external compressed-air
   source. Recompute inventory once reservoir, valves, regulator and lines are
   represented. No pressure-vessel fabrication instructions or purchase follows.

## Next bounded implementation

Start with a small, independently checked pneumatic/spring/pad model before
joining it to the already expensive cable system. Own reservoir and chamber
gas mass/internal energy, spring/piston/contact energy, flow enthalpy and heat.
Verify closed valves, free expansion/venting, pressure loss, blocked exhaust,
leakage, no tensile pad contact and exact limiting energy/mass balances.
Then connect its pad force to the existing friction/thermal ports and restart
all pneumatic/valve memory. Keep drawing-confirmed dimensions separate from
explicit sensitivity ranges. This is computable work, not a human-only blocker.
