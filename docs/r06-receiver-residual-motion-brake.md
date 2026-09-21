# R06: finite brake application with a compliant receiver and residual motion

This deliberately starts from the two-point baseline's actual 1.5 s state,
which failed the sampled whole-body quietness test. It is a **still-moving
brake application**, not a relabeled quiet stop or completed load transfer.

The powered tracking controller remains active. The existing assumed linear
brake-capacity envelope rises to 150 N m over 50 ms. Physical state, original
pre-lift energy, heat, numerical defect and event work are retained.

## Solver result and repair boundary

V1 localized reel locking but hit the event evaluator's 180-second budget
during the 1.520–1.525 s interval. That failure is retained in
`work/r06-receiver-residual-motion-brake-v1`; its failure artifact did not
retain the four completed intermediate states, so no full saved-state parity
claim is made against V1.

V2 keeps event localization for the slipping phase and uses the existing
exact-lock coordinate solver once both ports are locked. This is permissible
here because the declared capacity profile is monotone and state-independent:
the starting capacity bounds the whole next interval conservatively. Any
reaction above that bound causes refusal, not a silently skipped event.
Physical laws, controller, timestep ceiling and runtime budgets are unchanged.
This is not a generic optimization for arbitrary state-dependent capacities.

Two targeted tests pass: nontrivial free-terminal short-interval agreement
between the event and exact-lock routes, including energy/closure, and refusal
when capacity is too small. They do not establish every nonlinear event case.

`work/r06-receiver-residual-motion-brake-v2` passes all seven probe checks at
two integration tolerances. Maximum full-state temporal difference is
2.00e-9. The independent endpoint audit passes six checks and four tests,
recomputing energy within 1.05e-9 J of the original reference.

The V2 audit additionally rejects nonfinite clocks and event-work fields;
ordinary comparisons with NaN must not silently pass. It reruns the same four
tests with those negative cases included and retains the same physical result.

## What the result actually means

The reel is locked, but the person still moves at 1.032 mm/s and equipment
at 1.827 mm/s. More importantly, the recomputed clutch reaction is about
109.522 N m while the brake reaction is only 0.032 N m. **The motor is still
carrying almost all the load.** This is not brake-only holding, motor
unloading, electrical isolation, realistic actuator timing, hardware
qualification or permission for physical use.

The next checks are same-state finer-mesh continuation and powered rotor
unloading, followed by an explicitly assessed load-transfer/disconnection
guard. The full body is allowed to move in the model; any quietness criterion
must remain separately visible, not inferred from zero reel speed.

The subsequent [powered-unloading probe](r06-receiver-powered-unload.md) now
passes its nine checks: load moves onto the brake, but electronics remain
powered and person translation is not yet below the development criterion.
