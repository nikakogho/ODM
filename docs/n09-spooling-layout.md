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
