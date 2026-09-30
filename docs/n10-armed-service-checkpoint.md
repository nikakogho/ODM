# Restricted-air full service: completed single-run checkpoint

30 September 2026. This is a **fixed-housing, 120 kg point-load service bench**,
with one-cell cable, ideal clutch and exact-state feedback. It is not the
66.743 kg equipment package with a free wearer and does not close N10.

## Completed physical result

`work/n10-armed-bidirectional-service-v1/summary.json` completes all original
physical gates at 16.84 s. The explicit candidate uses bidirectional caliper
inlets, 1e-7 m2 inlet area, a 3 s charging phase and 10 s release wait. The
same owned gas, wall, electrical and mechanical states continue throughout.

| Output | Result |
|---|---:|
| Commanded paid-line change | +0.4 m, payout/lowering |
| Actual final paid-line change | +0.400615344 m |
| Motion authorization | 13.0 s |
| Motor-stop check | 15.4 s |
| Actual unload authorization | 15.84 s |
| Actual electrical isolation | 16.14 s |
| Completed isolated hold | 0.7 s |
| Pre-motion creep | 0.1274 mm, not zeroed |
| Maximum sampled energy residual | 7.22e-9 J |
| Cycle-driver wall time | 2554.437 s, excluding fixture setup |

The separate immutable-input review in
`work/n10-armed-bidirectional-service-review-v1` also passes. All 241 scheduled
10 ms observations from motion start through motor stop retain zero brake
capacity, open mode, at least 2.001 mm pad clearance and at least 629.970 kPa
active-chamber gauge pressure. The maximum sampled inlet/chamber gauge pressure
in that window is 634.141 kPa, below the 689.476 kPa boundary. These are sampled
screens, not guaranteed continuous extrema or product qualification.

## Temperature boundary matters

The vessel gases remain within the declared 263.15–373.15 K range; maximum
manifold gas temperature is 369.790 K. The all-gas **upper** screen passes,
with maximum active chamber gas temperature 344.127 K.

However, venting cools the modeled active chamber gas to **220.761 K
(-52.389 C)**. No verified lower seal/assembly temperature rating was included
in those gates. A short gas transient is not the same as the body or seal
temperature, but neither may be assumed harmless. Therefore “temperature
checks pass” must not be expanded into a complete thermal/hardware claim.
Finite caliper-body heat storage is being joined separately; exhaust cooling,
seal response, moisture and actual assembly limits remain explicit questions.
The [public seal-temperature audit](n10-seal-temperature-boundary.md) confirms
that a seal material family is not an assembly-specific low-temperature rating.

## Retained reporting failure

After saving the complete physical result, the frozen wrapper exits with code
1 from its known capacity-schema error in `n10_service_pressure_window.py`:
`TypeError: object of type 'float' has no len()`.

The actual observation is scalar brake capacity. The separately tested reviewer
uses that schema, verifies every physical source hash and adds the explicit
pressure/temperature checks without modifying the original receipt. Wrapper
reporting did **not** succeed; physical completion and reviewed acceptance are
separate recorded outcomes. The original failed reporting code stays frozen
through the paired campaign so the repeat uses identical physical sources.

## Completed temporal and restart checkpoint

The fresh 1e-8 repeat completes the physical cycle in 3729.303 s (excluding
setup). It retains the same final wrapper reporting failure; the independent
immutable-input review passes. All 25 temporal comparison checks pass across
1685 scheduled observations, including every bank state and controller memory.
Maximum paid-length disagreement is 1.29e-11 m, paid-speed disagreement
1.30e-8 m/s, chamber-pressure disagreement 4.36e-5 Pa and event-time
disagreement 1.72e-9 s. These are numerical agreement, not measurement accuracy.

Receipts: `work/n10-armed-bidirectional-service-tight-review-v1` and
`work/n10-armed-bidirectional-time-comparison-v1`. Together with the exact
motion and hold replays below, this seals the declared supported service
checkpoint. It does not close N10, thermal suitability, endurance or free-body
integration. The old failed prefixes and weaker thermal/arming candidates
remain failed. No further tolerance-only baseline mission is planned.

The actual trace was rendered and inspected in
`work/n10-armed-bidirectional-service-figure-v2/service-trace.png`. V1's legend
partially obscured the cold exhaust minimum; v2 moves it clear of that result.
The figure does not animate a failed solver prefix or represent a free wearer.

## Exact isolated-tail replay

The first replay (`work/n10-armed-bidirectional-tail-replay-v1`) completes
70 intervals with small energy residuals but **fails exact final-state match**.
Its helper repeatedly added 10 ms; the original sampled controller also clips
each interval to its absolute next sample clock. Those floating-point schedules
are not identical. The failure was not excused as “close enough.”

The helper now restores the saved absolute epoch, sample index and sample
period. An explicit clock-only counterexample checks that it matches the
original scheduling rule and differs from the old accumulated-step helper.
Nine selected new/legacy replay checks pass in 0.900 s, unchanged sources:
`work/n10-absolute-tail-clock-tests-v2`.

The fresh physical replay (`work/n10-armed-bidirectional-tail-replay-v2`)
then matches **every final physical state exactly**, over all 70 intervals
from 16.14 to 16.84 s. Maximum interval energy discrepancy is 5.82e-10 J;
elapsed time is 167.865 s and physical sources are unchanged. The replay now
also retains its complete final state and expected-state hash for diagnosis.
This closes this isolated-tail check, not all-phase restart or time refinement.

The independent fresh-process **motion/settling replay also passes**:
`work/n10-armed-bidirectional-motion-replay-v1`, 516.171 s. It reproduces the
actual 13.0-to-15.4 s segment with exactly matching final physical state and
sampled integral-controller memory. Maximum global energy residual is
5.82e-9 J and physical sources remain unchanged. These two phase replays do
not substitute for the still-running fresh full-cycle tolerance comparison.
