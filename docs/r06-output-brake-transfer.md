# R06/R14 direct drum brake and hold transfer

Verified bounded substep; parent R06/R14 integration remains open. This checkpoint concerns the fixed-fixture winding candidate,
not vertical descent of a person or a full-body electrical-fault simulation.

## Ownership and physics

The brake acts on the drum even when the output clutch is open. Its rotating
parts are included in the declared drum hardware inertia; its fixed housing
receives an explicit reaction impulse. Brake heat is separate from clutch,
rope, receiver and guide heat. Capacity, command start time and application
ramp are inputs, as are drive-off and clutch-open event times. A 30 ms ramp
is provisional, not a manufacturer-certified response.

Static contact balances only torques inside capacity; insufficient capacity
allows payout. Tests include a separate preloaded 1600 N fixture with a
100 Nm direct brake and an open clutch. That is a static reaction check, not
proof that the 100 N launch/retrieval benchmark can lift a 120 kg person.
The disconnected drive rotor is not stopped by pretending the drum brake is
still connected to it.

## Failures that matter

1. A static holding test is not an application-time test. Applying the brake
   only after power loss permits elastic preload to unload while brake force
   builds. In the open-clutch case, roughly 66 N of the original 100 N remains
   with the 30 ms provisional ramp. The expectation of retaining 100 N fails.
2. Splitting a stopped/locked assembly into separately braked and recoupled
   rotors produced timestep-dependent creep and artificial clutch loss. Global
   energy balance alone did not detect it. The corrected ground-friction
   subflow brakes the combined inertia when the clutch can transmit the
   necessary torque; otherwise independent slip remains physical.

Original coarse/fine failures are retained in `r14-brake-coarse-v1` and
`r14-brake-fine-v1`. The lock-only repair is retained separately in
`r14-brake-lock-repair-coarse-v1` and `r14-brake-lock-repair-fine-v1`.
Those runs intentionally keep the old hold expectation, including its failure;
fixing the solver does not authorize rewriting the requested outcome.

The next controller change is to command the brake during an established
stationary hold, before losing drive power. It must use actual captured state,
tension and rotor speeds over a declared settling interval, not a scheduled
assumption that capture or stopping succeeded. This does not address moving
power loss or invent an instantaneous brake; those remain separate cases.

## Controller repair and completed paired campaigns

The opt-in automatic hold controller now requires actual capture, both rotor
line-equivalent speeds below 0.01 m/s, and actual tension within 2 N of the
target, continuously for 0.1 s while the drive/clutch remain available. These
thresholds and settling time are inputs. Loss of the quiet condition resets
the timer. The timer and brake-command latch are restart state. A command then
starts the same finite brake-application ramp; it does not instantly set
velocity to zero. The current benchmark treats this as a terminal hold mode;
commanded release/redeployment and noisy sensors remain R22/R23 work.

The fine run commands hold braking at 9.15838 s, before the 12 s power fault.
At 15 s, power loss alone and power loss plus open clutch both retain
99.264657 N, passing the unchanged 100 +/- 2 N benchmark requirement. Their
coarse/fine final tensions differ by 0.001801 N and paid lengths by 1.36e-6 m.
The weak-brake and early-disconnect counterexamples retain zero tension; the
software preserves those failures rather than describing them as supported.
All four pairs pass the existing 2 mm paid-length refinement boundary; the
early-disconnect difference is 1.728 mm, close enough to that limit to retain
as a sensitive case. The fine energy residual stays below 2.15e-6 J.

Evidence: `r14-brake-auto-coarse-v1` and `r14-brake-auto-fine-v1`.
The original expectation failures and lock-only repair remain unchanged.
A new stopping-distance test initially used a bound below the nonzero physical
stopping distance. It was corrected to compare against the independently
derived constant-radius force solution and to require no subsequent creep;
no scenario acceptance threshold was relaxed.

## Part-source boundary

The Miki Pulley BXR product page discusses holding/emergency use, but the linked
instruction manual explicitly restricts the standard product to holding and
prohibits braking use. Therefore it is not accepted as the simulation's routine
dynamic output brake. The discrepancy needs application-specific clarification
if this part family is ever considered; a static torque table alone is not
sufficient. No commercial BXR part is substituted into the simulation here.
[Product page](https://www.mikipulley-us.com/electromagnetic-brakes-e.m./spring-actuated-brakes/bxr-model-brake),
[manufacturer manual](https://www.mikipulley-us.com/documents/Manual/BXR_Instruction_manual.pdf).

## Regression checkpoint

The full source-frozen regression passed **1,387 tests**, with zero failures,
errors or skips, exact discovered/executed test-ID coverage, and no source
changes during its 723.84-second run. This includes ten direct-brake/hold tests
and the prior winding, transfer, electrical/gear and supported 3D regressions.
Evidence: `simulation/results/r14-brake-full-v1/regression.json` and module logs.
It qualifies the recorded source manifest, not future changes or real parts.
