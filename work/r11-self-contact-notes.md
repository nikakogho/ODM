# Spatial self-contact enabling component

The initial cable pair-summing design was rejected during implementation:
subdividing a target strand could make one source point see multiple copies of
the same contact near neighboring target endpoints. The cable evaluator instead
uses the nearest nonlocal segment for each reference-length quadrature point.
Both source directions are integrated with half weight. Its force is the
gradient of the represented closest-distance penalty away from feature switches.

The contact coefficient has units N/m^2 (force per penetration per reference
length), not N/m. Damping is Ns/m^2. These are editable provisional inputs,
not a qualified rope law. Tangential friction is not included yet.

Exact coincident centerlines have no determined normal and are rejected. No
random impulse separates them. The current local-material exclusion is two
diameters; tight-radius validity must be checked with bending/curvature before
joining a full cable. The nearest-contact reduction cannot represent every
multi-strand jam; this is an explicit remaining contact-model limit.

The first mesh test mistakenly required strictly decreasing error even though
the aligned parallel geometry was already exact to 4e-17 J. It now checks all
mesh energies against the analytical value to 1e-12 J. No physical gate changed.

The subsequent experimental ALE potential coupling is documented in
`r11-contact-transport-derivation.md`. It includes reference-length and geometry
transport terms rather than adding nodal forces alone. The earlier baseline
capture failure remains unresolved until a continuous spatial campaign passes.

A narrow crossing can fall between whole-segment Gauss nodes. The updated
implementation splits quadrature at exact point-to-segment capsule support
boundaries (including segment end caps) before integrating. Tests explicitly
exercise a narrow crossing near the end of a metre-long segment.

The compiled implementation initially hit unsupported NumPy `diff(axis=...)`
and optional-tuple lowering. Equivalent explicit differences and typed nearest
candidate variables repaired these compilation issues. No fast-math is used.
Seeded contact force/energy/heat comparisons check it against the reference;
the capsule-support geometry helper is shared, so that part is not an
independent implementation oracle.
