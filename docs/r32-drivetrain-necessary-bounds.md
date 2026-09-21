# R32 enabling screen: necessary drivetrain bounds

This is an algebraic feasibility screen, not the complete design optimization
or a hardware approval. It retains 120 kg person mass and varies carried mass,
radius, acceleration, speed and assumed gearbox efficiency. The 216 input
combinations each evaluate five ratios, including infeasible results.

21 September clarification: this retained screen uses its own stated 0.16 ohm
assumption. The active rotating circuit uses 0.15 ohm; neither is a verified
conversion of the manufacturer's phase resistance. See the
[motor-convention audit](r07-motor-convention-audit.md). The
[brake catalogue audit](r31-brake-catalogue-audit.md) also rejects specific
brake/gearbox combinations under the assumed 40 kg equipment allowance.
Passing the equations below does not mean a complete parts list fits that mass.

The motor manufacturer currently lists 100 A maximum current, 4–14S for the
140 KV family, and a short-time torque limit. Those are not interchangeable
with a continuous thermal rating or a confirmed inverter phase-current
convention. Rechecked 16 September 2026 on the
[Flipsky product page](https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w).

For a single loaded line, the necessary quasistatic equations are

    F = (person_mass + carried_mass) (gravity + acceleration)
    output_torque = F radius
    current = output_torque / (efficiency ratio torque_constant)
    motor_speed = ratio line_speed / radius
    required_voltage = resistance current + torque_constant motor_speed.

The torque constant conversion from KV assumes the model's matched current
and back-EMF convention. It requires measurement/definition correspondence
before comparison with the purchased controller. Resistance 0.16 ohm and
efficiencies 0.75/0.85/0.95 are **assumptions**, not catalogue measurements.

## Concrete consequence

For 120+40 kg, 70 mm radius, 1 m/s speed and 1 m/s2 upward acceleration,
85% transmission efficiency, 42 V bus and 100 A limit, the necessary ratio
interval is approximately **20.88–32.58**. A 25:1 example requires 121.07 Nm
output torque, 83.53 A, 3410 rpm and 37.73 V. Under the assumed resistance it
also dissipates **1.12 kW** resistively, plus about 305 W transmission loss.
It is not a demonstrated continuous-duty or wearable design.

The earlier 16:1 reference with similar radius is outside these necessary
bounds. Its successful 120 A-clamped simulation must not be interpreted as
qualification of the bought motor. More reduction, smaller traction radius,
different duty/speed, revised measured losses or explicitly verified load
sharing are design variables; two lines cannot be assumed to share equally
in a one-line fault. Brake holding can avoid continuous powered-hold loss but
does not remove heating during motion or its capacity/transition requirements.

Four tests pass, including power balance and 6,000 direct ratio evaluations
against the independently derived quadratic voltage interval. Evidence:
`work/r32-drivetrain-bounds-v1/summary.json`. Passing these necessary bounds
does not assess inductive transients, cooling, battery sag dynamics, gearbox
shock/fatigue/backlash, guide traction, packaging, cost or rated brake behavior.

No gearbox is selected or approved by this screen. Catalogue search found
candidate planetary families, but direct retrieval of the relevant detailed
catalogues timed out; exact ratio-dependent ratings, mass, drawings and price
are therefore not claimed verified here. No vendor was contacted.
