# Contact-assisted architecture decision — prospective contract

User direction, 23 October: prioritize contact-assisted climbing for people
throughout 60–120 kg. No equipment-mass or price ceiling was chosen. The old
40 kg aspiration is therefore a reported tradeoff, not a rejection criterion.
This is the next N02/N11 design decision, not a new numbered programme.

## Question and reused model

Can changing the cable pickup make the existing reduced continuous ascent
compatible with a lower-body wall contact, rather than requiring a torso pad
or an artificial free-suspension frame?

Reuse E02 initialization and E04 SplitWorld without changing their equations.
Compare three geometries: original pickup; both eyes 100 mm towards the wall;
both eyes 100 mm towards the wall and 100 mm higher. The increments are
prospective concept coordinates, not manufactured fairlead locations.
All use the same 66.743 kg carried-load subtotal from the current N10 package.
The E04 articulated mass distribution, 16:1 traction drive, input-side holding
brake, 30 mm capstan and assumed tail tension remain an explicit alternative
architecture. This does NOT import the N10 winding hardware, its geometry,
its mass tensor, or its launch qualification into E04. Holding the carried
mass constant makes the load-path comparison fair; it is not a BOM for E04.

Reference: the 73.135 kg N11 candidate remains preserved. Its added structure
is not required by assumption for contact-assisted motion, nor declared
unnecessary for an eventual design. No component or fitted harness is selected.

## Scenario and acceptance before results

- One uninterrupted, preattached 0.5 m ascent, controlled stop and brake hold;
  no launch claim, no state resets during the run, existing controller speed.
- Screen geometry at 60, 90 and 120 kg. Advance any useful geometry through
  60, 70, 80, 90, 100, 110, 120 kg. This is sampled coverage, not proof about
  every real person or every mass between samples.
- Continuous dynamics must finish without an unexpected fault, final rise
  error <=10 mm, overshoot <=75 mm, final speed <=15 mm/s, final angular
  speed <=30 mrad/s. Retain original electrical/line/contact fault guards.
- Existing numerical budgets: body residual <=0.001 J, rotor residual
  <=1e-8 J, interface mismatch <=0.02 J. Compare 0.5/0.25 ms at 60/120 kg
  for the selected geometry: final rise difference <=2 mm and peak tension
  difference <=2 N; outcomes must agree. Failure remains failure.
- Ground and brace reactions must be zero during ascent. Audit actual saved
  contact normal and centre of pressure. The original model has a commanded,
  bounded wall-pad centre of pressure, not feet, frictional gait or skin.
- A deliberately declared *foot-region necessary screen* is wall centre of
  pressure 0.40–1.10 m below whole-system COM. Also report required COM-relative
  contact height continuously rather than hiding failure behind one Boolean.
  Being inside this band does not implement feet, establish reach/fit, or
  establish allowable anatomical loads. Geometry/stance variation remains open.
- Evaluate moving power loss and remote loss at 60/120 kg if nominal cases
  survive. Success means the existing fault-held state and <=150 mm descent,
  not reaching the commanded height. No gearbox-break/fall-arrest claim.
- No mass/cost pass; report carried mass and unpriced/unmodelled interfaces.

## Effort and stopping

10 minutes per case, 30 minutes for the initial investigation. Use targeted
controls for the new comparison/audit tooling. Do not add a contact solver,
flexible frame, finer rope mesh, or another brake thermal model to rescue it.
If no candidate survives the necessary contact screen, report the geometry
conflict and stop expensive integration. If one survives only the ideal pad
model, identify the physical contact/load-path implementation as the next
decision; do not call it a working wearable.

Preserve all prior receipts and failed gates. Existing N11-S2/S3 are neither
passed nor erased by this narrower, user-prioritized branch.

## Bounded follow-up declared after the first comparison

The 100 mm and raised-100 mm candidates both fail initialization at 60/120 kg.
The independent initial whole-body statics sweep (`contact-first-statics-v1`)
finds 65–80 mm shifts put required contact inside both the declared foot band
and existing pad range for all 61 integer masses. Test the interior 75 mm
coordinate at 60/120 kg once, without changing the contact/controller equations
or numerical limits. A static necessary screen is not a settled articulated
equilibrium. If this also fails, stop pickup-only dynamic tuning.

The original pad-supported baseline survives at both endpoint masses. Check
its intermediate masses and endpoint refinement/faults as a *torso-pad assisted
concept*, with its failed feet-only screen retained. This quantifies what is
already feasible in the reduced model; it does not select a torso pad or
establish a fitted contact mechanism. Initial screening used endpoints first
to avoid expensive intermediate runs on already rejected geometries.
