# Stage 9B-2 — static yoke hardware detail and structural screen

## Decision

**Development gate passed: 16/16 model checks, 23/23 focused tests and 368/368
full repository tests.** The
candidate is now an explicit static hardware assembly rather than the massless
rigid envelope used by Stage 9B-1. It uses two welded square-tube side frames,
two removable bolted crossbars, double-shear cable clevises, smooth cable pins,
and wide removable webbing bars. All dimensions and properties remain editable
scenario inputs.

The full regression completed in `983.048 s`. Passing this gate is not a build,
wear, lifting or human-safety result. Body motion remains exactly zero and all
older motion results remain stale because the physical cable eyes have moved.

The canonical result is
`simulation/results/stage_09b2/candidate_demountable_s355_yoke_static_hardware_3d`.

## What we now have

The candidate is intentionally conventional and fabricable by an ordinary
steel fabrication shop:

- two welded side frames made from nominal `25 x 25 x 2 mm` S355J2H square
  hollow section;
- a removable front and rear crossbar so the structure is not a permanently
  closed cage;
- one `66 x 66 x 6 mm` end plate and four M8 property-class 8.8 bolts at each
  crossbar end;
- two `6 mm` lugs and one smooth `12 mm` shoulder pin at each cable eye;
- two `6 mm` lugs and one smooth `20 mm` crossbar at each 45 mm webbing eye;
- explicit nominal holes, gaps, edge distances, tool clearance, manufacturing
  ranges and an assembly sequence;
- a 22-member, 16-node linear 3D frame model with axial, two-axis bending,
  torsion and six degrees of freedom per node;
- separate member yield, Euler buckling, nominal fatigue-range, perimeter-weld,
  flange-bolt, plate-bearing, lug and pin screens;
- a calculated modeled hardware mass rather than a massless frame.

The nominal cable-eye halfspan is now `355 mm`. The fit/tolerance screen spans
`350–360 mm`. This is another explicit geometry change that Stage 9B-3 must
use when motion is reintroduced.

## Why this candidate is feasible in principle

The section and processes are not exotic. ArcelorMittal lists EN 10219
S355J2H square hollow sections beginning at `25 x 25 mm`, with walls beginning
at `2 mm`, and cut-to-length stock is a normal supplier request
([manufacturer range](https://tubular.arcelormittal.com/sites/default/files/2023-12/condesa_fabril_-_es.pdf)).
SSAB publishes `355 MPa` minimum proof strength for 2–2.99 mm S355J2H wall
and EN 10219 dimensional tolerances
([material data](https://www.ssab.com/en-gb/brands-and-products/ssab-domex/product-offer/tube-double-grade)).
The steel elastic constants use the SSAB hollow-section handbook values of
`E = 210 GPa`, `nu = 0.3`, and `7850 kg/m3`
([engineering handbook](https://www.ssab.com/-/media/files/en/infra/news-and-articles/ssab-domex-tube-structural-hollow-sections-en-1993-handbook.pdf)).
The property-class 8.8 fastener inputs use the ISO 898 values summarized by
Bossard: nominal `640 MPa` 0.2% proof strength and `580 MPa` proof stress
([fastener data](https://media.bossard.com/ro-en/-/media/bossard-group/website/documents/technical-resources/en/f-004-en.pdf)).

These sources establish that the material families and stock forms exist. They
do not select a supplier, certify a welded assembly, or prove that a particular
online listing has the claimed material.

## Structural model and its checks

The external cable and webbing forces come from a fresh Stage 9B-1 static
solution at the new halfspan. A 3-2-1 constraint removes only the frame's six
free rigid-body modes. Because the applied loads are self-equilibrated, those
artificial constraints should carry no physical load. Across the whole load
campaign their largest numerical force and moment reactions are approximately
`1e-11 N` and `2e-11 N m`.

Each beam end reports axial force, two-axis shear, torsion and two-axis bending.
The member screen combines axial plus bending normal stress and shear plus
torsional shear into nominal von Mises stress. It uses a factor of `2.0` against
the material yield input. Euler buckling is screened with a pinned effective
length and another factor of `2.0`; using every axial-force magnitude as though
it could be compression is conservative for this static screen.

The solver has independent analytic tests for:

- axial extension `delta = F L / EA`;
- cantilever tip deflection `delta = F L^3 / 3EI`;
- rotation invariance of a square-section beam;
- exact linear load scaling;
- rejection of a singular disconnected mechanism.

The complete 368-test run also reran every earlier launcher, receiver,
controller, drivetrain, cable, 1D/2D/3D body, supported-motion, Stage 9A,
Stage 9B-0 and Stage 9B-1 test against the new checkpoint and artifact hashes.

## Nominal inherited 160 kg static case

| Quantity | Result |
|---|---:|
| Maximum cable load | `807.6 N` |
| Maximum webbing-branch load | `581.4 N` |
| Member yield utilization | `11.2%` |
| Euler buckling utilization | `1.4%` |
| Nominal weld-group utilization | `8.9%` |
| Removable-flange utilization | `1.8%` |
| Maximum elastic displacement | `0.152 mm` |

## 27-case load stress campaign

Independent left and right cable multipliers `0.8 / 1.0 / 1.2` are crossed
with overall development multipliers `1.0 / 2.0 / 2.5`. The last multiplier is
an explicit simulation stress envelope, not a code safety factor and not a
dynamic shock prediction.

The governing case is `1.2 x` on both cables combined with `2.5 x` development
load:

| Quantity | Worst result |
|---|---:|
| Cable load | `2422.8 N` |
| Webbing-branch load | `1744.2 N` |
| Member yield utilization | `33.5%` |
| Euler buckling utilization | `4.3%` |
| Weld-group utilization | `26.6%` |
| Flange utilization | `5.3%` |
| Maximum elastic displacement | `0.528 mm` |

At the unamplified operational load level, the largest nominal member and weld
stress-range usages are `29.7%` and `23.6%` of an editable `80 MPa` reference.
That is only a nominal zero-to-maximum fatigue screen. It is not a qualified
weld-detail category, a weld-toe hot-spot result, or a life prediction.

## Manufacturing, interface and assembly stress campaigns

The worst load pattern is rerun for all 27 combinations of:

- tube outside width `24.5 / 25.0 / 25.5 mm`;
- tube wall `1.8 / 2.0 / 2.2 mm`;
- plate thickness `5.7 / 6.0 / 6.3 mm`.

The resulting worst values are:

| Screen | Utilization |
|---|---:|
| Member yield | `37.8%` |
| Euler buckling | `5.0%` |
| Perimeter weld group | `30.5%` |
| Four-bolt crossbar flange | `5.3%` |
| Cable pin/lug | `18.8%` |
| Webbing bar/lug | `8.8%` |

The minimum provisional termination-capacity margins are `4.95x` for the cable
eye and `5.73x` for the webbing loop. Those capacities are required supplier or
test inputs. They are not properties of selected products because no products
have yet been selected.

Hole tolerances produce `0.3–0.7 mm` diametral pin clearance. The cable clevis
has `2.0 mm` side clearance per side; the webbing interface has `2.5 mm`; and
the flange leaves `9.5 mm` nominal radial tool clearance.

## Geometry clearance campaign

The 27 geometry cases cross fit scale `0.90 / 1.00 / 1.10`, halfspan
`350 / 355 / 360 mm`, and a conservative `0 / 1 / 2 mm` fabrication-position
deduction. The maximum tube size is used.

| Clearance | Worst result | Gate |
|---|---:|---:|
| Tube-member surface to body proxy | `19.9 mm` | `15.0 mm` |
| Hardware-interface envelope to body proxy | `16.0 mm` | `15.0 mm` |

The interface clearance has only `1.0 mm` of modeled development margin over
its gate. Exact body, harness, flange and fastener envelopes must therefore
replace these provisional dimensions; this is not generous packaging margin.

## Cost, simplicity and mass criticism

This concept favors ordinary tube, laser-cut plate, simple jigs, perimeter
welds and standard fastener sizes. That makes it relatively cheap and easy to
quote from a competent fabricator. The price of that simplicity is mass:

| Mass contribution | Estimate |
|---|---:|
| Tube | `5.95 kg` |
| Four flange plates | `0.82 kg` |
| Cable lugs | `0.27 kg` |
| Webbing lugs | `1.23 kg` |
| Pins and webbing bars | `1.27 kg` |
| Total modeled yoke hardware | `9.54 kg` |

That is too heavy to call a final wearable design. The large static margins
show that a later optimization study can investigate fewer members, smaller
sections, lighter interfaces or a different architecture. Stage 9B-2 keeps
this conservative steel structure as a known, easily fabricated baseline; it
does not freeze it as the final purchase.

## What remains unknown

- exact rolled corner radii and certified section properties;
- shell/local buckling, weld residual stress and local tube-wall failure;
- weld-toe fatigue, qualified WPS, welder qualification and inspection plan;
- bolt preload, flange separation/prying, loosening and locking-device details;
- selected shoulder bolts, bearings/bushings and captive-retention features;
- selected cable eye/thimble/splice and its bend/cycle test evidence;
- selected harness, webbing, stitch pattern, adjuster and loop efficiency;
- real body and harness geometry, soft-tissue contact and clothing;
- dynamic shock, snag, slack pickup, cable whip and changed-geometry motion;
- backup/fall-arrest/rescue systems and every human-use or regulatory question.

## Next approval gate

Stage 9B-3 should reintroduce the changed yoke into the coupled 3D simulation.
It must begin with supported zero-motion and infinitesimal-step reductions,
then rerun energy, momentum, force/moment, controller, fault and timestep
checks. It must use the new `355 mm` nominal cable-eye halfspan and the modeled
`9.54 kg` yoke mass/inertia input. It may not continue the old moving state as
though the cable pickup point and hardware mass had not changed.

Stage 9B-3 is not started until this stage is approved.

## Reproduce

```powershell
python simulation/scripts/run_stage_09b2.py
python -m unittest simulation.tests.test_stage09b2_static_yoke_hardware_3d -v
python -m unittest discover -s simulation/tests -v
```
