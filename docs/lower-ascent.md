# Does moving 1.01 kg down change the virtual climb?

**Keep the revised 30 kg split as a simulation case.** All three wearer masses held contact and completed the half-metre ascent at both motion steps. The starting forces changed more noticeably than the peak heights. The model still uses the same body dimensions at every mass.

[Dashboard](http://127.0.0.1:8765/#overview) | [Preparation results](../project/lower-hold.json) | [Climb results](../project/lower-ascent.json) | [Original slower climbs](slower-climb.md)

## One change in the inventory

We moved 1.01 kg from the upper to the lower segment. This leaves 22.99 kg above and 7.01 kg below. The lower allowance counts the harness, rollers and all 50 m of line in the [inventory comparison](line-inventory.md). The stock length needed, the mass carried in practice and the location of each part remain unknown.

We held the four contact positions and the two local line attachments fixed. We recalculated the starting distance and paid lengths with the [original force balance rule](fixed-entry.md). Each line started 3.76 to 6.26 mm shorter. The comparison includes the resulting change of starting state.

## Four-second preparation

The table reports the weakest share of total wall force on either row across all three preparation steps. A share below 10%, any loss of contact or saturation fails the comparison. The starting shifts are relative to the original unbalanced model coordinates.

| Wearer | Earlier 6 kg below | Revised 7.01 kg below | Revised starting shift toward wall |
| --- | ---: | ---: | ---: |
| 60 kg | 29.1% | 27.9% | 12.59 mm |
| 90 kg | 35.5% | 34.2% | 12.14 mm |
| 120 kg | 40.1% | 40.1% | 12.64 mm |

We ran the endpoints first, then 90 kg. All nine preparations passed at 0.25, 0.5 and 1 ms. The minimum individual point force was 11.79 N or more. Peak accepted row forces varied by less than 0.001 N across steps for each wearer.

## Straight ascent

Both motion steps start from a fresh replay of the 1 ms preparation. We checked the complete preparation record, the handed-over body state, the two row forces and the first frame of each pair. The cruise request stays at 12 cm/s. The table uses the 0.25 ms step. Time includes the hold at the top and excludes preparation.

| Wearer | Peak rise | Final rise | Time | Weakest row across both steps |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 557.53 mm | 494.71 mm | 11.625 s | 29.3% |
| 90 kg | 548.03 mm | 496.86 mm | 11.125 s | 34.3% |
| 120 kg | 542.42 mm | 498.08 mm | 10.820 s | 44.5% |

Against the earlier 30 kg version at the same speed and time step, the largest absolute peak change was under 0.012 mm. Completion times matched exactly. The observed peak change is smaller than the difference between solver steps in some cases. There is no clear performance gain from the new split. Its value is that the lower allowance now matches the illustrative inventory.

Across 0.5 and 0.25 ms steps, the largest differences in final rise and peak tension were under 0.007 mm and 0.042 N. We independently reconstructed the four contacts in 3,368 saved frames. No height, contact or time threshold changed.

## What this leaves open

The model puts 55% of wearer mass on the lower segment and adds gear separately. It recalculates segment inertia using the same radii of gyration. It does not locate individual items. Weight alone cannot tell us how a harness fits. The earlier [body overlay](frame-fit.md) used different motion. These virtual runs start already attached and cover no turns, interruptions, ground transition or human use.

The [balance check](torso-hold.md) varies the distance from the joint to the upper centre of mass. The [13 drawings](rig-profiles.md) span waist-to-shoulder heights of 348 to 420.5 mm. Their ratios to the middle drawing give a sensitivity range only. They do not establish an anatomical centre of mass.

## Reproduce

Use fresh destinations with the simulation dependencies installed. For a full comparison, verify that the new preparation report matches the public one. The ascent script reads the public report and reruns the selected preparation for every climb.

```sh
python -B -m scripts.lower_hold --output tmp/check-lower-hold.json
python -B -m scripts.lower_ascent --folder tmp/check-lower-ascent --output tmp/check-lower-ascent.json
python -B -m unittest scripts.test_lower_hold scripts.test_lower_ascent desk.test_server
```
