# Retained initial wound-energy comparison failure

The new wound locked-clutch limit passed its complete acceleration comparison
but initially missed the unchanged nine-decimal-place total-energy test by
5.82e-10 J. The split implementation evaluated the large chemical energy as
the difference of two separately aggregated totals. It now uses the same
explicit chemical-energy difference as the existing rigid connection, while
keeping output-rotor energy separately owned. The original assertion passes;
no convergence bound, mechanical force or inertia was changed for this repair.
