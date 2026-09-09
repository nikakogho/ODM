# R13 conservative contact repair: experimental discrete gradient

The split friction experiments exposed large conservative quadrature errors.
The new disabled reference replaces approximate force quadrature with a
discrete gradient of the same declared potentials; it does not add damping.

For axial springs, the force uses the exact potential difference divided by
length change and the symmetric endpoint-direction formula. For cylinder
contact, planar Gram invariants are `s=(a.a, a.b, b.b)`. A midpoint gradient in
invariant space plus a secant correction satisfies `g . (s1-s0)=U1-U0`.
Mapping this gradient back using midpoint endpoint coordinates gives exact
discrete work and zero total moment about the cylinder axis, up to roundoff.
The invariant midpoint is a convex combination of physical Gram matrices.

This is not a guarantee of time accuracy. The fixed-cylinder model still omits
finite-width/end surfaces, bending and self-contact. It explicitly rejects a
cylinder-center singularity and collapsed material elements. Large steps must
still pass refinement and physically admissible geometry checks.

`r13-discrete-gradient-focused-v2` passes four tests: 40 random finite motions
check potential work and axial torque, the zero increment recovers continuous
forces, time reversal preserves the discrete force, and a short implicit run
checks energy, exact fixed endpoints and restart. The implicit Newton solve
uses a colored finite-difference banded tangent. Full dynamic six-turn and
supported-chain qualification remain open.
