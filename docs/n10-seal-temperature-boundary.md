# Caliper temperature boundary: compound and transient are still unknown

Public-source check, 30 September 2026. No supplier was contacted.

The [manufacturer's PFS FAQ](https://blog.wcbranham.com/pneumatic-spring-applied-brakes-faq-fail-safe-stopping-and-holding)
identifies standard Buna-N seals and an optional Viton configuration, but does
not give a numerical minimum temperature, exact seal compound, seal thermal
time constant or allowable cold-gas transient for the proposed assembly. Its
description of the Viton option concerns chemical/high-temperature service;
that option is not evidence of improved cold-temperature suitability.

[Parker's own nitrile product information](https://ph.parker.com/us/es/nitrile-70-durometer-o-ring-low-temperature-n0103-70/n0103-2-378)
explains that cold flexibility depends on the individual compound. It also
contains product-specific values with their own units. This is useful evidence
that the material family name is insufficient; it is **not** identification
of the seals installed in a PFS47, a compatible replacement selection, or a
temperature rating we can transfer to that brake.

The completed baseline simulation's 220.761 K chamber-gas minimum is therefore
an unresolved assembly-condition result, not an established seal failure and
not an established acceptable excursion. Gas, bulk caliper body and local
seal temperatures are different outputs. The finite-body model is necessary
for owned heat storage, but its assumed 99.6 J/K participating capacity and
0.3 W/K gas/body conductance do not identify local seal temperature. It cannot
be used to erase this uncertainty even if the bulk body stays near ambient.

Before a thermal hardware claim: identify the exact compound and lubricant;
obtain compatible pressure/media/temperature and transient limits; assess
local seal response and repeated vent cycles, including moisture/icing and
exhaust restriction. Keep these parameters exposed and simulate bounded
alternatives where possible. If public sources remain silent, these become
specific N18 vendor/data requests, not guessed pass thresholds.

The currently running numerical comparisons do not change their declared
gates retrospectively. Their vessel-range and all-gas upper screens remain
precisely those screens, with this lower-temperature limitation attached.
