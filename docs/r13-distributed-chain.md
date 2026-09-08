# R13.d — owned independent free-span nodes

The closed storage/guide model now accepts 1, 2, 4 or 8 cells in each free
span. Internal positions and material tangents are owned generalized coordinates,
not decorative interpolation points. Arc material controls retain their own
separate index range. Refining an initial one-cell shape explicitly initializes
the new coordinates and velocities; stepping and restart never perform that
initialization implicitly.

World-frame conversion transforms every new position, tangent and corresponding
velocity. Noether momentum accounting includes both internal positions and
material-tangent vectors. Omitting the latter would lose angular momentum from
the higher-order coordinates.

Three new tests pass: initial mass/energy/momentum preservation at two and four
cells, positive inertia and force-power identity, actual new-node evolution with
energy/momentum accounting, and arbitrary world-frame transformation of all
internal coordinates. The preexisting single-cell tests remain passing.

## Performance gate remains open

A measured eight-cell step (101 generalized coordinates, 10 us step) took
10.30 seconds in this environment. This is not practical for the requested
long campaigns. The present implementation differentiates every entry of the
full mass matrix with respect to every coordinate, although the equations need
only the kinetic-energy gradient and one directional mass derivative. That
unnecessary tensor construction is the next optimization target.

This checkpoint does not claim settled wave/peak-load mesh convergence, complete
multi-turn contact, or the R13 supported-runtime seal.

All 33 focused dependency tests pass with unchanged sources (13.04 seconds).
Evidence: `simulation/results/r13d-distributed-chain/verification/`.
