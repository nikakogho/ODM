# Direct sparse Jacobian assembly

The physical force/Jacobian formulas are unchanged. Direct coordinate assembly
replaces repeated large sparse-slice assignments through a mutable list-of-lists
matrix. Neighbor-band indices are cached read-only; pinned derivative rows and
the shaft/heat/work rows preserve the reference operations.

Eighteen focused tests pass in `r13-direct-sparse-focused`, including bitwise
matrix equality across twelve state/pin combinations, read-only/local indexing,
and an exact short trajectory replay against the retained reference assembler.
The preceding contact, structured-factorization and full-Newton tests also pass.

The warm alternating benchmark retains all twenty samples per implementation:

| Mesh per turn | Reference median | Direct median | Matrix values |
|---|---:|---:|---|
| 32 | 28.91 ms | 2.276 ms | bitwise identical |
| 64 | 92.98 ms | 4.202 ms | bitwise identical |

These are approximately 12.7x and 22.1x assembly-only reductions. Other
experiments were running concurrently; this is not a controlled total-runtime
benchmark and must not be advertised as a corresponding whole-simulation
speedup. JIT warm-up is excluded by explicitly evaluating both implementations
before alternating timing samples.

The larger contact/refinement gate and supported-body integration are still
open. Faster matrix assembly does not change that status.
