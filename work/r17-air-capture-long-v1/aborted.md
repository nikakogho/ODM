# Intentionally aborted diagnostic

Stopped the owned runner before completion after finding an independent
counterexample: nodal crossflow velocities +1, -1, +1 m/s on a straight cable
produce exactly zero midpoint air drag and heat. This underintegration mode
invalidates settling evidence. No air-on pass is claimed from this run.

The initial midpoint implementation passed 62 experimental component tests;
those tests did not cover this counterexample. Add the missing test and use
distributed quadrature. Retain this aborted directory, do not overwrite it.
