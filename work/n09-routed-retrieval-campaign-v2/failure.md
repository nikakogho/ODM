# Retained zero-slip bridge failure

The 6.2 s baseline stopped at accepted time 5.020001591878707 s after
407.119 s wall time. It reached approximately 50.38 mm person rise, passed
its energy check and retained unchanged source hashes. It did not reach drive
isolation or brake-only hold. The refinement cases were therefore not run.

The actual brake-zero-slip event was followed by the inherited explicit
`transfer.dt` hop. The locally refined cable correctly rejected that hop with
`ValueError('Unresolved joined explicit step')`. This is a numerical event-join
failure, not evidence of successful or failed physical brake holding.

The repair projects the new zero-slip port together with already held ports,
accounts for that projection, and reselects the capacity-admissible modes at
the same time/state. It does not advance time explicitly, force an undersized
brake to hold, or relax the local-mesh explicit stability guard. Capacity-release
roots remain separately handled and are not qualified by this repair.

Four zero-slip/observer regressions pass. The fresh V3 campaign must establish
the actual routed right-hand continuation and complete stop/hold comparisons.
This retained V2 result is incomplete and earns no motion-qualification seal.
