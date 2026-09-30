# N10 relief buffer: real design tradeoff, not a faster ideal valve

The 50 mL manifold with 16 mm2 / 5 ms relief fails the actual held-load
closed-inlet regulator fault. The finite gas-only volume screen retains that
failure and compares 100, 200 and 400 mL without changing valve dynamics.
All three larger volumes survive the declared 0.2 s healthy charge + 0.1 s
fault window; sampled peak pressures are respectively 679.064, 674.663 and
668.752 kPa gauge (limit 689.476 kPa). Eight runs, paired at 1e-7 / 1e-8,
pass the screen's outcome/time/energy/mass checks in 66.116 s with unchanged
sources. Receipt: `work/n10-relief-volume-screen-v1`.

This is a supported constant-bus gas reference. It is not yet full common-
runtime protection, full mission, pressure-vessel qualification, or a claim
that the larger volume cures stuck-closed relief. The 200 mL common-runtime
campaign tests nominal, slow, small and closed relief separately.

The shared-runtime campaign is now complete: eight runs in 455.394 s, with
unchanged sources and every paired endpoint/event/energy/mass check passing.
Only the nominal 200 mL / 16 mm2 / 5 ms case survives the full 100 ms fault
window. The 20 ms valve, 8 mm2 port and stuck-closed relief fail at 9.597,
12.567 and 8.563 ms after fault respectively. These are reproduced physical
rejections, not protected stops. Receipt: `work/n10-common-relief-200ml-v1`.
Five adversarial comparison tests also pass: changed gas mass, mode, pressure,
thermal store, relief opening and exported mass cannot be accepted by the
new paired comparison (`work/n10-common-relief-comparison-tests-v1`).

## Market feasibility and additional constraints

Primary Festo datasheets accessed 30 September 2026 provide concrete buffer
comparators: [CRVZS-0.1](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_GB/160233.pdf)
lists 0.1 L, 226 g and G1/8; [CRVZS-0.4](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_GB/160234.pdf)
lists 0.4 L, 543 g and G1/4. Both list up to 16 bar operating pressure and
-10 to +100 C medium/ambient temperature. These are catalogue data, not a
purchase recommendation or assembly validation. Two 0.1 L units would have
452 g catalogue mass before fittings; a single custom 0.2 L unit has no
verified mass/price here. The 0.4 L unit is an off-the-shelf comparator.

Do not add buffer volume for free: new vessel/fittings/supports, gas, COM and
inertia must enter the provisional inventory and geometry. The existing
manifold may overlap the allocated volume; distinguish replacement from
added capacity. A remote reservoir is not an instantaneous local manifold:
its pipe restriction/inertance and relief location need qualification.
No exact dimensions, connection-flow capacity, response bound or price is
inferred from a nominal thread size. The catalogue temperature limit also
requires comparison with the simulated gas transient, not just room ambient.
Relief setting/area/response remain provisional; no valve has been selected.

The actual original 50 mL common-runtime trace already reaches **395.930 K
(122.78 C)** in the manifold during healthy charging; tank temperature stays
at or below 298.15 K. This exceeds the comparator's 373.15 K medium limit.
It is a result of the current adiabatic manifold model, not measured vessel
temperature, but must not be ignored or changed to ambient by assertion.
Therefore catalogue pressure/mass alone do not qualify these buffers. A
finite wall/heat-transfer model with bounded parameters, or a verified
temperature-capable alternative, must resolve charging and fault duty before
selection. Existing pressure-only survival is not a hardware pass.
