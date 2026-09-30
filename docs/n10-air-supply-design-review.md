# Finite release-air design review

The three successful PI-controlled cycles are conditional numerical results,
not evidence that the catalogue calipers fully release. The actual sampled
chamber gauge-pressure minima are 535.47, 496.68 and 466.49 kPa; all 241
motion/settling samples in each cycle are below the stated 586.05 kPa release
pressure. The assumed spring model predicts clearance, which does not replace
the manufacturer's condition. The audit is in
`work/n10-release-pressure-audit-v1`; no historical numerical pass is erased.

## Public component evidence and ambiguity

The [PFS47 drawing](https://cdn.wcbranham.com/files/PFS47_Series_DimPrint021709.pdf)
was rendered and visually reviewed. It states 85 psi release, 100 psi maximum,
and 10 cubic inches of air to retract. The latter's reference pressure is not
specified. It also restricts the caliper to emergency stopping and holding.
No routine friction-descent duty or arbitrary higher chamber pressure is allowed.

A [Festo LR-1/4-D-MINI regulator](https://ftp.festo.com/public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_GB/159625.pdf)
is a plausible public comparator: 16 bar maximum input, 0.5--12 bar regulated
range, 0.2 bar maximum hysteresis and 350 g mass. The downloaded first page was
visually checked. Its nominal flow listing is not a guaranteed transient
response, droop or fault-protection specification. It is not selected/purchased.

The [CRVZS reservoir family](https://www.festo.com/media/catalog/202729_documentation.pdf)
lists 16 bar operation and discrete reservoir sizes/masses. Primary web PDF
text was available; direct downloads were denied. This source limitation is
retained in `simulation/configs/n10-air-supply-source-contract.json`; no local
family PDF or visual table verification is claimed.

## Reproducible bounded sizing

Command: `python -m scripts.n10_air_supply_sizing --output <fresh-folder>`.
Five independent/limiting tests pass in `work/n10-air-supply-sizing-tests-v1`.
The calculation uses 14 bar initial gauge, 7.35 bar minimum upstream gauge,
20% low reservoir volume, both isothermal and adiabatic rigid-tank blowdown,
and both free-air and pressurized-volume interpretations of the drawing.
These are screening assumptions, not a supplied design or charging procedure.

For four calipers, the larger consumption interpretation plus a 25% allowance
requires 6.278 litres of ambient-equivalent air per complete release:

| Reservoir | Tank + regulator + nominal air only | Adiabatic complete releases | Isothermal complete releases |
| --- | ---: | ---: | ---: |
| 2 L | 2.067 kg | 1 | 1 |
| 5 L | 4.020 kg | 3 | 4 |
| 10 L | 6.987 kg | 6 | 8 |

Valves, relief protection, sensor, lines and mounting remain additional.
The existing 1 kg supply allocation is therefore not established for repeated
dual-drive use. A 25% allowance does not certify leakage or replace explicit
hose consumption. Two-caliper one-line cases and the smaller interpretation
are also retained in the 28-row report `work/n10-air-supply-sizing-v1`.

An assumed 6.35 bar setpoint, 0.2 bar hysteresis and a further 0.2 bar
droop/creep allocation gives 5.95--6.75 bar gauge: inside the stated release
and maximum bounds. Only hysteresis is catalogue-supported. Regulator
fail-open can exceed the caliper maximum; ordinary regulation is not relief
protection. The pressure margins, dynamics and shared consumption must be
tested before replacing the old supply in a physical mission.

## Decision and next bounded work

Do not extend the old supply into a hardware-meaningful endurance claim.
Finish the controller's declared loss/direction checks as numerical checks.
Compare finite regulated supply against an electrically released holding-brake
alternative before committing to a heavy air package. Do not silently swap
actuators into old passing histories. No cheapness or manufactured-BOM pass.
For the regulated candidate, own one upstream reservoir, one downstream
manifold, independent chambers and finite regulator/valve response; retain
mass/enthalpy and fail-open/exhaust-blocked/low-supply outcomes. The moving
housing proof is separate from this supported supply reference.
