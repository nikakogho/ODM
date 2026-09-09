# R31 enabling audit — bought-component boundaries

Checked 9 September 2026. This is not the completed assembly dossier, a
purchase decision or a supplier-approved manufacturing drawing.

## Fixed motor identity, unresolved mechanical variant

The [manufacturer's 63100 page](https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w)
lists the 140 KV variant among multiple shaft choices. Published family data
include 4–14S (the 190 KV exception is 4–12S), 100 A maximum current, 1.4 kg
weight and 63 × 100 mm body dimensions. The stated 10 Nm maximum is short-time
(no more than 30 seconds), not a continuous torque rating. The page supplies
separate 8 mm round, 10 mm D and 10 mm round shaft drawings and a 140 KV curve.

Therefore the old proposed 8.00 mm input shaft / 30.00 mm length / 44.00 mm BCD /
10.00 mm pilot packet is **not approved manufacturing input** just because it
appeared in the Gemini notes. Motor KV/model does not identify the shaft
variant. Match the bought SKU and corresponding dimensioned drawing, then
measure/check tolerances before machining an adapter. The simulation can
continue with explicit variants; manufacturing compatibility stays unresolved.

The simulation's current 14S candidate is within the listed 140 KV family
voltage range. This does not independently validate winding temperature,
phase-current convention, cooling, duty cycle or the precise motor revision.
The catalogue's peak power cannot substitute for a continuous thermal model.

## Purchased controller and remote

`parts.md` records a Flipsky Dual 75100 Pro controller, VX1 Pro remote and
Bluetooth module. The exact controller board/SKU/firmware remain unconfirmed.
Do not substitute a single-channel 75100 manual or a Pro V2 listing and call
the electrical fault paths verified. Required correspondence includes battery
and phase-current limits, sensing, regeneration, failure/freewheel paths,
auxiliary power, connectors and actual remote-loss behaviour.

## Required vendor packet for an eventual candidate assembly

For every gearbox, bearing cartridge, brake, clutch/limiter, spool and mounting
adapter, record exact part/revision and dimensioned drawing, material/heat
treatment, fit/tolerance, rated/static/peak torque, speed, dynamic energy,
thermal duty, backlash, radial/axial loads and inertia. Tie the delivered shaft
and flange geometry to the same revision as the ratings. Include quantity,
quotation date/currency, tooling/setup costs, shipping and exclusions.

Custom machining capability alone does not establish torque/fatigue capacity,
brake friction performance or application suitability. A PDF output-shaft
drawing is necessary but not a complete compatibility/strength dossier. No
vendor was contacted and no price or manufacturability confirmation has been
invented. R31/R32 remain open for the complete proposed design.
