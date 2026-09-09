# Rope constitutive evidence boundary

The fixed-material contact experiment currently uses a tension-only elastic
rope with provisional `EA = 2.5 MN`, density `0.015 kg/m`, and no axial material
damping. This is an explicit model boundary, not a measurement of the future
5 mm cable. Its friction regularization velocity is also a declared numerical
model parameter, not a measured creep speed.

## What the source check supports

Samson distinguishes elastic extension, constructional extension, delayed
recovery and creep in finished synthetic ropes. These are different effects;
one viscous coefficient does not represent all of them.
[Manufacturer explanation](https://www.samsonrope.com/resources/recreational-marine/elongation-and-creep).

Full-scale HMPE experiments report stiffness dependence on rope construction
and loading conditions, including differences between small and larger ropes.
That prevents importing a large mooring-rope stiffness as validated data for
our unspecified small cable.
[Li et al., 2021](https://www.sciencedirect.com/science/article/pii/S0029801821005114).

Experiments on a 24 mm rope bent over a 400 mm sheave also report load-dependent
stiffness and hysteresis/temperature behavior. Those dimensions and conditions
are not the candidate capstan's dimensions.
[Li et al., 2023](https://www.sciencedirect.com/science/article/abs/pii/S0141118723001839).

Only the accessible manufacturer text and article abstracts/previews were
reviewed here. No numerical damping coefficient, raw test series, fatigue
curve, or material calibration has been extracted or claimed.

## Rules for the ongoing investigation

1. Preserve the zero-material-damping reference and its failures.
2. A hypothetical dissipative material model would need its own declared
   constitutive parameters, work/heat identity, slack behavior and refinement
   tests. It must not absorb unexplained solver error into a heat ledger.
3. A hypothetical model may be studied before measurements, but choosing its
   coefficients solely because a solver becomes faster is not physical
   validation. Sensitivity to those coefficients remains an uncertainty.
4. Friction regularization, integration tolerance, macro-clock partition and
   spatial mesh are separate convergence axes. Agreement on one axis cannot
   stand in for another.
5. R33 must specify cyclic tension/extension measurements, preparation and
   bedding-in history, loading rate, temperature, gauge length, uncertainty,
   and calibration/held-out separation for the actual selected cable.

No rope law or accepted supported-body configuration is changed by this note.
