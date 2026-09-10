# R19/R20 separate chassis and preliminary straps

Checkpoint scope: **enabling experiment; R19 and R20 remain open**.

The winding carrier may now be a separate 40 kg equipment chassis. An optional
120 kg rigid person has independent translation and rotation; its mass is not
silently attached to the chassis inertia. Each spring/strap endpoint is editable
in its body's local coordinates. Four tension-only spring/dampers provide a
first dynamic load-sharing fixture. The original optional ideal articulated
joint remains available but is not being relabelled anatomical harness contact.

## Verified results

- `work/r19-harness-tests-v1`: 46 experimental tests passed, unchanged source
  manifest, no failures/errors/skips. Six new tests cover independent inertia,
  attachment Jacobians, force transfer, dynamic energy/momentum, reference versus
  compiled equivalence, and invalid inputs.
- Free 0.2 s fixture: 2,000 steps at 100 microseconds; maximum energy discrepancy
  4.2364e-7 J, momentum error 3.96e-14 kg m/s, angular-momentum error 1.80e-13
  kg m2/s, zero projection work.
- Half-step fixture: 4,000 steps; maximum energy discrepancy 1.1421e-7 J.
- Matched saved times: maximum coordinate difference 9.413e-10 (m or rad by
  component), rate difference 2.650e-7 (m/s or rad/s). Frozen limits were 1e-5
  and 1e-3 respectively. See `work/r19-harness-comparison-v1`.

Both cold-start runs took under a minute, including about 34 s compilation.
The plot is rendered from saved coordinates and actual attachment mappings.

## Interpretation and omissions

The initially stretched straps pull the bodies together. They become slack;
heat stops accumulating and the bodies continue coasting. This is the expected
free-space result, **not** a settled harness fit. There are no body surfaces or
collision forces in this fixture. In particular, it must not be used to approve
the geometrical overlap that would occur in a longer run.

The fixture has no gravity, external receiver, lifting, routing/sliding over a
body, anatomical pressure, strength/fatigue model or measured strap properties.
The cable EA=100 N is deliberately soft in this enabling test; it is not the
real-cable campaign. Purchased motor identity is unchanged. Geometry, inertia
and strap properties are provisional explicit inputs, not measurement claims.

## Continuation contract

`scripts/variational_restart.py` separately preserves complete model, springs,
hybrid mode/event history, physical heat, projection ledger, original energy
reference, timestep and future command/isolation schedule. It binds source and
runtime versions and rejects duplicate keys, changed sources, unknown fields,
missing ledgers and malformed commands. Four focused restart tests passed.
This is a JSON continuation contract; a complete event-aware runner is still
needed before claiming an end-to-end restart seal.
