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

## Finer unloading and isolated continuation

The independent finer-brake audit passes six checks and four tests. It
reproduces the original energy to 8.15e-10 J and confirms the motor still
carries almost all load before unloading.

`work/r06-finite-unload-16-v1` then passes nine checks and two adapter tests;
its independent audit passes six checks and two structural tests. At 1.7 s
the brake reaction magnitude is 109.544566 N m and current magnitude is
7.46e-6 A. Temporal full-state difference is 4.41e-9. Electronics remain
powered at this checkpoint.

`work/r06-finite-handover-16-v1` passes eight checks and nine guard tests with
the same 30 ms observation window and unchanged criteria. Both tolerances
permit ideal isolation at 1.73 s and continue through 20 ms brake-only hold.
Temporal full-state difference is 5.63e-9. Independent decision/energy replay
passes four checks and three structural tests, with original energy error
at most 2.22e-9 J. Final person speed is 0.871848 mm/s and equipment speed
0.087394 mm/s.

## Complete saved transfer comparison

`work/r06-finite-transfer-refinement-v1` passes all fourteen checks and five
tests across 92 paired samples from 1.505 to 1.75 s. Physical boundary states,
command history, clocks and handover ledgers are checked before comparing
the states. Earlier settling comparisons cover the preceding interval.

| Maximum 8/16-cell difference | Value |
| --- | ---: |
| Equipment/terminal/person position and paid length | 3.28e-7 m |
| Rotation coordinates | 1.21e-7 rad |
| Translation/payout rate | 2.22e-5 m/s |
| Motor angle | 1.18e-4 rad |
| Motor current | 8.26e-6 A |
| Reconstructed cable position | 1.03e-7 m |
| Cable cell-average material velocity | 1.60e-4 m/s |
| Cable cell tension | 0.0368 N |

These are dimensional numerical comparisons in one near-vertical assumed
scenario. In particular, the larger cell-average velocity discrepancy is not
hidden by quoting only the tiny endpoint position error. The report contains
the full metric limits and per-sample values. It does not close full R06,
R13 or R29 qualification, prove indefinite holding, or qualify real equipment.
