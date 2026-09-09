# Smoothing and contact diagnostics: retained outcome

The four six-turn smooth-strain trials (32/64 mesh, relative tolerances
1e-6/1e-8, strain half-width 1e-7) each exhausted 300 seconds after returning
only the first millisecond. The conservative smoothing law's focused tests
pass, but it did not resolve this full-run bottleneck and is not promoted into
the accepted chain.

The first three-millisecond diagnostic read mutable partial output and used
hard-coded parameters. It is retained as historical investigative output, not
certified provenance. The corrected diagnostic requires a completed summary
whose fixture hash matches, reads model parameters from that summary, snapshots
both exact input byte streams and rejects unsupported smooth-strain physics.
Here "completed summary" means the campaign process finished writing its
report; it does not imply the physical run succeeded.

The input-validation unit test checks snapshot ownership, wrong-fixture
rejection, unsupported constitutive laws and empty trajectories. Rendering
inspection caught a reused axis-label variable overwriting the plot status;
that variable is now distinct. The corrected fixed-end diagnostic remains a
3 ms incomplete experiment, not the balanced-tail or supported-body model.
