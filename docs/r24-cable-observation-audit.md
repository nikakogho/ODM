# R24 cable observation audit — open control gate

The existing viscous lifecycle uses elastic-only first-cell tension as controller
feedback. The mechanical model includes a tension-only Kelvin–Voigt contribution.
These are different observables. Saved eight-cell frames show a maximum sampled
difference of **34.438626 N** (`work/r24-viscous-observer-diagnostic-v1`). This is
not an all-time peak or a comparison with a real sensor.

In the present controller, measured tension enters the quiet/hold decision, not
the retrieval request itself (which is target-force feedforward plus payout-speed
feedback). Therefore this discrepancy does **not** explain the pre-capture mesh
divergence or prove that correcting it will produce useful retrieval. Both the
sensor convention and the actual control law need separate verification.

`scripts/cable_observation.py` reports elastic, viscous and total cell traction,
including strain rate from changing material length. Three tests compare the
force and heat with the implemented constitutive law, a finite-difference strain
derivative, translation invariance and zero-viscosity/slack limits.

Local traction is not automatically a drum load-cell reaction: transported
momentum, guide and hardware reactions must also be considered for a sensor.
The old runs remain valid evidence for their explicitly elastic observation,
but do not qualify a controller using total traction. Any corrected controller
run must identify its observation convention and establish a fresh baseline;
it must not be mixed silently into the retained solver/mesh comparisons.

Next: join selectable, explicit observation semantics after active source-bound
runs finish; verify legacy parity and run corrected closed-loop cases. R23/R24
and continuous useful retrieval remain open.
