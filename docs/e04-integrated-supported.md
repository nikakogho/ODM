# E04 — reduced supported-motion integration

## Delivered model, and what the checkpoint means

The supported runtime now has independent motor/output rotor states after
disconnect, a local brake-on-disconnection interlock, finite line-inventory
bookkeeping, explicit traction validity checks, source-bound restarts, and
recorded 3D geometry. Connected dynamics are unchanged and tested for exact
agreement with the previous energy-port runtime at equal timestep.

This is an **implementation and bounded supported-case checkpoint**, not a seal
of the full launch-to-retrieval system. An asymmetric mounting case still needs
numerical refinement and does not achieve the requested motion. E06 owns the
refinement comparison; an accurate simulated failure is not a successful design.

Implementation: `simulation/src/odm_sim/e04_split_drive.py`.
Runner: `simulation/scripts/run_e04_campaign.py`.
Inputs: `simulation/scenarios/e02_supported_reference.json`.
Latest campaign: `simulation/results/e04-final/`.
Focused validation: `simulation/results/e04-release-focused-v2/` — 40 tests pass,
including 1,000 randomized split-rotor states, restart/tamper checks and the
independent audit tests. This count is not the full-repository regression.

## Mechanisms that share the evolving state

- Two articulated rigid bodies, their position/orientation/velocity, and the
  retained wall-support/contact model.
- Two tension-only elastic line/termination reductions, actual moving eyes and
  retained receivers; physical paid length changes with capstan transport.
- Motor current, connected drive mechanics, brake work, motor/ESC/battery heat
  and energy accounting; battery limits are checked rather than silently clipped.
- After clutch/limiter opening: separate motor and retained load-side inertias,
  zero-current command with residual current decay, local spring-brake torque
  rise, output transport and exact piecewise rotor work.
- Stored line = total available line minus paid line. Exceeding the finite
  modeled range stops the simulation; end-stop impact and winding geometry are
  not invented by this inventory identity.

The brake is downstream of the disconnect but may be upstream of the gearbox.
Its numerical port uses output-equivalent torque/inertia. See
[the brake topology and catalogue sanity check](e04-brake-candidate.md).
New provisional parameters are 0.06 kg·m² retained output-equivalent inertia,
30 ms local torque-rise time, and 144.256 Nm equivalent brake capacity.
The motor-side partition preserves total connected inertia 0.33 kg·m².

## Faults and failures discovered

1. **Axis identity:** the legacy state has no side field. Resolve identity from
   the owning world's actual axis objects; restore reconstructs that ownership.
2. **Geometry exporter:** the projectile position field is `p`, not `position_m`.
   Added an actual-geometry regression test. A separate inventory-field path
   error was also corrected and re-tested before the next campaign.
3. **Never-entered phases:** legacy minimum extrema can remain infinite.
   Export these summary fields as null with an explicit unobserved-field list,
   never zero. Physical frames and energy values must remain finite.
4. **Wrong disconnect stop strategy:** a central controlled motor stop is not
   enough when that motor has disconnected from the load. The exploratory
   central-only, 0.002 kg·m² case lost wall support and failed numerical gates;
   its 5.76 kN peak is diagnostic, not an accepted load prediction.
5. **Unrealistically small retained inertia:** the compact brake/gearbox-side
   topology has materially more inertia. A published brake example alone
   reflects to 0.0448 kg·m² at 16:1. Corrected the provisional partition and
   added a local interlock; both changes matter, so this is not a one-variable
   causal experiment.
6. **Unsynchronized reengagement:** explicitly rejected. No silent rotor-speed
   reset or disappearance of kinetic energy is allowed.
7. **Traction outside the assumed envelope:** explicitly rejected. The supported
   reduction cannot keep imposing no-slip transport beyond its friction limit.
8. **Asymmetric mounting:** raising one eye 20 mm triggers a body-tilt stop with
   the existing equal-tension controller. At 0.5 ms the accumulated interface
   mismatch is about 0.081 J, above the unchanged 0.02 J gate. Do not accept
   that trace's peak load until the E06 refinement check.

Earlier failed/exporter-only campaigns remain in the `e04-supported-campaign*`
and `e04-interlock*` result directories. The interrupted v3 exporter run has a
nominal file but no completed campaign summary; it is not a complete campaign.

## Main-case observations

Nominal 120 kg person + 40 kg equipment: about 0.497 m final rise for a 0.5 m
request, 803 N peak line load, 24.23 A peak phase current. The operating speed
is about 0.15 m/s, **not** the provisional 0.5 m/s architecture-screen target.
The selected runtime still demonstrates a short ascent, not a 16 m traverse.

Holding power loss, moving power loss, remote timeout and unexpected left clutch
opening are separate cases. A fault case is assessed for retained support and
stopping, not for reaching the original height command. The corrected clutch
case retains wall support and gives roughly 1.19 kN peak line tension with all
three energy gates passing at 0.5 ms; physical brake response is still unmeasured.

## Launch-track join contract and limits

The current supported initialization reconstructs a seated, load-ready state.
It does **not** consume a continuous launcher trajectory. The future join must
carry each projectile's position, orientation, velocity and angular velocity;
paid/stored line and rotor states; capture/keeper state; body pose/velocity;
battery/current/thermal state; clock, events and all energy ledgers. None may
be replaced by a fresh equilibrium when claiming end-to-end continuity.

Required remaining physics: launch routing and storage transitions, clutch
engagement work, housing angular-momentum reactions, slipping-capstan transport,
end-of-line impact, electrical disconnection/DC-bus transients/dump path, and
dynamic harness straps/pressure. Braking on the gearbox side does not protect
against gearbox or output-shaft failure. These are open model boundaries, not
physical construction instructions or authorization.

## Reproduce

From repository root:

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_e04_campaign.py --output simulation/results/my-e04
.venv-reports/Scripts/python.exe simulation/scripts/audit_e_series.py --campaign simulation/results/my-e04 --output simulation/results/my-e04-audit
```

The runner refuses an existing output directory and records source hashes,
input configuration, elapsed compute time, failures, frames and numerical gates.
Its successful exit means all cases executed, **not** that every design or
numerical acceptance check passed; inspect the separate audit.
