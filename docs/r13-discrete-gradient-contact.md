# R13 conservative contact repair: experimental discrete gradient

The split friction experiments exposed large conservative quadrature errors.
The new disabled reference replaces approximate force quadrature with a
discrete gradient of the same declared potentials; it does not add damping.

For axial springs, the force uses the exact potential difference divided by
length change and the symmetric endpoint-direction formula. For cylinder
contact, planar Gram invariants are `s=(a.a, a.b, b.b)`. The final reference
partitions the invariant segment where its closest-point weight enters/leaves
the range [0,1]. Within each region, squared distance has exact secant gradient
`((1-tbar)^2, 2*tbar*(1-tbar), tbar^2) - (delta_t^2/4)*(1,-2,1)`.
Composition with the normal-potential secant and mapping back using midpoint
endpoint coordinates gives exact discrete work and zero total moment about
the cylinder axis, up to roundoff. Invariant differences are evaluated using
factored endpoint differences to avoid subtracting nearly equal potentials.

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

Follow-up exposed and fixed a colored-tangent assembly error: the enclosing
scalar band contains entries outside the actual three-node-block support.
Filling those entries mixed two color sources. The added column-by-column test
now matches independently perturbed columns exactly. Six focused tests pass in
`r13-discrete-gradient-colored-focused`.

Fixed-step six-turn trials still reject nonlinear solve failures. A bounded
retry wrapper now subdivides the complete friction/conservative/friction step,
keeping external torque constant within its caller-owned interval and retaining
all heat. The first 32-mesh 125 us run in
`r13-six-turn-adaptive-discrete-gradient` completes with exact restart and about
7e-13 J energy-closure error. This is not temporal qualification: its finer
timestep still changes the final rotor speed substantially.
