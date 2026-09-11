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

## Continuous short campaign

`run_dual_launch_campaign.py` now runs a 40 ms shared-clock sequence from two
compressed launcher springs, through asynchronous capture (4.274 and 7.431 ms),
to independent current commands at 20 ms. Both line forces act on the same
40 kg chassis and 120 kg rigid person through four shared straps. The fixture
has zero gravity and EA = 100 N; it is intentionally a soft short integration
test, not the full-weight/full-stiffness reference.

Capture, second-line miss, weak second receiver and electrical isolation each
have a separate half-timestep repeat. All eight runs complete source-frozen.
The weak receiver fails immediately on its 3.193 N engagement damping load
against the deliberately inadequate 0.5 N capacity. It is not silently held.
The miss and immediate-failure trajectories agree after loss of attachment,
as expected for this zero-preload ideal receiver. Both actual currents change
under isolation; a disconnected circuit is not modeled as zero command alone.

The fixed assessment passes all cases and refinement comparisons
(`work/r26-dual-launch-assessment-v2`). Maximum fault-case rate difference is
1.67e-7, maximum energy discrepancy is 6.46e-7 J, and source-bound restart
packets are retained per run. The initial five-run assessment is retained as
v1; v2 adds explicit refinement of every fault case. A saved-state geometry,
receiver-load and two-current plot is included separately, without adding
invented body motion. Full useful retrieval and long/stiff/asymmetric-body
qualification remain open.

The corresponding source-frozen experimental regression passes **236 tests**,
with no failures, errors, skips or expected failures in 119.37 s
(`work/r26-dual-campaign-regression-v1`). The first plot placed a 3D legend over
axis labels; `work/r26-dual-launch-visual-v2/campaign.png` moves it and keeps a
stable color per cable. Both versions are retained; the layout-only change is
separate from the source-frozen numerical regression.
