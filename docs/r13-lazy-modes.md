# R13 contact search allocation checkpoint

The scalar Coulomb search now generates candidates lazily in exactly the previous
stable order (fewest slipping contacts first). It no longer builds all `3**N`
tuples before examining the first candidate. The supported scalar contact count
is now 16, allowing the existing rope/brake rows plus independent drive contacts.
This does not implement those drive contacts or remove the search-budget guard.

Validation: 100 randomized enumeration-order comparisons, a 16-contact static
case solved on its first candidate, and retained numerical-budget rejection.
The source-bound focused run passed 15 tests with no failures/errors/skips and
unchanged sources in `simulation/results/r13d-lazy-modes/verification`.
R13 remains open; R14–R33 have not been advanced.
