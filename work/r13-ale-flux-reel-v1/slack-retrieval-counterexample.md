# Counterexample beyond the initial taut campaign

The initial nine 50 ms near-taut runs passed their declared balance and net
defect checks. A separate slack-retrieval perturbation does not:

`Model()`; `initial(speed=-0.2, gradient=(0.8,0,0))`; set the first free-cell
Y material velocity to 0.1 m/s. The numerical energy defect rate is
**-2.5e-5 W** with zero external power and zero endpoint traction. Therefore
the initial join is not a generally passive numerical boundary. This negative
defect is not converted to physical heat or hidden by the passing taut cases.

The boundary had clipped the transport stabilization together with radial
tension. A moving-cut numerical velocity-trace penalty must be separately
identified from tension. Its effect needs explicit refinement; it does not
constitute a resolved physical guide-contact model.
