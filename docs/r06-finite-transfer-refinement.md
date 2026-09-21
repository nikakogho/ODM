# Finite-receiver transfer: finer-mesh continuation

This repeats the same branch from the actual fine-mesh settling state. It
does not interpolate or teleport the 8-cell endpoint into a different mesh.
The complete physical design is unchanged apart from cable cell count; the
earlier settling triplet already established its numerical comparison.

## Brake application

`work/r06-finite-brake-16-v1` passes all seven probe checks at two integration
tolerances, from the actual 16-cell/tight-tolerance 1.5 s settling endpoint.
Both ports lock, original energy is retained and current remains within the
declared simulation ceiling. Full-state temporal difference is 1.83e-9.
At 1.55 s person speed is 1.032272 mm/s, compared with 1.032226 mm/s on 8 cells.

The runner's report now prints its actual cell count; its old hardcoded
"8-cell" scope text was unsuitable for this follow-up. No physical equation,
capacity, tolerance or timing was changed by that reporting correction.

Unloading, guard/isolation and complete cross-mesh comparison are subsequent
checks, not inferred from this brake-application pass.

## Comparison method prepared before the full chain result

The comparison separates dimensional position, rotation-coordinate/rate,
current, voltage and cable quantities. Cable position and cell-average
material velocity/tension are sampled at shared material labels over the
common deployed interval. Rotation-vector differences apply to this small
motion within one chart, not arbitrary multi-turn rotations.

Five tests cover constant-field mesh recovery, hidden person translation,
invalid state/material domains, retained duplicate boundary observations and
rejection of state/clock/ledger/event jumps. The first draft mistakenly used
two independently preloaded equilibria as a constant-field oracle; their
gravity-dependent tension profiles differ, so that test correctly failed.
It was replaced by an explicitly identical constant field on both meshes,
without relaxing the error tolerance or changing the physical scenario.

Two meshes and sampled traces cannot establish asymptotic convergence,
high-frequency wave resolution, long-duration stability or real-world validity.
