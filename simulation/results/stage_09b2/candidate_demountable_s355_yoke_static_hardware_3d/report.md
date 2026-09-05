# Stage 9B-2 static yoke hardware report

- Development acceptance: **PASS (16/16)**
- Candidate: **two welded 25x25x2 mm S355J2H side frames + removable front/rear crossbars**
- Body/runtime advance: **NO**
- Hardware predictive: **NO**
- Motion, support release, build or human-use authorization: **NO**

Stage 9B-2 asks whether one explicit, editable hardware layout survives a transparent linear-static development screen and can be assembled in principle. It does not establish a certified structure, a selected harness/termination, or dynamic safety.

## Physical candidate

- Two welded square-tube side frames carry the cable and four webbing eyes on each side.
- Front and rear square-tube crossbars are removable. Each end uses a 66x66x6 mm flange with four M8 property-class 8.8 bolts on a 39x39 mm pattern.
- Each cable eye uses a double-shear 6 mm plate clevis and a smooth 12 mm shoulder pin.
- Each 45 mm webbing loop passes around a removable smooth 20 mm crossbar between two 6 mm lugs.
- Modeled tube length: `4.118 m`; estimated modeled yoke hardware mass: `9.54 kg`.

The mass is a real design warning: the candidate is cheap and conventional to fabricate, but it is not yet weight-optimized. It is a structural baseline, not a final wearable form.

## What the structural model does

The solver is a welded-joint 3D Euler-Bernoulli beam model with six degrees of freedom per node: axial extension, bending about two axes and torsion. A 3-2-1 constraint removes only the six rigid-body modes. The applied cable and webbing loads are self-equilibrated, so those artificial constraints must carry approximately zero reaction; that is separately gated.

Member stress combines axial + bending normal stress and shear + torsional shear into a nominal von Mises value. Euler buckling uses a conservative pinned effective length. Welds, bolted flanges, lug bearing/net-section/shear-out and pin double shear/bending are screened separately.

## Nominal 160 kg inherited static case

- Cable load: `807.6 N` per most-loaded side.
- Webbing branch load: `581.4 N` maximum.
- Maximum member yield utilization: `11.2%` using the editable 2.0 development factor.
- Maximum member buckling utilization: `1.4%`.
- Maximum elastic displacement: `0.152 mm`.
- Maximum nominal weld-group utilization: `8.9%`.
- Maximum removable-flange utilization: `1.8%`.

## 27-case static load campaign

The campaign crosses independent left/right cable multipliers `0.8/1.0/1.2` with overall static development multipliers `1.0/2.0/2.5`. The overall multiplier is a deliberate stress envelope, not a standard-defined safety factor or a dynamic shock model.

- Worst case: left `1.2x`, right `1.2x`, development `2.5x`.
- Maximum cable/webbing load: `2422.8 / 1744.2 N`.
- Member yield/buckling utilization: `33.5%` / `4.3%`.
- Weld/flange utilization: `26.6%` / `5.3%`.
- Maximum elastic displacement: `0.528 mm`.
- Operational nominal member/weld fatigue-reference utilization: `29.7%` / `23.6%`.

The fatigue comparison is only a zero-to-maximum nominal stress-range screen against an editable 80 MPa reference. It does not model weld-toe hot spots, a qualified detail category, crack growth or real cycles.

## 27-case manufacturing campaign

The worst load pattern is rerun across 24.5/25.0/25.5 mm tube width, 1.8/2.0/2.2 mm wall, and 5.7/6.0/6.3 mm plate thickness.

- Worst member yield/buckling utilization: `37.8%` / `5.0%`.
- Worst weld/flange utilization: `30.5%` / `5.3%`.
- Worst cable/webbing pin-lug utilization: `18.8%` / `8.8%`.
- Minimum provisional cable/webbing termination capacity margin: `4.95x / 5.73x`.

Those two termination capacities are required input ratings, not measured properties of selected parts. Procurement must replace them with traceable product and termination test data.

## 27-case geometry and assembly campaign

The clearance campaign crosses body/harness fit scale `0.90/1.00/1.10`, cable-eye halfspan `350/355/360 mm`, and a conservative `0/1/2 mm` fabrication-position deduction. Tube width is fixed to the maximum tolerance size.

- Minimum member surface clearance: `19.9 mm`.
- Minimum hardware-interface envelope clearance: `16.0 mm`.
- Cable/webbing pin-hole diametral clearance ranges: `0.3-0.7 mm` / `0.3-0.7 mm`.
- Cable/webbing side assembly clearance: `2.0 / 2.5 mm` per side.
- Minimum flange tool radial clearance: `9.5 mm`.

## Acceptance checks

- [x] `sealed_stage09b1_dependency_is_fresh_field_exact_and_passed`
- [x] `static_gate_does_not_advance_or_change_parent_runtime`
- [x] `all_numeric_hardware_inputs_have_declared_provenance`
- [x] `free_body_loads_and_artificial_support_reactions_close`
- [x] `member_nominal_yield_and_euler_buckling_screens_pass`
- [x] `operational_nominal_member_and_weld_group_fatigue_range_screens_pass`
- [x] `continuous_perimeter_weld_group_screen_passes`
- [x] `removable_crossbar_flange_bolt_and_plate_screen_passes`
- [x] `cable_and_webbing_pin_lug_screens_pass`
- [x] `termination_capacity_inputs_have_development_headroom`
- [x] `elastic_deflection_stays_inside_development_limit`
- [x] `fit_geometry_and_fabrication_clearance_sweep_passes`
- [x] `pin_hole_clearances_and_interface_gaps_are_assemblable`
- [x] `load_and_manufacturing_campaigns_are_complete`
- [x] `connector_relocation_remains_explicit_and_old_motion_stays_stale`
- [x] `hardware_prediction_motion_support_release_and_human_use_remain_prohibited`

## What is still absent

- nonlinear large-deflection shell or solid finite-element behavior, local weld-toe stress concentration and residual welding stress
- code-qualified fatigue detail category, welded hot-spot stress, crack growth, corrosion or impact damage
- bolt preload scatter, slip-critical friction, prying, thread-root fatigue, loosening, locking-device reliability or flange contact separation
- selected cable termination product, splice efficiency, thimble contact, cable bend fatigue or supplier proof-test data
- selected harness product, webbing weave, stitch pattern, buckle, adjuster, loop efficiency, creep, wear, moisture or temperature data
- finite-width body contact, soft tissue, clothing, comfort, injury or human acceptance criteria
- dynamic shock, snag, slack pickup, whipping, body motion or support release with the relocated cable eyes
- manufacturing quality system, welder qualification, NDT acceptance, exact stock certificate, procurement order code or cost quote
- independent backup or fall-arrest path, rescue behavior, regulatory compliance, hardware rating or human-use approval

## Decision boundary

The candidate passes this development screen, but the result is intentionally conditional. Exact rolled-section properties, joint geometry, a qualified weld procedure and fatigue detail, selected cable/webbing terminations and real proof/cycle tests are still required. Stage 9B-3 may begin only after approval and must rerun the coupled motion with the final 355 mm nominal cable-eye halfspan; the old motion checkpoint remains stale.
