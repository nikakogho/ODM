# N10 runtime gap audit — ahead-of-integration work

N10 is not complete. The historical N09 direct-route evidence retains its
original source snapshots. Current core changes invalidate old restart sources;
old evidence is not rewritten or presented as a current-runtime pass.

## Already owned in the selected runtime

- Motor current/inductance, bus capacitance, battery source/resistance and OCV;
  BMS opening, dump resistor and isolated-current snubber paths.
- Elastic gearbox mesh and its damping; motor and output viscous losses.
- Separate clutch/brake slip heat, actual capacity selection and zero-slip join.
- Finite-guide sliding/bearing heat and strain-viscosity/air losses.
- Stored-helix, dry drum and traverse-screw inertia, including the screw when
  the motor is disconnected. An isolated motor is not an inertia-free spool.

These do not establish actual parameter values, temperatures or part ratings.
Existing N05/N06/N07 reduced witnesses and the N09 direct geometry differ.

## Concrete joins still required

1. **Load-dependent gearbox and screw losses:** reuse the passive loss form,
   apply it before mode/reaction selection in the common physical force path,
   and retain separate gear/traverse heat owners. The old `gear_load_loss.py`
   indexes a different state layout and cannot simply wrap the current model.
   `n10_drive_loss.py` is a sign/power-checked primitive only, not an integration
   pass. Gear torque acts on the output-gear coordinate; screw torque acts via
   its actual 22:20 phase derivative on the paid-length coordinate. Never use
   the vertical-travel effective radius for this material/shaft conversion.
2. **Backlash/compliance:** replace only the selected mesh energy/force pair
   with a declared dead-band law where required. Mechanical RHS, reaction
   selection, ledger, solver derivatives and restart must share that law.
3. **Thermal owners and cooling:** generated-heat counters already enter the
   global ledger. Temperatures and exported cooling must partition that heat,
   not add it to the energy account a second time. Add measured/provisional
   thermal masses, cooling and ambient inputs with explicit bounds; do not
   infer safe temperature or fade from a short cold run.
4. **Actual actuator paths:** brake release supply, opening/closing delay,
   force/temperature-dependent capacity and failed actuation. Apply them to
   mechanics, including power loss, rather than changing only a status label.
5. **Qualification:** four-quadrant power, zero command versus disconnection,
   full/depleted battery regeneration, dump open/short, hot/weak/slow brake,
   repeated thermal duty and actual descent/stop outcomes. No heat reset at
   a phase boundary; restart every added state and thermal/actuator memory.

The N09 bounded comparisons have finished. N10A now joins the loss primitive
to actual forces, selection, heat and restart; see
[the integration checkpoints](n10-common-runtime-checkpoints.md). The remaining
items stay open. No physical testing, ordering or human-use claim is authorized.
