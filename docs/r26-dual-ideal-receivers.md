# R26 two ideal receivers on the shared clock

Two receiver states now couple to the four-port twin drivetrain/environment.
Each receiver adds its own zero-preload world spring to its cable only after
capture. Miss and overload outcomes remain independent. Failure transfers the
released receiver spring energy to the explicit fracture ledger. Electrical,
friction, body and cable states continue on the same clock.

Event bracketing seeks the earliest detected event across either line, then
reevaluates which line/event actually occupies that bracket. Simultaneous events
are processed at the same state/time before further integration. An immediate
damping overload after capture is handled without inventing a finite delay.

Five focused tests pass: unequal capture times; simultaneous capture; one miss
and an independent immediate receiver failure; state/event timestep refinement;
complete restart and identical next interval; rehashed corrupted receiver state
rejection. The complete source-frozen experimental regression passes **235
tests**, no failures, errors, skips or expected failures, in 120.59 s
(`work/r26-dual-receiver-regression-v1`).

`dual_receiver_restart.py` nests the strict twin hybrid contract and adds exact
receiver parameters, per-line anchor/topology/history/fracture state, and source
identity for the receiver code. Receiver histories and released-energy ledgers
must agree, not merely have a valid JSON digest.

Limits: this is an engineered ideal aperture and retention-capacity model, not
keeper geometry, penetration, a wall hook or substrate mechanics. Endpoint event
bracketing can miss a crossing that reverses within a step; general continuous
collision detection remains open. The focused tests are 0.1 ms local events,
not a complete dual launch/retrieve/stop sequence. R15/R16/R26 remain open.
