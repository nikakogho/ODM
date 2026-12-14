# Did the tilt fault come before the numerical failure?

**Yes, in all eight sideways replays.** The controller detected excessive tilt at the same instant at both time steps for each wearer mass and direction. All three energy checks still passed at that instant. The first numerical failure came at least 0.486 s later. Keep the first tilt event as a comparison for virtual changes. The later stop and peak loads remain unresolved.

[Dashboard](http://127.0.0.1:8765/#overview) | [Timing results](../project/roll-timing.json) | [Original disturbance and four quiet controls](roll-response.md)

## Two different clocks

The controller checks the lower segment's rotation every 5 ms. The archive records a reading every 20 ms. In each case the next recorded reading showed the fault 15 ms after the controller detected it. The prior controller reading was below the 0.2 rad threshold and the trip reading was above it. These times describe a discrete simulation with a virtual 40 kg load and an imposed turning moment.

| Wearer | Controller trip | Archive reading | First energy error over 0.020 J, 0.5 ms step | Same check, 0.25 ms step |
|---|---:|---:|---:|---:|
| 60 kg | 2.885 s | 2.900 s | 3.84050 s | 3.89125 s |
| 120 kg | 2.765 s | 2.780 s | 3.25150 s | 3.73175 s |

Both directions gave the same times. The earlier maximum interface error through the trip was 0.00648 J and 0.00309 J at 60 kg, and 0.00815 J and 0.00393 J at 120 kg, coarse then fine. The body and rotor residuals stayed within their separate limits of 0.001 J and 0.00000001 J.

## What is repeatable

We compared each line at every shared state through the controller trip and the rotation magnitude at every shared controller update. The greatest differences between integration steps were 0.292 N or less for either line and under 0.000048 rad for rotation. The largest difference between peak tensions through the trip was 0.021 N rounded. At 120 kg the full-run peak differed by 25.235 N and occurred around 7.75 s, long after the trip. All eight climbs remain failures. The time of the later energy error itself varies substantially between steps.

The original two drives requested the same tension at every archived reading before the trip. In every replay, one line paid out while the other took in at 16 of those readings. The largest speed difference was about 0.31 m/s at 60 kg and 0.32 m/s at 120 kg. Matching tension targets does not imply matching movement or matching motor commands.

**Next comparison.** Keep separate line movement and both simulated drives. Test what changes when they share a single motor current command instead of responding independently. Use the same straight controls and mirrored disturbance, preserve the limits and compare only through the first fault of either model. This isolates one aspect of control. It cannot establish that a single physical motor works, remove any priced component or validate human use.

## How the timing was checked

- [Probe](../scripts/roll_probe.py) records the energy ledger entering each state, then reads the controller decision and line forces for that state. The work of the next interval belongs to the next state. Eight complete replays were needed to locate the later maxima and verify the original hashes. The quiet runs were already verified.
- [Analysis](../scripts/roll_timing.py) checks all eight input, initial state, frame and sensor hashes against the earlier study. It compares every recorded tension and fault with the new state histories and requires an exact duplicate final frame before dropping it for alignment. It reconstructs the maximum absolute accumulated interface error and peak tension at every step and checks both against the full-run results.
- Timing agreement here tests numerical consistency under one disturbance shape at two wearer masses. We have no measured disturbance, physical calibration or evidence that this covers other wearer sizes. No need to tune the solver to resolve this first-event question.

## Reproduce

The offline tests require the published files. The replays require the local inputs used by the [original study](roll-response.md). Choose fresh paths. Keep the detailed histories local.

```sh
python -B -m unittest scripts.test_roll_timing scripts.test_roll_response desk.test_server
python -B -m scripts.roll_probe --folder tmp/new-probe
python -B -m scripts.roll_timing --folder tmp/new-probe --output tmp/new-timing.json
```
