# R31 market screen — 16 September 2026

These are candidate bounds, not selected parts, quotations or application
approval. No seller was contacted. The bought Flipsky motor remains fixed;
its precise shaft variant still needs identification. The current numerical
150 N m clutch capacity is an assumption, not a purchased component rating.

## Concrete market anchors

| Item | Published information | Consequence for this design |
| --- | --- | --- |
| Ningbo Mito PLF80/90, two-stage 25:1 | 142 N m rated output; 4.5 kg | A 150 N m limiter does not by itself protect a 142 N m continuous rating. Peak duty needs separate qualification. |
| Ningbo Mito PLF120, two-stage 25:1 | 280 N m rated output; 8.8 kg | More torque headroom, but two units consume 17.6 kg of the carried-mass budget. |

These values come from the supplier's [PLF performance table](https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html).
Its inertia units are printed as kg/cm², which are not rotational-inertia
units; do not silently reinterpret them. Input-speed, continuous thermal duty,
exact variant drawings and price remain unresolved. The company describes
sales/customization; this is not verification of a particular factory.

DFRobot lists [TL350-2 / FIT0589](https://www.dfrobot.com/product-1771.html)
at USD 129, 34–149 N m, 2.48 kg, with a 22.23 mm bore and 4.78 mm keyway.
It is an adjustable spring-loaded friction limiter that re-engages after
overload, not a remotely commanded disconnect. The listed speed value lacks
an explicit unit. Continuous-slip energy and temperature limits are absent.
Do not round its 149 N m upper limit into a verified 150 N m rating. Price
excludes unverified shipping, taxes, adapters and tooling.

This distinction is substantive: [Mach III's NEMA-frame friction limiters](https://www.machiii.com/products/nema-frame-mechanical-friction-torque-limiter/)
are described for momentary overload protection, not continuous slip or tension
control. A torque setting alone therefore cannot justify a lowering/braking
thermal duty. That restriction concerns these products, not every friction
device.

[Mayr ROBA-stop M](https://www.mayr.com/en/products/safety-brakes/industrial-brakes/roba-stop-m~55)
explicitly separates dynamic-braking and holding variants. The holding table
includes size 100 at 180 N m, 206 mm outer diameter, and 24–45 mm hub bore;
the dynamic table includes size 150 at 150 N m nominal. These are different
configurations, not interchangeable ratings. Mass, price, switching delay,
coil power and permitted energy for an exact configuration remain open. The
family establishes that spring-applied brakes in this torque range exist;
it does not establish a cheap, compact approved assembly for this project.

## Design decisions this changes

1. Keep limiter, commanded disconnect and independent holding brake as distinct
   functions. A passive limiter cannot substitute for launch payout release.
2. Keep the brake connected to the drum regardless of the drive-clutch state.
   A motor-side brake alone is not independent of the gearbox/disconnect.
3. Compare one-line-loss load capacity explicitly. Nominal two-line load sharing
   does not imply that each half-sized gearbox can hold the entire load.
4. Optimize drum radius, ratio, torque setting and mass together. A smaller
   radius reduces required torque but changes speed, storage and bend demands.
5. Include actual candidate mass, mounting/bearings, batteries and guards in
   the carried-mass total; 40 kg is a scenario input, not a completed bill of
   materials. Two PLF120 units plus two listed limiters alone total 22.56 kg.
6. Require maximum transmitted torque including setting tolerance to fit the
   declared gearbox duty. Do not compare only nominal settings. Include the
   lowest hot/worn friction setting when checking load-holding capacity.

## Next computer-completable checks

Create a necessary-condition screen over mass, drum radius, gear ratio,
acceleration, efficiency and limiter tolerance; report rejected combinations
as well as feasible envelopes. Keep missing ratings as unresolved rather than
assigning zero cost/inertia/latency. Then use retained candidates in the full
motion/stop and fault campaigns. Machining an adapter is plausible in principle
but does not qualify shaft strength, bearings or brake friction surfaces.

R31 remains open. These sources narrow the design space without pretending
that supplier confirmation or physical validation has happened.
