# N10E low-flow physical-model review

The ideal nozzle reference is retained. Its stable arithmetic fixes one
defect, but repeated tiny-pressure Newton/quadrature work does not establish
real-valve fidelity. The smaller equality-window candidate completes a 10 ms
probe, then fails independent heat quadrature during the longer hold tail.
It is not adopted as a complete repair.

## Explicit alternative, not a numerical deadband

At low Reynolds number and small pressure drop, a no-slip circular pore has
viscous resistance. The proposed local limiting model is

`R_volume = 3 mu / r^3 + 8 mu L / (pi r^4)`

and `mass_flow = rho_up * deltaP / R_volume` in the creeping limit. The first
term is the access resistance, the second is the finite cylindrical passage.
[Dagan, Weinbaum and Pfeffer (1982)](https://doi.org/10.1017/S0022112082000883)
derive creeping flow through finite-length pores and assess the approximate
sum. This is a low-Reynolds-number result, not a full valve/nozzle model.
The primary abstract and indexed equation text were consulted on 30 September
2026; no full selected-valve geometry or calibration is available.

For the wider reference envelope, retain the existing compressible inviscid
mass flow `m0` and explicitly interpolate by adding pressure losses:

`deltaP = (R_volume / rho_up) * m + deltaP * (m / m0)^2`.

Solve its positive root with a cancellation-free expression. This composite
has the viscous linear limit, the zero-viscosity original limit, nonnegative
flow, and no arbitrary pressure cutoff. It is an engineering interpolation;
it is **not** an exact compressible/transitional CFD solution or measured
discharge curve. Sensitivity around the transition remains required.

## Provisional inputs and ownership

Initial sensitivity coordinates: air viscosity 1.85e-5 Pa s, passage length
1 mm and discharge coefficient 0.7. These are explicit assumed inputs,
not measured dimensions or selected-product specifications. Effective area
continues to include discharge coefficient; round-pore radius is inferred
from `A_effective / (Cd*pi)`. Valve fraction changes that round equivalent
opening, not a claimed real spool/slot geometry.

Identical caliper branches stay parallel: multiply path count and total area,
not the diameter of one fictitiously enlarged passage. One shared reservoir
is unchanged. Use upstream density only as a low-drop approximation; the
composite's high-pressure accuracy must be bounded separately.

The existing control-volume enthalpy, mass, pressure work and thermal ledgers
remain owned as before. There is no extra duplicated heat term for a massless
restriction: it exchanges no external shaft work/heat, and the mass flow
already carries upstream enthalpy. The changed mass flow changes the gas
evolution; old pressure histories cannot qualify this model.

## Required evidence before adoption

1. Analytical creeping, zero-viscosity and parallel-scaling limits; monotonic
   positive flow and pressure-loss closure over decades of pressure drop.
2. Component mass/energy/refinement and equilibrium cases with the new option.
3. Fresh physical-seed long-tail experiment at normal/refined tolerances,
   explicitly not a source-compatible continuation of the old mission.
4. Fresh retrieve/descend missions from initial state, including release/stop
   timing comparisons and cumulative energy checks.
5. Viscosity/length/Cd sensitivity before endurance qualification; identify
   outputs that depend on unavailable valve geometry rather than fitting it
   to make a trajectory pass.

No change to position, speed, current, energy or numerical-convergence gates.
Keep all ideal-nozzle failures, and distinguish implementation verification
from the still-provisional physical restriction law.

## Optional runtime implementation checkpoint

The shared pneumatic parameters now expose `flow_viscosity_Pa_s` (default
zero preserves the ideal law), `restriction_length_m`, `discharge_coefficient`
and `parallel_flow_paths`. They survive strict configuration/restart mapping.
The service fixture explicitly opts into the provisional viscosity. Existing
ideal-law fixtures do not silently change their physical flow law.

`work/n10-viscous-join-tests-v1`: 33 selected checks pass, 45.794 s wall,
unchanged sources. Includes release/return, mass/energy, refinement, common
runtime motion and strict restart tests. The normal new-law seeded hold reaches
5 s in 346.524 s; its paired refined run is still pending at this checkpoint.

The additional near-closed-area stress test retains 11 failing subcases in
one test method (`work/n10-restriction-closure-tests-v1`). Direct inverse
powers of a vanishing effective radius underflow/overflow. This is an
arithmetic defect, not a reason to impose an arbitrary minimum opening.
It must be repaired before a full service/endurance acceptance.

The 27-case sensitivity attempt reached its calculation endpoints but failed
JSON serialization; it is unsealed and retained separately. Native-scalar
conversion and per-case saves are now tested. Rerun after closing-area repair;
do not treat printed pass flags as a substitute for missing state artifacts.

The paired `work/n10-viscous-tail-v1` experiment now passes through 5 s:
normal 346.524 s wall, refined 380.867 s. Final maximum coordinate difference
is 1.063e-9 in the declared coordinate layout, velocity difference 8.101e-9,
circuit difference 2.584e-10, gas-state difference 7.957e-10, and thermal-store
difference 1.095e-10. Both retain the cumulative energy gate. These are two
new-model seeded holding runs, not complete service missions or an old-model
restart. Closing-area arithmetic repair and fresh full runs remain required.

The closing-area defect is repaired using the algebraically equivalent
conductance form and a rescaled quadratic root. There is no finite minimum
opening/flow parameter; only unavoidable IEEE underflow to zero remains.
Independent Decimal creeping-limit checks cover effective areas down to the
smallest positive floating-point value, including representable subnormal
flows. `work/n10-guarded-viscous-tests-v1`: 42 selected checks pass, 54.989 s,
zero failures/errors/skips and unchanged sources. The new full mission pairs
and corrected sensitivity export are running at this checkpoint.

The corrected `work/n10-restriction-sensitivity-v2` campaign is sealed:
27 cases pass, sources unchanged, 238.215 s wall. Release clearance ranges
from 56.30495 to 56.36452 ms and return/holding threshold from 104.70917 to
104.96599 ms. Maximum gas energy discrepancy is 6.390e-9 J and mass discrepancy
5.552e-17 kg. The slowest threshold case's refined timing differs by less than
6.852e-13 s. Only that case is refined, not all 27. The fixed-50-V component
screen does not qualify the actual shared battery or payload mission.
