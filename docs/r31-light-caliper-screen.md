# R31: lighter direct-drum caliper screening

Read-only manufacturer review, 21 September 2026. No purchase, inquiry,
selected assembly or change to an existing simulation is implied.

The [Branham PFS47 product page](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series)
lists spring application, pneumatic release at 85 psi, and 465 lbf tangential
force at zero pad wear. PFS47AF is displayed at $677.28 before delivery/tax;
that is a website price, not a quote or a low-cost-system conclusion.
The [PFS brochure](https://info.wcbranham.com/hubfs/Advanced_Content/PFSBrakesBrochure_99909PFS_FA_Web.pdf)
lists 2.49 kg per caliper, versus the earlier Mayr screen's 19.2 kg unit.
It limits intended use to intermittent emergency stopping/holding and asks
for factory consultation for cyclic use. It does not qualify routine slipping.

The [dimension drawing](https://cdn.wcbranham.com/files/PFS47_Series_DimPrint021709.pdf)
specifies braking radius = disc radius minus 0.870 inches. Its total-pad-wear
table gives 465, 387 and 309 lbf at 0, 0.06 and 0.12 inches respectively.
Using that radius, not the outer disc radius, gives this **calculated** screen:

| Total pad wear | 8-inch disc torque | 10-inch disc torque |
|---|---:|---:|
| 0 | 164.44 N m | 216.98 N m |
| 0.06 in | 136.86 N m | 180.58 N m |
| 0.12 in | 109.28 N m | 144.19 N m |

Thus an 8-inch configuration exceeds the assumed 150 N m only when fresh;
at 0.12-inch wear it is even below the recorded approximately 109.5 N m hold.
The 10-inch version also drops below 150 N m at that wear. These are nominal
catalogue calculations, not minimum-torque guarantees or allowable wear limits.

## Assembly feasibility remains open

The caliper is only part of the system. Discs/hubs, reaction mounts, air supply,
regulator, valves, hoses, release sensing, guarding and wiring add mass/cost.
Loss-of-pressure application does not itself qualify response time, leakage,
stuck valves, pad friction, contamination, fatigue or emergency stopping heat.
The drawing's release volume is 10 cubic inches per caliper; no complete
air-system sizing or pressure-vessel design is established here.

As an explicit illustrative mass calculation, two solid 10-inch, 0.156-inch
steel discs at assumed density 7850 kg/m3 weigh 3.15 kg before hubs. Two
calipers plus those discs add about 8.13 kg. With the earlier 22.56 kg gearbox/
limiter pair, this leaves only about 9.31 kg of the assumed 40 kg allowance
for everything else. This is a screening lead, not a demonstrated feasible BOM.

The [tested torque/wear screen](r31-caliper-numerical-screen.md) and
[coupled mass/drivetrain envelope](r32-combined-caliper-envelope.md) now add
nominal parameter screening. Next: release-system mass and timing sensitivity,
and a complete component layout. A custom alternative
must meet the same quantified requirements; being custom is not evidence that
it is cheap, light or reliable.

## Source receipt

Downloaded originals: `work/r31-light-caliper-source-v1`.
Drawing SHA256 `aab979f2cbe19bd3506f880f8900d7efe208914e53855ca17ed0a679e1b230ba`;
brochure SHA256 `a41aa802435495f45990ecf521e19d3deb48e451a59ab7c354cdc1115173b4fb`.
The complete drawing and brochure printed page 7 were rendered and visually
checked. Browser PDF screenshots timed out; local Poppler rendering worked
despite an AutoCAD character-collection warning. The torque/wear columns,
radius offset, pressure/volume and mass labels were legible in the render.
The drawing is dated 2009; current configuration must still be confirmed.
