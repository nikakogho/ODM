# R05/R14 winding-drum alternative

Decision: carry a direct winding drum forward as an explicit candidate, rather
than requiring the separate capstan/flaked-store route. This is not a purchased
assembly, manufacturing approval, or a closed full-machine simulation.

## Physical arrangement being evaluated

The rope remains on one drum throughout payout and retrieval. An output
disconnect separates it from the reduction train during launch. A distinct
brake acts directly on the drum, downstream of that disconnect; a gearbox or
clutch disconnection must not remove the holding path. Every rotating brake
and clutch part belongs in the drum inertia. A stationary brake caliper adds
carried mass and housing reaction, not rotating inertia.

This eliminates the separate 40 N tail-preload/takeup mechanism from this
candidate. It introduces finite winding capacity, layer-radius change,
level-winding/crossover concerns, line-end retention, released brake drag,
and direct output-brake torque/energy requirements. None is solved by naming
the assembly a winch.

## Parameterized control-volume extension

The R14 benchmark now optionally uses the annular R05 winding geometry.
Width zero preserves the old constant-radius path. With winding enabled,
`radius` is the core radius and `output_inertia` is all permanently rotating
hardware excluding rope. Width, rope diameter, packing, density and flange
radius are explicit inputs. Overfilled geometry is rejected.

With stored length L, alpha = diameter²/(4 width packing):

- r² = core² + alpha L.
- J = J_hardware + density (core² L + alpha L²/2).
- Paid length changes continuously; there is no capture-time inertia switch.
- Both rotor speed coordinates use the current radius. Their derivatives
  include radius change; otherwise even a freely coasting disconnected drive
  would acquire artificial energy.
- The signed material kinetic-energy flux is density × payout_speed³ / 2.
  Payout exports energy; retrieval imports it. This is not heat.

**Boundary:** the external rope is still represented by the R14 reduced
elastic line. The new signed flux is an open material port, not a solved
distributed rope outside the drum. The energy balance is a control-volume
balance; closing that port into the moving cable remains required. The initial
stored/free mass inventory is explicit but the free mass's spatial dynamics
are not yet included. The existing R13 storage-chain implementation is a useful
reference, but its single-layer helix/capstan topology cannot simply be called
this multilayer direct drum.

## Candidate inputs, not manufacturer values

The screen uses a 30 mm core, 80 mm winding width, 5 mm rope, 0.8 packing,
0.015 kg/m rope density, 25 m total rope and 0.0006 kg m² hardware inertia.
A tenfold hardware-inertia counterexample is run separately. The small inertia
is a candidate constraint, not a fabricated measurement or supplier promise.
Initial wound radius is about 57.72 mm and total rope mass is 0.375 kg.

At that radius a purely vertical 160 kg combined load would require about
90.6 Nm at one drum, or 45.3 Nm each under perfect two-line sharing, before
acceleration and friction. This is a static screening calculation, not a
brake rating or safety factor. The 100 N transfer benchmark is deliberately
not described as the 120 kg-person design case. Holding torque, release drag,
stop energy, thermal duty, loaded disengagement and reset/redeployment must
all be checked separately.

## Published mechanism boundaries, checked 10 September 2026

WARN describes a drum-to-geartrain freespool clutch, but explicitly prohibits
engaging/disengaging it under load, rope tension or drum motion. That supports
the existence of the architecture, **not** substituting a conventional dog
clutch for the benchmark's frictional synchronization.
[WARN basic guide](https://www.warn.com/pages/basic-guide-to-winching).

Mayr describes a spring-applied disk-caliper brake architecture whose torque
depends on modules and disk diameter. This establishes a component class, not
a compact, inexpensive, application-qualified selection.
[Mayr ROBA-diskstop](https://www.mayr.com/en/products/safety-brakes/elevator-and-stage-brakes/roba-diskstop~486).

No vendor contact, purchase, unverified price or person-lifting approval is
included. Market/manual restrictions remain constraints for R31/R32, rather
than being waived because an idealized simulation passes.

## Completed numerical checkpoint

32 dependency-focused tests pass, including geometry against the independent
R05 reel component, signed flux on payout/retrieval, free-rotor angular-speed
invariance, unchanged inventory, malformed geometry and JSON restart.
Both hardware-inertia cases reach the 100 N transfer target by 20 seconds.

| Quantity (20 microsecond run) | 0.0006 kg m² hardware | 0.006 kg m² hardware |
|---|---:|---:|
| Capture time | 0.34682 s | 0.52262 s |
| Maximum line tension over all physics steps | 257.506 N | 407.984 N |
| Clutch heat | 43.625 J | 59.040 J |
| Maximum control-volume energy residual | 2.15e-6 J | 5.74e-7 J |

The 100/20 microsecond comparison passes unchanged 2 mm position/paid-length,
2 N peak-tension and 1 ms capture-time gates with matching transfer outcomes.
These are numerical gates, not acceptance of the provisional physical parts.
The historical winding-disabled 20-second benchmark reproduces every previous
final-state field and peak tension exactly; the added signed flux stays zero.
Evidence: `r14-winding-tests-v1`, `r14-winding-campaign-v1`, and
`r14-winding-disabled-regression-v1` under `simulation/results/`.

![Recorded winding-drum states](../simulation/results/r14-winding-campaign-v1/winding-overview.png)

The overview is generated from saved samples and was visually inspected.
The full-resolution peak values above include physics steps between the
plotted samples. The early high tension is a **launch** load, not a claimed
capture impact: capture happens later while the line is slack in this model.
The earlier zoom plot is retained but the full-duration overview is preferred
because it also shows when the slack has been retrieved and loaded hold begins.
