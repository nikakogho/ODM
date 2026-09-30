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

## D.2a reference checkpoint

`scripts/n10_pneumatic.py` now implements that small fixed-housing reference.
It uses ideal-gas reservoir/chamber states and nozzle-equivalent flow based on
the [NASA compressible mass-flow formulation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate-equations/).
The effective area includes an assumed discharge coefficient; it is not a
measured valve characteristic. Finite piston inertia, preloaded linear spring,
unilateral compliant pad/stop contact and damping share an energy balance.
Exhaust mass/enthalpy, ambient pressure work and signed thermal exchange are
retained. Reservoir depletion is real, not an infinite pressure source.

Four focused tests pass in `work/n10-pneumatic-tests-v1` (6.219 s). The six-case
`work/n10-pneumatic-reference-v1` campaign completes in 43.103 s with unchanged
sources. All conservation gates pass; the largest sampled energy discrepancy
is below 1e-9 J. Full histories are losslessly stored in `histories.zip`; each
entry's SHA256 was checked against its original JSON before compression cleanup.

| After the release phase | Final pad force in this reference |
| --- | ---: |
| Power removed, exhaust available | 4591.4 N |
| Power removed, exhaust blocked | 0 N |
| Supply stuck open while exhaust opens | 145.2 N |
| Small reservoir, then vent | 4594.9 N |
| Low initial pressure, then vent | 4595.0 N |
| Supply open with larger leak | 2338.9 N |

These are **piston/pad forces, not drum torque or human loads**. Small-reservoir
and low-pressure release phases retain pad contact. Blocked exhaust and a
stuck supply have distinctly different outcomes, not a generic safe shutdown.
This reference predicts pad clearance below the catalogue's stated complete
release pressure: its assumed spring/dead-volume/travel inputs are consequently
not a calibrated PFS47 release model, and no manufacturer release guarantee is
inferred from the result.

Observed piston housing reactions reach approximately 50.6 N. A later freely
moving carrier join cannot simply add piston kinetic energy while leaving its
mass/reaction absent from the shared mechanics. The next supported-housing join
must enforce that boundary; N11/N13 must own or justify a bounded reduction of
the internal moving mass. Regulator/refill, valve delays/pilot power, the actual
release-supply mass/geometry and the common friction/thermal join remain open.

## D.2b supported common-runtime join

The optional `pneumatic` configuration now joins aggregate gas/piston states to
the electrical/mechanical RHS. Pad force sets actual brake torque through an
explicit friction coefficient and effective radius; thermal fade follows that
physical capacity. The old caller-specified torque must be `None` in this mode.
Valve commands are explicit, separate from motor isolation, and survive restart.
An aggregate of two identical calipers scales their chambers, moving parts and
parallel restrictions but retains one reservoir. It does not represent unequal
caliper faults or two independent pressure histories.

The moving-mass boundary is enforced: all six carrier/housing coordinates must
be fixed. Piston gravity is projected from the declared local axis and fixed
carrier orientation. Gas/piston energy enters accounting once. Three signed
pneumatic energy exports enter independent quadrature; exported mass is checked
separately and is never treated as joules. Internal piston damping/gas thermal
exchange remain in the pneumatic ledger; the nine thermal nodes own drivetrain
friction heating, not a newly claimed detailed caliper thermal network.

Initial focused checks cover pressure-derived holding versus released motion,
gravity/aggregate ownership, state mapping, source-bound restart and strict
rejection of unsupported free-housing use or phantom torque commands. Continuous
release/stop lifecycle, valve delays/pilot power, wear evolution and full-body
reaction coupling are still open. The stored figure
[`pressure-and-pad-force.png`](../work/n10-pneumatic-figure-v1/pressure-and-pad-force.png)
shows the original reference-v1 pressure/force traces, not this newer join.

Receipt: `work/n10-pneumatic-join-tests-v1`, 46 focused checks, no failures,
errors or skips, unchanged sources. This is a supported join checkpoint only.
