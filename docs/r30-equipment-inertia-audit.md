# R30: equipment inertia is still a geometry assumption

Read from `work/r30-receiver-design-v1/design.json`: the current separate
equipment body has 40 kg dry mass and diagonal `dry_inertia = (10,15,10)`
kg m2. `carrier_material_port.mass` rotates that tensor into the world frame;
separate rotor/drum axial terms are added. The person is modeled separately.

The dry tensor alone gives radii of gyration `sqrt(I/m)` of
**(0.500, 0.612372, 0.500) m**. These are not package dimensions, but they do
show that the inertia must not be described as a measured compact wearable
assembly. It is an assumed numerical reference. A physically admissible
inertia tensor need not fit a proposed package.

For any mass entirely inside a body-axis-aligned box with half-dimensions
`(a,b,c)` about the same mass origin, necessary bounds are:

    Ixx <= m (b*b + c*c)
    Iyy <= m (a*a + c*c)
    Izz <= m (a*a + b*b)

As an **illustrative, not user-selected** 0.6 x 0.6 x 0.3 m envelope, the
40 kg upper bounds are (4.5,4.5,7.2) kg m2. The current dry tensor exceeds
all three. Adding the positive separate axial inertia cannot fix this.
Conversely, passing these bounds would be necessary but not sufficient to
establish a real component layout or load-bearing structure.

This is not a discovery that the equations are invalid, and it does not erase
their numerical comparison results. It identifies another reason those
results cannot be called a finished wearable design. Altering inertia in an
ongoing run would change its energy and dynamics; do not do that.

## Computer work still required

1. Add tested mass/tensor/box consistency checks, including triangle inequalities,
   positive semidefiniteness and correct tensor/geometry frames.
2. Derive candidate composite mass, center of mass and inertia from provisional
   component geometry using the parallel-axis theorem, with explicit provenance.
3. Create fresh scenarios for geometry-consistent candidates. Preserve strap
   measurements/rest lengths rather than refitting them silently.
4. Repeat the relevant angular-motion, stop and load-transfer comparisons;
   report how results depend on inertia rather than substituting a new number
   into the old successful trace.

These are computer-completable tasks. Actual package measurements and calibrated
inertia are later evidence, not prerequisites for a transparent sensitivity study.

The exact follow-on IDs and frame/initialization requirements are recorded in
[R30.g1-R30.g5](r30-input-initialization-contract.md).
