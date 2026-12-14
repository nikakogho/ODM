# Did sharing one command help?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints.

**It delayed the tilt fault. Both versions still failed all eight sideways tests.** All four straight climbs with the shared request finished, as did the four original controls. Keep both models for the next comparison. There is no evidence here for removing a drive from the mass or price estimate.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/common-command.json) | [Independent controls](roll-timing.md) | [Costs](drive-prices.md)

## When the controller detected excessive tilt

| Simulated wearer | Separate requests | Shared request | Delay | Rotation with shared request at the earlier trip |
|---|---:|---:|---:|---:|
| 60 kg | 2.885 s | 3.555 s | 0.670 s | 0.0682 rad |
| 120 kg | 2.765 s | 3.225 s | 0.460 s | 0.0831 rad |

The trip times matched across both disturbance directions and both integration steps. The last column uses the 0.25 ms step. The controller checks the magnitude of lower-body rotation against 0.2 rad every 5 ms. The imposed turning moment rises from 1.5 to 2.5 s and stays on. Both models carry the same assumed 40 kg of equipment in a supported half-metre climb.

In the new model each drive still computes its own current request. While both axes are coupled, enabled and healthy, they receive the mean of those requests before their own limits and dynamics. We verified both values at the point each drive reads them. The lines remain free to move separately. Their peak tension differences through the earlier trip were 42.3 N and 70.0 N in the finer runs. This experiment retains two independent mechanisms and two feedback calculations. It does not test a physical differential, a single motor or equal line tension.

## Why the difference is worth following up

At the last recorded frame before the earlier trip, the two lines together opposed the imposed turn more strongly with the shared request. In the finer runs, the opposing moment about the combined centre of mass was 10.73 versus 5.62 N·m at 60 kg and 17.96 versus 6.44 N·m at 120 kg. The poses already differed. These observations cannot isolate why the histories diverged.

The report projects the line moments onto the disturbance axis with positive values in the direction of the imposed turn. It also gives a hypothetical equal-tension value at each pose and a trapezoidal estimate of the actual line moment integrated from 1.5 s to the last shared frame. The earlier [midpoint calculation](roll-response.md) uses a different origin. Neither comparison represents a measured human load.

## Which results are usable

- All 12 new cases matched the original inputs and initialisation hashes. Each shared-command case matched 76 initial frames of its own quiet control. Every quiet finish was within 0.001 mm of its corresponding independent result in final rise.
- We compare the two versions through the earlier trip. Separately, all eight shared-command cases passed all three energy checks through their own first trip. Up to that point the largest differences between integration steps were under 0.000059 rad at controller updates and 0.106 N in either line at common states.
- All eight disturbed cases later exceeded the 0.020 J interface error limit. The four 120 kg integrations ran through 14 s with incomplete climbs. The four 60 kg integrations ended near 8.9 s because the model could no longer represent traction. Their final rise is missing. None of the later motion supports a claim about stopping, recovery or actual slip.
- The older collector expected complete sensor records and raised an error on the four interrupted runs. We replayed those four with a wrapper that preserves the simulator error, recorded frames, available readings and completed steps. The comparison uses the same controller and solver throughout. The numerical checks provide no clearance for human use.

## Follow-up

A sustained disturbance keeps adding angular impulse. The [one-second pulse study](pulse-response.md) kept the same peak and first-second impulse. Neither version regained balance before the tilt limit.

## Reproduce

Use the local inputs and independent traces from the [timing study](roll-timing.md). Run the collector that retains incomplete cases for the whole grid. Choose fresh paths. The offline tests use the published summaries.

```sh
python -B -m unittest scripts.test_common_command scripts.test_roll_timing desk.test_server
mkdir tmp/new-common
python -B -m scripts.common_partial --folder tmp/new-common --names 60-0-500.json 60-1-500.json 60--1-500.json 60-0-250.json 60-1-250.json 60--1-250.json 120-0-500.json 120-1-500.json 120--1-500.json 120-0-250.json 120-1-250.json 120--1-250.json
python -B -m scripts.common_command --folder tmp/new-common --reference tmp/new-probe --output tmp/common.json
```
