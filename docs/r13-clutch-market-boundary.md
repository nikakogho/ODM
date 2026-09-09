# Positive-clutch model versus market evidence

Checked 2026-09-09. This is enabling research for R13/R31, not a completed R31
parts dossier, a purchase decision, or a physical-use authorization.

Warner Electric's *Clutches and Brakes*, P-7097-WE-A4 (6/23), page 4, distinguishes
tooth engagement at synchronism from friction engagement with relative speed.
It requires peak/shock loads to be considered and explicitly excludes tooth
devices from lifting motion. Consequently this catalogue's tooth products are
not accepted candidates for our lifting load path merely because nominal torque
looks sufficient. This is a manufacturer application restriction, not a claim
about UK law or a universal theorem about every custom coupling.
[Official catalogue](https://www.warnerelectric.com/-/media/Project/Altramotion/shared/files/Literature/brand/warner-electric/catalogs/mcc-p-7097-we-en-a4.pdf?rev=3815010be7324b9b8ee47ad17a0fd2ee).

Mayr's ROBATIC page describes an energized-to-engage friction coupling which
separates when de-energized. It therefore does not substantiate our proposed
positive, mechanically bistable clutch. Substituting it would require a changed
power-loss model and independently verified load-holding path, not a parameter
rename. No application suitability, cost or vendor confirmation has been
established for this project.
[Official ROBATIC description](https://www.mayr.com/en/products/more-products/robatic~1964).

## Design obligations retained

- The reduced tapered-clearance/double-well reference is a mathematical model,
  not a manufactured tooth geometry. Its 169 Nm transient is a modeled demand,
  not a strength rating.
- Establish actual flank/chamfer geometry, backlash, material, tooth load sharing,
  axial friction, fatigue/impact limits and actuator force/speed before claiming
  correspondence to a real coupling.
- Verify the selected brake remains connected to the supported load in every
  clutch/limiter state; where it does not, the joined model must expose the
  resulting failure, not assume holding.
- A friction-clutch or revised disconnect architecture is a possible design
  study, not yet a selected replacement. It must be compared with the original
  generic model, including launch payout, regeneration, power/command loss,
  independent holding, wear, residual drag and thermal behavior.
- Public catalogue availability does not establish low cost, manufacturability
  of a custom bistable mechanism, or approval for supporting a person. No vendor
  has been contacted and no hardware has been ordered.
