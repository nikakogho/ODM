# Did higher pull points restore balance?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints. The corrected maximum momentum discrepancy is 0.00202 N·m·s. All recorded tilt failures remain.

**They delayed the fault by 0.27 to 1.20 seconds. All 16 disturbed climbs still tipped too far.** The eight straight climbs passed. The [next comparison](line-clearance.md) checks both lines and their supports against moving arms and hands. The two-segment climbing model cannot detect those conflicts.

[Dashboard curves](http://127.0.0.1:8765/#overview) | [All results](../project/raised-response.json) | [Original pulse](pulse-response.md) | [Recorded turns](turn-travel.md)

## What happened in motion

The simulated wearer carried 40 kg of virtual equipment. A sideways turning moment started at 1.5 s and ended at 2.5 s. We tested both directions, both time steps and both ways of commanding the two drives. The shared version sends the average of the two current requests while the drives are enabled and coupled.

| Wearer | Drive requests | Original fault | Raised fault | Raised tilt at the original fault |
|---|---|---:|---:|---:|
| 60 kg | Separate | 2.785 s | 3.130–3.135 s | 0.143 rad |
| 60 kg | Shared | 3.965 s | 5.160–5.165 s | 0.115 rad |
| 120 kg | Separate | 2.625 s | 2.895 s | 0.148 rad |
| 120 kg | Shared | 3.375 s | 3.895 s | 0.133 rad |

Times are measured from the start of the run. Tilt is the magnitude of lower-segment rotation relative to its starting orientation. The last column uses the finer step. At 60 kg the coarser step crossed the 0.2 rad threshold one 5 ms controller update later. Both steps agreed on failure in both directions. The dashboard shows the positive direction at the finer step.

## Why the earlier comparison looked more promising

The earlier calculation kept each recorded pose and both line tensions fixed. Moving the pull points reversed the turning effect in every recorded frame. In the new simulation the forces and positions evolved together. With 60 kg and shared requests, for example, the lines opposed the turn in only 51 of 133 saved frames after the disturbance ended and before the fault in the finer positive-direction run.

We also calculated the two body segments' combined angular momentum about their centre of mass, projected onto the disturbance axis. It remained in the direction of the original disturbance at every recorded frame after release. The model was still rotating even when the lines briefly opposed the turn. The separate estimate from integrating the line moments at 20 ms intervals differs from the momentum change by up to 0.159 N·m·s. That discrepancy remains unresolved. We use the recorded body states for the momentum comparison and make no claim of exact agreement.

## What changed at startup

Both virtual pull points moved along their original lines, then stayed fixed to the lower segment. For each mass we used the original line direction from its own prepared start. The model recalculated the starting pose, line lengths and wall contact adjustment. The four starts passed the previous checks.

| Wearer | Original points relative to centre of mass | New points | Initial wall loads before | Initial wall loads after |
|---|---:|---:|---:|---:|
| 60 kg | 103.4 mm below | 3.4 mm below | 62.2 / 37.4 N | 65.1 / 33.7 N |
| 120 kg | 87.9 mm below | 12.1 mm above | 76.7 / 88.5 N | 81.4 / 82.5 N |

The nominal 100 mm rise also moved each point about 12 mm outward and 13 mm toward the wall. Wall contact spacing was unchanged. Rebalancing moved the contact points by up to 0.36 mm in lower-body coordinates. These are comparisons of two complete virtual setups. The results cannot isolate the effect of height, establish fit or authorise physical use.

## Checks and limits

- Each disturbed run matched the first 76 frames of its corresponding raised quiet control. The initialisation hashes and first frames matched the separate startup checks. The quiet climbs finished between 494.4 and 497.7 mm against the 500 mm target.
- Neither wall contact unloaded before the tilt fault. All energy checks passed through that decision. Across the disturbed pairs, halving the integration step from 0.5 to 0.25 ms changed either line tension by less than 0.020 N at matched states and tilt by less than 0.000075 rad at common controller readings.
- We ended the disturbed comparisons at the first fault. No final rise, later stop or recovery was inferred. The first-fault records remain incomplete in the results. There was no person, physical prototype, measured perturbation or cost change.

## Reproduce

Use the original quiet records from the [sideways study](roll-response.md) for the previous starting geometry and the same local simulation inputs. Choose fresh output paths. Offline tests require only the published files.

```sh
python -B -m unittest scripts.test_raised_response scripts.test_pulse_response desk.test_server
python -B -m scripts.raised_cases --folder tmp/new-raised
python -B -m scripts.raised_response --folder tmp/new-raised --previous tmp/new-roll --output tmp/new-raised.json
```
