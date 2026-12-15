# Which part of the return is sensitive?

**Check whether the model can get a usable reading across nearby approaches.** In the short 60 kg comparison, both the ideal estimate and the exact simulated foot position required stationary contact. Both stopped [before using the reading](nine-weighted.md). Both finished after [changing the approach](nine-reverse.md). More accurate position estimates alone cannot explain that difference.

## What changed the outcome?

- **Waiting.** Holding the requested length fixed after 22 seconds left the feet sliding. Floor force fell below 0.001 N by 23 seconds. [All four calculations](nine-dwell.md) stopped when the solver found two possible contact solutions around 23.1 seconds. The remaining wait is unknown.
- **Approach.** Starting at 20.5 seconds, the [reverse-step comparison](nine-reverse.md) added about 0.028 mm to the request by 22 seconds. That changed the approach before touchdown. All eight runs finished within 0.03% of initial foot load, yet lost contact twice. In one revised-weight run the load dipped to 88.14% during the last second. The request difference gives no physical accuracy requirement.
- **Timing.** Adding [a second reading at 22.8 seconds](stance-return.md) helped several drawings. On the [wider frame](nine-recovery.md), two readings recovered only 30–33% of initial foot load, compared with 17–19% using one. Exact foot position recovered nearly 100%. [Removing a pause](nine-floor.md) addressed a separate lift-off problem.
- **Position error.** The [balance estimate](nine-observe.md) assumes ideal simulated line measurements. On the short 120 kg model, a [−2 mm foot position error](nine-revised.md) stopped the return. The opposite error left about 86% support. This sensitivity concerns the estimate after contact, separately from the approach.

## One bounded comparison

Bracket the successful change with half and twice the added request. Keep the timing, two equipment weights, two time steps and estimator fixed. Compare stationary contact, unique position, completion, interruptions and minimum support over the last second. Keep the original failed approach as the control. If either neighbour stops or the grids disagree on completion, retain the result as sensitive. Otherwise report only the sampled range.

Stop there. The larger budget decision needs [a matched drive and battery comparison](nine-power.md) including reverse power. More precise timing on the existing virtual drive cannot resolve that mismatch.
