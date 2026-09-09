# R13.03: 512/1024 static preparation

Both meshes now have 40 N tail fixtures passing the unchanged final free-force
gate of **1e-6 N**. The explicitly assembled family is
`simulation/results/r1303-prepared-512-1024-final/summary.json`.
Its independently recomputed residuals are 8.8413e-8 N and 1.7649e-7 N.
No dynamic convergence claim follows from this preparation.

The previous helper stopped its internal Newton polishing at 1e-7 N. Fine
meshes exposed failed polishing near or above that target. The helper now has
an explicit internal tolerance, still defaulting to 1e-7 N. The CLI refuses
values above the unchanged final 1e-6 N gate, and always recomputes the loaded
free-force residual before accepting the result. The finer-mesh preparation
used a 1e-6 N internal target. This is not a relaxation of the final acceptance
criterion, a change to material properties, or a dynamic root-tolerance change.

Continuation paths are retained separately:

- Direct equilibrium-to-20 N preparation failed with the old polish target.
- With the explicit polish target, 512 reached 20 N and then 40 N.
- The 1024 mesh required 15, 20, 30 and 40 N static continuation steps.
- The alternate 512 path from 30 to 40 N failed and remains recorded.

The fixture assembler requires an explicitly selected successful row from
each parent, verifies its source guards, reruns the physical force-balance
check, and retains complete parent reports including their other failed rows.
It does not silently select the last run or alter authored reference lengths.
Six focused tests cover the helper, CLI gate and fixture selection/rejection.
The earlier 1233-test full regression predates these preparation-only changes.
