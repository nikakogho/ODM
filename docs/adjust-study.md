# Does adjusting the load for each shape help?

**Yes for clearance. Balance depends on how the rig meets the wall.** Giving each of three virtual body shapes its own layout cleared all the movement drawings for that shape. All three also balanced at rest when the wall contacts could shift vertically. The climb model only shifts them towards or away from the wall. With that restriction the short 60 kg model misses the balance condition in our main comparison.

[Compare two settings](http://127.0.0.1:8765/#carried) | [Drawings and intersections](../project/adjust-layout.json) | [Static calculations](../project/adjust-results.json) | [Restricted check](../project/adjust-registration.json) | [Earlier shared layout](side-study.md)

## What moved

We kept four front boxes fixed. For the short shape we tried all 24 placement orders of the three rear pairs and battery. The [search](../scripts/adjust_layout.py) used the same 2 mm surface grid, orientation choices and height preference as the [rear study](rear-study.md), this time using only the short shape. Each rear box had 1 mm extra on every face. The rear groups were separated in projection so we could also test moving them back without changing their heights or widths.

The close setting cleared all 7,910 recorded instants on the short shape. On both broader shapes it overlapped the body or harness in every one. With the same positions across the back, the combined surface map called for these rearward shifts.

| Group | Broader hips | Broader chest | Common shift for that group |
|---|---:|---:|---:|
| Gear pair | 45 mm | 44 mm | 45 mm |
| Limiter pair | 8 mm | 5 mm | 8 mm |
| Brake pair | 17 mm | 17 mm | 17 mm |
| Battery | 3 mm | 0 mm | 3 mm |

These shifts reflect rounded surface bounds for the selected positions. They are not a minimum travel specification. Moving the entire rear group back by 45 mm also cleared the drawings, but moved much more weight away from the body.

We replayed six arrangements with and without the rear allowances on two mesh resolutions. The counts below include the allowance. Either mesh reporting an intersection counts once per shape and instant.

| Arrangement | Short overlaps | Broader hip overlaps | Broader chest overlaps |
|---|---:|---:|---:|
| Close | 0 | 7,910 | 7,910 |
| Four shifts | 0 | 0 | 0 |
| One shift | 0 | 0 | 0 |
| Rearranged for both broader shapes | 15 | 0 | 0 |
| Rearranged for broader hips | 15 | 0 | 7,910 |
| Rearranged for broader chest | 7,910 | 7,910 | 0 |

Each arrangement also cleared standing and the 16 selection poses on its intended shapes. Using different layouts can mean changes in height, spacing and orientation. No mechanism, switching path or donning procedure was modelled. The two motion clips are from one performer and were also used to select the layouts. Surface tests can miss complete enclosure and movement between samples.

## Which layouts balanced?

The [static check](../scripts/adjust_results.py) keeps 16 kg centred below and 24 kg above. The upper boxes account for 23.26 or 23.46 kg. For the main comparison the rest has zero volume and sits at the mass centre of the four front boxes, 122.58 mm high and 188.79 mm forward. This assumption tests sensitivity. We have no measured position for that weight.

The numbers show the weaker contact's share of wall force at a verified equilibrium. The model threshold is 10%. We used the hip reference for this table. The waist reference produced no solution in these comparisons.

| Shape and simulated mass | Rear placement | Lighter equipment estimate | Heavier equipment estimate |
|---|---|---:|---:|
| Short, 60 kg | Close | 12.21% | 10.38% |
| Broader hips, 80 kg | Four shifts | Excluded | Excluded |
| Broader chest, 80 kg | Four shifts | Excluded | Excluded |
| Broader hips, 80 kg | Rearranged for both | 10.18% | Open |
| Broader chest, 80 kg | Rearranged for both | 10.67% | Open |
| Broader hips, 80 kg | Own layout | 13.74% | 11.80% |
| Broader chest, 80 kg | Own layout | 13.83% | 11.66% |

Excluded means the position misses even the necessary depth bound. Open means the bound allows it but the tested contact setting gave no solution. The single 45 mm shift misses the bound for all three shapes in the table. Repeating the four shifts at 120 kg on the same broader shapes gave 10.89% to 16.77%. That is a mass sensitivity check. The shapes represent subgroups near 80 kg. They cannot establish fit at 120 kg or coverage of the range.

## Why we stopped before simulating a climb

The relaxed calculation used the earlier successful midpoint direction, sample 28 of 64 on the 20 mm disc, and the end of the allowed angle window. Each solution was checked independently against the force, contact and moment equations. That direction moves the midpoint vertically by about 19 mm in world coordinates at the short equilibrium.

The [climb model](../scripts/contact_span.py) rotates around the midpoint and translates only in world depth. The [restricted calculation](../scripts/adjust_registration.py) therefore removes the extra vertical lever arm from the [earlier torque bound](../scripts/rear_pitch.py). It still allows any depth shift within 20 mm, both reference conventions and the full angle window. It covers 4,096 pitch intervals and 128 depth strips. Actual registration can be more restrictive.

| Location of unplaced upper weight on short model | Lighter estimate | Heavier estimate |
|---|---:|---:|
| At front boxes' centre | 0.067 mm short | 2.449 mm short |
| At waist | 6.121 mm short | 6.868 mm short |
| At extreme front edge and maximum height | Open | 0.355 mm short |

These are deficits in upper load centre depth, not distances to move a box. The smallest is well below the precision of the assumed dimensions. This restricted calculation applies to the short layout alone. The 80 and 120 kg static solutions still use the relaxed contact model. Neither the drawings nor these static calculations establish stability, suitability for people or readiness to build.

**Next decision.** Can a revised layout bring the short model into balance under depth-only registration at both mass estimates? Keep the unplaced upper weight at the front group's centre and check actual registration before considering a moving simulation.

## Reproduce

Use Python, NumPy, SciPy, ezc3d, Node, [verified motion inputs](rig-replay.md) and fresh output paths. Downstream steps read committed upstream reports. The tests reconstruct the layouts from the published aggregate surfaces and rerun static checks. Rebuilding motion counts requires the motion inputs.

```sh
python -B -m scripts.rear_maps --folder tmp/rear
python -B -m scripts.adjust_layout --folder tmp/rear --output tmp/layout.json
python -B -m scripts.adjust_results --output tmp/statics.json
python -B -m scripts.adjust_registration --output tmp/registration.json
python -B -m unittest scripts.test_adjust desk.test_server
```
