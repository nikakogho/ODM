# R06: powered unloading with the compliant receiver

This continues the actual 1.55 s, brake-locked state of the still-moving
receiver branch. No physical coordinate, heat ledger or original energy
reference is reset. An explicit command event changes tracking to the
existing rotor-unload controller. Both clutch and brake remain locked;
capacity checks can refuse the interval.

`work/r06-receiver-powered-unload-v1` passes nine probe checks and two adapter
tests, using 8 cells and two integration tolerances through 1.7 s. Maximum
full-state temporal difference is 4.78e-9. This is not spatial refinement.

| Quantity | Before unloading, 1.55 s | After unloading, 1.7 s |
| --- | ---: | ---: |
| Brake reaction magnitude | 0.032 N m | 109.545 N m |
| Clutch reaction magnitude | 109.522 N m | below 0.001 N m |
| Motor current magnitude | about 64.25 A | 0.00000746 A |
| Person speed | 1.032 mm/s | 1.00484 mm/s |
| Equipment speed | 1.827 mm/s | 0.54145 mm/s |

The intended load transfer occurs in this assumed model. **The electronics
are still powered and the clutch is still engaged.** Near-zero motor current
does not prove isolation, an indefinite brake hold, a quiet body or safe
support of a person. The sampled person-speed criterion still fails at 1.7 s.

The next checks independently recompute saved reactions and energy, then
continue through a 1 ms-sampled disconnect guard. The guard must not use the
unload run's 5 ms samples to manufacture a 2 ms-maximum-gap dwell. Refusal is
a valid recorded outcome, but must not be labeled a successful isolated hold.

The 150 N m brake, 50 ms application envelope and all receiver/body properties
remain assumed inputs. This experiment has no measured thermal, actuator,
retention, sensor or structural qualification.

The saved-state structural audit also passes two tests with thirteen corruption
cases: altered clocks, nonfinite fields, heat reset, hidden motion/current,
wrong lock modes, changed initial state, missing samples/history and ledger
mismatch, including event-mode history corruption. Both real tolerance traces
pass this structural check. `work/r06-finite-unloading-audit-v1` additionally
passes all six independent audit checks and those two tests. It recomputes
reactions and original-reference energy at every saved unload sample using
the full receiver/person model. This is independent saved-state recomputation,
not an independent physical model or empirical validation.

The static plot in `work/r06-finite-load-transfer-visual-v1/load-transfer.png`
uses the actual tight-tolerance saved samples. Its three panels deliberately
separate reaction transfer, current reduction and residual translation; lines
between samples are visual interpolation, not extra computed states.
