# N09 physical spooling-route review

The current fixed outlet is not an acceptable complete winding arrangement.
This is a design gap, not a failure of the qualified short guide contact test.
The latter remains valid only for its explicitly imposed inlet boundary.

## Exact geometry screen

`scripts/n09_spool_route.py` solves both cylindrical tangents to an external
guide in an arbitrary coordinate frame. It checks finite geometry and rejects
an outlet inside the winding cylinder. Four tests cover 100 seeded rotated
geometries, both tangent branches, direct torque, rigid-transform covariance,
force balance and axial virtual work. No dynamic solver or empirical friction
law is added.

`python -m work.n09_spool_route_screen` produces the source-bound V1 receipt
in `work/n09-spool-route-screen-v1` (use a fresh folder for reproduction).
It sweeps 65 annular radii and 65 pickup locations across the usable width,
at the present total installed weight, approximately 1,631 N.

| Fixed-guide geometry | Worst fleet angle | Largest zero-fleet axial torque overestimate |
|---|---:|---:|
| Current outlet | 58.04 deg | 39.45 N m |
| Centred, 0.10 m radial lead | 33.83 deg | 14.20 N m |
| Centred, 0.30 m radial lead | 11.01 deg | 1.54 N m |
| Centred, 0.60 m radial lead | 5.49 deg | 0.39 N m |
| Centred, 2.40 m radial lead | 1.37 deg | 0.024 N m |

The torque column compares actual instantaneous `T R cos(fleet)` with `T R`;
it is not an endpoint-force or mission-error bound. The radius sweep is the
existing continuous-annulus approximation, not a demonstrated winding pattern.
The dimensions of the omitted span vary; assigning it zero length, mass and
work is not automatically justified by the small rope mass.

Manufacturer guidance independently supports treating this as a real problem.
[Ingersoll Rand's fleet-angle guidance](https://liftingsolutions.ingersollrand.com/en/resources/winch-selection-support/fleet-angle-calculations/)
gives 1.5 degrees for smooth and 2 degrees for grooved **wire-rope** drums.
Those figures are not imported as a universal synthetic-rope limit.
[LEBUS describes levelwinders](https://lebus-germany.com/en/quality-products/)
for excessive fleet angles, including steel and synthetic ropes; its
existence does not establish compact component dimensions, price or suitability
for this machine. Sources checked 29 September 2026. No vendor was contacted.

## Bounded design decision

Reject the current fixed outlet as an unqualified complete spool connection.
Do not reject the common dynamics runtime or restart the whole project.
Do not choose a 2.4 m fairlead boom merely to make the fleet angle look good:
it defeats the compact-package objective even though that objective lacks a
hard user-approved box dimension.

Proceed with an explicitly moving, mechanically phased level-wind candidate
inside the existing winding-drum architecture. A 115 mm usable traverse with
a guide tracking the drum pickup can remove the incoming axial fleet angle.
It does **not** remove the transverse load from the next span to a fixed outlet.
The diagnostic with a 150 mm incoming radial lead and a following fixed point
at 400 mm radial distance gives up to 786 N carriage axial force. An interior
5.5 mm/revolution pitch estimate reaches 0.370 m/s at 17 m/s line speed,
and up to 291 W of instantaneous carriage work in the deliberately conservative
combined load/speed scenario. These are not measured or coincident mission
peaks and do not include turnarounds or layer transitions.

Therefore the next physical join must include:

1. Actual barrel surface, rope-centreline winding radius, layers and reserve
   wraps, with a source-bound inventory-to-shaft/traverse mapping.
2. Finite guide/roller geometry, return motion and fixed-outlet routing. The
   phase/position cannot be imposed without its generalized forces and work.
3. Carriage/cam/guide mass and inertia, tension-dependent loading and losses,
   jam/misphase states, and no fictitious inertia-free launch disconnect.
4. Internal span storage/compliance and an explicit error budget for any
   eliminated internal rope mass or motion; a small mass alone is insufficient.
5. Whole-package solid/clearance and frame load-path checks, then J2/J3 on the
   same declared geometry. Old ideal-fairlead results remain historical.

This is computer-completable design/integration work, not a reason to request
hardware measurements immediately. Measured rope winding, fatigue, friction,
brake duty and component ratings will eventually require external evidence.

## Radius-definition defect discovered in this review

The package uses `core_radius_m` as the **inner** barrel radius when calculating
its metal shell (`outer = core + barrel_wall`). N04 previously passed that same
inner radius directly to the winding model. At nearly empty inventory the rope
can therefore be represented inside the metal shell. This is a genuine input-
mapping defect, separate from the admitted continuous/discrete-layer reduction.
The physical barrel surface is 43 mm for the present 40 mm inner radius and
3 mm wall; a 5 mm rope's first centreline is at 45.5 mm.

The mapping is now corrected and named `rope-centreline-annulus-v2` in the
package report. The continuum begins at the first rope centreline, while the
independent layer comparator begins at the metal barrel **surface**, adding
its own half-rope offset exactly once. Tests verify that changing wall thickness
changes winding radius and that the rope's inner surface never penetrates the
barrel. This is still a centreline continuum, not validated layer spooling.

Nineteen focused checks and three new open-frame equilibrium holds (16 cells,
16 tighter time, 32 cells) pass. Static external-route equipment clearance is
still clear. At 8 m deployed inventory, winding radius changes from 48.798 to
53.399 mm and the simple vertical static torque from 79.583 to 87.088 N m.
That approximately 9.4% increase matters: affected old N05–N09 mission receipts
remain historical, not requalified under the corrected geometry. Independent
cable-law mathematical checks are not thereby erased, but current assembly
claims require the corrected-source replay and comparisons.

Receipt: `work/n09-radius-correction-v1`. The original driver completed all
tests and holds, then failed in *reporting* while trying to restore historical
int/float field types. `work/n09_radius_summary.py` summarizes the unchanged
saved cases and verifies their physical hashes against current code. That
recovery is recorded in the summary, not hidden as a fresh trajectory run.

## Explicit frame aperture candidate

`scripts/n09_open_frame.py` replaces the 2 kg solid-box proxy by four rectangular
bars with a derived central aperture. The same outer dimensions, mass and centre
are preserved; the actual tensor is rebuilt. At assumed aluminium density
2,700 kg/m3 the material consumes the entire old allocation, so real joints,
fasteners and guards still require additional inventoried mass and checks.

The fresh equilibrium `work/n09-open-frame-join-v1` has no intersections between
the static outer rope route and the screened equipment boxes/bars. Seven tests
pass and source hashes stay unchanged. This removes the specific *static*
frame-box obstruction without making an invisible exception. It does not prove
moving clearance, structural strength, attachment load paths or internal
spool routing. It still uses the historical annulus radius, preceding the
radius-definition correction. Reproduce with `python -m work.n09_open_frame_join`
in a fresh output folder at its recorded source revision.

## Single-layer alternative: bounded complexity reduction

Before implementing a multi-layer traverse reversal/crossover mechanism, a
wider single-layer candidate is now screened in `n09_single_layer_route.py`.
It retains the winding-drum architecture, but proposes a 400 mm barrel width
instead of 120 mm. With 5.5 mm pitch and 45.5 mm first rope-centreline radius,
71 complete turns hold 20.302 m. Four reserved turns are an explicit *assumed*
input (1.144 m), not a demonstrated termination rating. The 0.6–16 m external
rope range fits without a layer crossover or traverse reversal.

This model includes the two internal straight spans, a moving point-guide
tracking the helical take-off angle, and the actual carriage force. It solves
`total = wound + internal spans + external` rather than assigning all material
outside the free span to a drum. Virtual work independently verifies that
shaft torque equals rope tension times the effective payout radius, including
the carriage-drive contribution. Omitting that contribution is not permitted.
Four tests cover inventory inversion, the usable traverse range, differential
work, invalid inventory and equal-azimuth adjacent-turn separation.

Receipt: `work/n09-single-layer-screen-v1`, reproduced by
`python -m work.n09_single_layer_screen` in a fresh output directory. At the
declared 1,630 N screening tension:

- Effective payout radius ranges from 44.950 to 45.807 mm after carriage work.
- Peak carriage axial force is approximately 1,008 N.
- Carriage contribution reaches 0.882 N m at the drum shaft.
- At 17 m/s external line speed, traverse speed reaches 0.331 m/s.
- Each bare drum grows from 0.458 to 1.050 kg; both drums add 1.183 kg before
  the longer shaft/bearings, rails, traverse drive, guards and structure.

This is a **conditional alternative**, not the selected integrated default.
The wider drum conflicts with the existing short coaxial layout unless those
parts are relocated, and demands renewed shaft/structure/mass/clearance checks.
Point redirects omit finite sheave arcs, contact, elasticity, inertia and
losses. The exact work identity for that reduction cannot qualify the real
moving mechanism. This candidate is valuable because it avoids a complicated
multi-layer transition, but its extra bulk and unpriced parts may still reject it.
Do not put it into the old annulus runtime by merely changing width/radius.

Next architecture decision: compare a finite-guide realization of this candidate
against the compact multi-layer carriage using the same mission, inventory,
mass/cost and failure requirements. No additional architecture family or
indefinite solver benchmark campaign is required for that comparison.

## Finite-guide geometry and direct-exit simplification

The point-redirect candidate cannot simply be replaced by the existing wheel
on an axial rail. An exact circular centreline fillet of that path requires
16.30 mm and 13.53 mm of non-axial centre motion and approximately 116.95 degrees
of axis change over the screened inventory. Three tests cover 100 rigidly
transformed tangent constructions and 50 independent static-work comparisons.
The worst work residual in the 321-state screen is 1.77e-8 N m. Receipt:
`work/n09-finite-redirect-screen-v1`. This is an exact geometry/work result for
the declared taut reduction, not a dynamic sheave/contact qualification.

The complication comes from forcing the moving guide to feed a **nearby fixed
outlet**. That location is not a fixed project requirement. Removing that
redirect and letting the cable leave directly upward, along the spool axis,
allows a finite guide with a fixed spin axis on a straight axial rail. The
helix tangent, wrap angle and guide-centre offset then stay constant. No
shaped rail or swivel is required for the supported axial use case.

Select this direct-exit **single-layer integration candidate**, not a purchase
or final mass/cost-qualified assembly. The original compact multi-layer option
remains a parked comparator, not a second active solver implementation.
`work/n09-direct-exit-screen-v1` sweeps 0.6–16 m free spans with three tests:

- 159.22 mm internal incoming-plus-wrap centreline length is accounted for.
- Wound inventory is 3.841–19.241 m, within capacity and the assumed reserve.
- Guide carriage travel is 296.22 mm; non-axial travel is roundoff only.
- At the 1,630 N static screen tension, guide resultant is 2,282.89 N and
  carriage axial load is 1,598.65 N. That load cannot disappear from the drive.
- Total ideal shaft demand, including carriage work, is 72.752 N m.
- Material payout radius is 45.508 mm; effective **vertical travel** radius
  is 44.633 mm. Those two radii have different meanings and must not be swapped.
- At 17 m/s material speed, carriage speed is 0.327 m/s. This combined screen
  is not a measured or coincident mission operating point.

Next implement the phased carriage's actual mass/inertia/work and the stored
single-layer helix in the shared runtime, then its packaging and same-store
launch/retrieval. The external free cable must remain three-dimensional and
able to lose contact; the geometry screen does not impose permanent engagement.
Off-axis/free-body cases still require retention/escape tests. The 400 mm barrel,
rail, shafts, traverse drive, guards and mounts need relocated/inventoried parts,
clearance, structural and price checks. The old 46.25 kg package does **not**
include those changes, and the provisional 40 kg equipment goal remains unmet.
