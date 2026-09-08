# Assessment and Stage 12A-3 endpoint preflight

## What is actually established

Stage 12A-2 is sealed and committed at `37f8b60`. Its final independent repeat
matched the saved campaign exactly. The seal, artifact hashes, source hashes
and regression evidence were rechecked on 2026-09-08: 20 campaign gates and
670 tests passed. This establishes reproducibility and bounded numerical
consistency for the stated supported-motion model. It does not establish that
a person can safely use the proposed mechanism.

The project contains useful individually tested components, but their presence
in the repository is not the same as their presence in one evolving physical
simulation. Stage 12A-2 still starts already attached and supported, uses a
reduced cable and fixed captured endpoints, and omits important rotor/housing,
electrical bus, attachment, environment and harness feedback.

## Uncertainties, in priority order

| Uncertainty | Why it matters | Evidence or action required |
|---|---|---|
| Constitutive laws disagree at slack pickup | Two individually passing components need not represent the same cable | Make the law explicit, compare slack/taut transitions, then run dynamic pickup convergence |
| Moving endpoint power and off-centre torque | A force at a harness eye also rotates the body; moving anchors exchange work too | Verify point velocity, body wrench and power transfer before connecting solvers |
| Distributed cable and payout are not integrated | Cable inertia, tension waves and transported strain energy can change peaks | Dynamic internal-node evolution; mass/material transport; timestep and mesh refinement |
| Guides and terminations still have separate models | Compliance, friction, contact and stored energy must feed back into the same state | Connect one interface at a time with off-switch and energy checks |
| Fault models are incomplete | Drive-command loss is not a disconnected DC bus; limiter screening is not slip physics | Independent motor rotor, bus/current/dump-load behavior and coupled fault scenarios |
| About 61 mm nominal overshoot | Correct bookkeeping does not guarantee useful control | Retune only after mechanics settle; test robustness rather than one trajectory |
| Harness/body and environment are simplified | Load distribution, pressure, collision and rotation may be wrong | Dynamic strap/contact and body-model refinement; physical rotor reaction loads |
| Hardware properties are unmeasured | An internally consistent model can still predict the wrong real mechanism | Measured dimensions, mass/inertia, cable force/strain/damping, friction, motor/ESC and thermal maps; held-out validation |

More tests cannot remove the last uncertainty without external evidence. A
smaller numerical residual cannot remove any omitted-physics uncertainty.

## Actions taken now

Added `stage12a3_endpoint_ports.py`, an isolated interface preflight, not a new
timeline solver. For each endpoint it accepts a rigid-body centre, linear
velocity, angular velocity and world-frame attachment offset. It calculates:

```text
point_position = body_center + attachment_offset_world
point_velocity = body_velocity + angular_velocity cross attachment_offset_world
torque_about_center = attachment_offset_world cross cable_force
force dot point_velocity
    = force dot body_velocity + torque dot angular_velocity
```

The attachment offset must be rotated by the owning body integrator as its
orientation evolves. This interface does not secretly prescribe that motion.

Both endpoints now have separately identifiable force, torque and work ports.
For the reduced massless connector their total force and total world moment
cancel. For a distributed cable, **the two endpoint forces need not cancel**:
the remaining force acts on the internal cable nodes. Dropping those internal
nodes while asserting equal endpoint tension would hide cable inertia.

The distributed wrapper evaluates the existing Stage 10A kernel with those
endpoint positions/velocities and checks the sum of endpoint work, internal
node work, elastic-energy rate and damping. It does not advance internal nodes
or implement payout, guides or dynamic terminations yet.

## Concrete discrepancy found

Consider a segment whose unstretched length is 1 m, endpoint separation is
0.9 m, separation speed is 2 m/s, axial rigidity is 100 N and dashpot coefficient
is 10 N s/m. These are toy numbers chosen to isolate the law, not proposed
hardware specifications.

| Force law | Predicted tension | Interpretation |
|---|---:|---|
| Old distributed kernel | 10 N | Positive dashpot force overcomes the negative trial elastic term while still geometrically slack |
| Current reduced kernel | 0 N | No tension until geometric slack is exhausted |
| New explicit `taut_only_candidate` | 0 N | Candidate distributed cutoff consistent with the reduced model's slack rule |

The old result is not an energy-creation bug: the force dissipates 20 W in
this example. That is precisely why an energy-only test cannot decide which
constitutive model is appropriate for a real slack rope.

The old law remains the default in the isolated distributed wrapper, so it is
reproducible. The candidate is opt-in and leaves the old taut-state forces
exactly unchanged. **Neither option has been enabled in the main timeline.**
The candidate must still survive dynamic slack pickup, event/timestep/mesh
checks and comparison with material evidence. Passing its algebraic checks
does not validate the dashpot approximation or its onset discontinuity.

## Verification performed

The preflight runner passes **51/51 tests**: 22 new endpoint tests plus the 29
existing Stage 10A tests. No failures, errors or skips; selected source hashes
are unchanged. The new checks include:

- 5,000 seeded moving/rotating reduced-endpoint states;
- 2,000 seeded distributed states, each evaluated under both force laws;
- force and total-moment balance, including off-centre eyes;
- power transfer between attachment points and rigid-body coordinates;
- translation, common velocity boost and rotation consistency;
- independent finite-difference potential-force and energy-rate checks;
- unchanged legacy nodal forces and exact taut-state candidate equivalence;
- slack-law disagreement, candidate slack cutoff and invalid geometry.

This is a targeted preflight regression, **not a newly completed full repository
regression or a Stage 12A-3 integration seal**. The 670-test full regression
belongs to `37f8b60`; the preflight adds new isolated code without changing any
of the sealed model files. The result artifact explicitly records
`timeline_enabled: false` and `stage12a3_complete: false`.
Historical timeline snapshots bind a broad source manifest, so even adding an
unused module changes their current-revision binding. Reproduce the exact
sealed Stage 12A-2 snapshot/campaign at `37f8b60`; do not rewrite its old hashes
to make a new revision appear identical. The preflight checks the old sealed
files individually to verify that none were modified.

## Required next steps

1. Build a fixed-material dynamic two-endpoint cable benchmark: internal-node
   masses and motion, moving boundary work, gravity, and slack pickup. Use the
   explicit two-law comparison to detect artificial preload or dashpot effects.
2. Establish timestep and mesh convergence against analytic small-amplitude
   limits and high-resolution transient references. Freeze error budgets before
   accepting a candidate; distinguish mesh-dependent dashpot calibration from
   actual material damping.
3. Add payout/retrieval with explicit cable mass, momentum and strain-energy
   flux. The Stage 12A-2 moving-length term must emerge from, or be replaced by,
   that transport model—not be added on top a second time.
4. Connect capstan, guides and dynamic terminations; verify interface work and
   reactions before enabling the new cable in the supported timeline.
5. Only then progress attachment/environment/supervisor feedback toward a
   continuous launch/capture/retrieval/fault-stop run. Keep electrical faults,
   harness fidelity and measured validation as explicit additional gates.

No hardware decision or user approval is needed to do steps 1–4 in simulation.
Unknown dimensions should remain inputs; model-law choices should remain
visible rather than being disguised as measured properties.

## Reproduce

```powershell
python simulation/scripts/run_stage12a3_endpoint_preflight.py
```

Evidence: `simulation/results/stage_12a3/endpoint_preflight/summary.json` and
`tests.log`. This report follows the [Stage 12A-2 report](stage-12a2.md).
