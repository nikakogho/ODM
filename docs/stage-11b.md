# Stage 11B — sensing, controller and fault supervision

## Decision and evidence boundary

The bounded supervisory development campaign passes **23/23 gates** and
**55/55 focused tests**. On 2026-09-05 the complete repository regression
passed **576/576 tests** in **1470.293 s** (about 24.5 minutes), with no failures,
errors, skips, expected failures, or unexpected successes. The recorded source
manifest was unchanged during execution.

The model replays all 10.48 seconds of the sealed Stage 10B supported-ascent
history. It reads the Stage 10B capstan margin, Stage A6 capture/retention
result, and Stage 11A obstacle clearance and gust-displacement envelope.
These are connected through checked data dependencies. Their mechanical
states are not integrated together in this stage.

The supervisor produces paired motor-disable/brake commands, detector events,
and a terminal classification. The brake feedback fixture assumes a 100 ms
response when its supply and feedback channel are available. It does not
calculate brake holding torque, stopping distance, fall distance, or body
motion after a fault. `physical_stop_proven` is false in every result.

Canonical outputs:
`simulation/results/stage_11b/candidate_sensing_fault_supervision`.

## What changed

- Deterministic Gaussian tension and encoder noise, tension bias, dropout,
  sensor saturation, delayed/stale timestamps, and timing excursions.
- Monotonically increasing time, command sequence validity, growing command
  and controller heartbeat ages, debounce, and latched stop commands.
- Distinct checks for overload, cable unloading/cut, sudden tension changes,
  unexpected speed, retention loss, traction loss, storage jam, rejected
  regeneration, voltage limits, temperatures, ground/obstacle contact,
  lateral displacement, and attachment quality.
- Observation-based hazard latching, including later hazards after a first
  detector has already tripped. Missing or late brake confirmation cannot
  silently become a successful stop.
- An exact first-order filter benchmark and a sampled history delay operator.
  The filter remains a component benchmark; the raw fault monitors do not
  silently acquire additional filtering delay.
- Configuration inputs for all nominal fixture temperatures and thresholds.
  The named fault amplitudes are deliberate test stimuli, not component ratings.
- Exact dependency binding and fresh recomputation before checkpoint sealing.
  A forged acceptance map, stale source, or altered audit cannot seal a result.

## Campaign results

The 29 named cases cover 15 categories including the nominal case. Every case
records its injection time, primary detector, detection latency, command,
secondary detectors, terminal classification, observed hazard flag, and
comparison with the separately declared test expectation.

| Result | Cases | Interpretation |
|---|---:|---|
| Nominal replay completes | 1 | No unexpected supervisor trip |
| Stop command and assumed brake feedback | 18 | Supervisor logic passes; physical stopping remains unassessed |
| Hazard or missing brake confirmation | 10 | Correctly reported as requiring external support |

The ten hazard cases are sensor saturation at the 5 kN rail, common power
loss, snag overload, cable cut, remote timeout with brake failure, keeper loss,
overload with limiter failure, capstan slip, unexpected ground contact, and
obstacle intrusion. All ten pass their tests because the hazard is correctly
reported. They do not count as safe mechanical recoveries.

The longest named detection delay is 100 ms, below the declared 150 ms ceiling.
The nominal 10 ms sample interval and an off-grid trigger test are explicit.
Zero-delay results occur when an immediately observable fault is injected on
a sample boundary; they do not imply zero hardware latency. Encoder/tension
dropouts require 30 ms persistence, and tension disagreement requires 40 ms.

All 128 nominal noise seeds finish without an unexpected alarm. This applies
to the declared 5 N tension-noise and 0.002 m/s encoder-noise standard deviations.
It does not estimate a real false-alarm rate.

The 4,096 Halton traces vary differential tension bias, dropout duration,
timestamp age and noise amplitude. Each trace goes through the actual monitor:

| First detector | Traces |
|---|---:|
| Tension dropout | 2,730 |
| Stale timestamp | 637 |
| Tension disagreement | 299 |
| Sudden tension change | 196 |
| No trip during the bounded trace | 234 |

These counts describe a chosen parameter box. They are neither detection
probabilities nor estimates of field reliability. In particular, larger noise
can trigger the raw rate monitor, and faults below a threshold can remain unseen.

## Problems found and disposition

| Finding | Change or explicit remaining requirement |
|---|---|
| The initial 1.2 kN sensor rail masked 1.8–3.5 kN rate/overload cases | The editable rail is now 5 kN; a scenario whose rail cannot resolve the overload threshold is rejected. Saturation remains a distinct case. |
| A duplicated initial control-boundary timestamp broke interpolation | Only the known duplicate at time zero is normalized to its post-command sample. Later duplicates and reversals are rejected. The source file remains unchanged. |
| Initial endpoint interpolation returned a different schema | Endpoints now expose the same fields as interior samples; endpoint and midpoint tests cover the change. |
| Delay and uncertainty tests repeated formulas without exercising the monitor | Delay reads timestamped samples; the timing sweep and 4,096 traces invoke the actual supervisor. |
| Hazard classifications depended on injection names | A stateful monitor now derives and latches hazards from observations. Renaming a case or falsifying its expected outcome cannot change the result. |
| Watchdog faults began with pre-expired synthetic ages | Ages now grow from the failure time. Detection delay includes the timeout. |
| A later keeper failure could be hidden by the first stop event | A separate observation-based hazard latch survives detector priority and records the later condition. |
| Late brake feedback could erase a missed confirmation deadline | Missing confirmation remains latched and requires external support. |
| Generic fixture values bypassed earlier results | Capstan, retention, clearance and lateral envelope now come from sealed Stage 10B/A6/11A results; remaining temperature assumptions are editable. |
| Left/right load difference can reflect legitimate asymmetry | The comparator subtracts the declared baseline load difference. A tested independent real-time load observer remains future work. |
| A slow equal bias in both tension channels is invisible to their comparison | A dedicated regression demonstrates this blind spot. Independent sensing/observer evidence is required before relying on it for integrated fault coverage. |
| Brake-command success might be mistaken for physical recovery | Every result explicitly states that mechanical response and stopping performance are unintegrated. |

The first full-suite attempt was deliberately stopped after the generic
fixtures were found. It is not counted as a completed regression. The focused
suite was rerun after the dependency correction: 55 tests passed in 32.491 s.

## Source and numerical checks

The 50,000-sample unit-Gaussian reference has mean 0.006002 and standard
deviation 1.002374, within the predeclared 0.02 tolerances. The filter agrees
with the analytic one-time-constant response; sample-history interpolation
agrees with an independently specified ramp. Half-step fault replay preserves
the selected detector and terminal classifications.

Tests also cover invalid/nonfinite inputs, future timestamps, reversed time,
short dropout rejection, persistent dropout detection, exact threshold edges,
common power loss, absent feedback, secondary faults, asymmetric loads,
noise reproducibility, JSON-only changes, tampered dependencies, failed gates,
and checkpoint integrity. The full regression runner records source hashes
before and after execution and rejects a run if any model, scenario, or test
source changes while it is running.

Method references:

- [NASA model-based fault tolerant control](https://ntrs.nasa.gov/archive/nasa/casi.ntrs.nasa.gov/20080041523.pdf): simulation campaigns for sensor, actuator and component faults.
- [NASA fault-tolerant control actions](https://ntrs.nasa.gov/api/citations/19900012477/downloads/19900012477.pdf): redundant sensor comparisons and synthesized reference values.
- [NASA spacecraft protection circuits](https://ntrs.nasa.gov/api/citations/20200001421/downloads/20200001421.pdf): processor and communication watchdogs.
- [NASA fault-protection design methodology](https://ntrs.nasa.gov/archive/nasa/casi.ntrs.nasa.gov/20100021298.pdf): fault-tree and functional-failure analysis.

The references support the methods. They do not establish this project's
provisional threshold values, component suitability, or hardware reliability.

## Remaining integration work

Stage 12A must replace the replay fixture with continuously evolving plant and
sensor states. Fault responses must change both drivetrains, cable transport,
contacts, body/harness dynamics, battery and thermal states on one clock. A6
retention, Stage 10 cable transients and Stage 11A environmental forces must
affect the same evolving state. The environment envelope used here is a
conservative static input, not a synchronized gust history.

Additional unresolved items include independent supply/feedback architecture,
measured sensors and actuator delays, scheduler/bus timing, wiring faults,
common-cause bias, hidden faults outside the selected monitors, moving
asymmetric-load observer error, actual brake torque/holding performance, and
the consequences of severed or detached lines. Exact inputs and held-out data
remain necessary in Stage 12B.

## Reproduce

```powershell
python simulation/scripts/run_stage_11b.py
python -m unittest simulation.tests.test_stage11b_sensing_fault_supervision -v
python simulation/scripts/run_regression.py --output simulation/results/stage_11b/verification
```
