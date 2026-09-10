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

Crucially, this component is NOT yet added to the moving-material energy ledger.
Its potential depends on reference cell length, transported geometry and closest
features. Adding only its nodal forces to the existing ALE solver would leave
the transport terms incomplete. The earlier capture failure remains unresolved.
