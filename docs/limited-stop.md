# A change in the simulated stop and a separate landing test

**One completed stop went 4.8 mm farther.** In the 120 kg comparison, limiting the simulated brake response reduced peak line tension by 117 N. The finer run timed out before the interruption. Treat this as a result at one time step only.

[Dashboard](http://127.0.0.1:8765/#overview) · [Stopping records](../project/limited-stop.json) · [Landing records](../project/heavy-return.json)

## Interruption above the floor

| Quantity at 0.25 ms | Original | Limited |
| --- | ---: | ---: |
| Greatest drop in three seconds | 78.41 mm | 83.22 mm |
| First low point after interruption | 0.356 s | 0.414 s |
| Drop at that first low point | 78.33 mm | 83.08 mm |
| Drop after three seconds | 77.78 mm | 82.80 mm |
| Peak line tension over the run | 1,039 N | 922 N |
| Equivalent brake work across both sides during the interruption | 105.16 J | 111.65 J |

The final request still reached its original maximum after 0.75 s. The ceiling first affected the shaft equations 0.265 s after the event. Small oscillations continued after the first low point. The absolute lowest point moved from 0.435 to 0.886 s, but was less than 0.15 mm below the first one in both cases. Using that time alone would exaggerate the change in the stop.

All four wall contacts remained loaded. The limited run met the original numerical checks, with maximum interface energy mismatch of 0.01634 J against 0.02 J. This comparison does not demonstrate identical motion, validate braking hardware or resolve the cost gap.

## Returning weight to the feet

In the [separate landing model](stance-return.md), the 120 kg case returned near its starting floor load on both time grids when given the length calculated from a previous landing. The one-reading estimate missed that length by about 0.2665 mm. The largest floor load discrepancy in the last second fell from about 235 N to at most 1.30 N. The wall still carried a horizontal load of about 117 N. Earlier contact loss was unchanged.

**Next decision.** Test whether the same virtual return can recover support using observations available during that run. Retain the one-reading and hindsight cases as controls. If it works on the middle drawing, check the shorter and taller bodies before refining the controller further.

## How we separated the two effects

The [original interruption](descent-loss.md) starts from support and has no floor. The model carries 30 kg of equipment, with 20% assigned to the lower segment. The comparison interrupts descent at 14.735 s. Detection is immediate and the electrical system stays powered. We changed one assumption after that event. Each coupled shaft's equivalent brake term follows the original request up to a hypothetical 40 Nm ceiling. This tests a change in the motion, separate from the [earlier calculation](stop-cost.md) that held the trajectory fixed.

The model's reported brake fraction describes the request. We checked the actual work independently. The paired energy histories agree exactly to the first clipped step. Neither clutch unlocked and neither limiter tripped. Both output shafts stayed within the work implied by the ceiling times the absolute angular displacement after the event. The calculation also checks for hidden direction changes using friction work. The simulated brake term includes transmission effects. No supplier part or independent protection system is modelled.

The 120 kg landing uses a **different simulation**. The [floor return](stance-return.md) uses the middle body drawing and assigns 7.01 kg of the same 30 kg to the lower segment. Active motors control the return. We compared the original single reading at 22 s with a target derived from the [static equilibrium at the earlier foot position](floor-return.md). The latter uses information from a previous run. Both runs reproduce the same approach, touchdown and initial impulse. This separates errors in choosing the endpoint from the ability of the model to transfer weight to the feet.

The two comparisons remain virtual and unoccupied. Neither supports human use.

## Runtime decision

The 0.125 ms run hit the existing ten-minute limit after 90,560 steps. All 567 saved frames matched the original run through 11.32 simulated seconds. This was before the interruption at 14.735 s. The analysis preserves the timeout and leaves the drop and comparison verdict empty. The 0.25 ms run took 444 s. At the observed speed a repeat of the finer case would likely exceed the same limit. We stopped the comparison here. Do not use the original fine result to fill that gap.

The original 0.50 ms run also failed its energy check. Neither that earlier failure nor this timeout establishes a physical outcome.

## Reproduce

Use the quiet archive and the energy folders described in the [energy audit](return-energy.md#reproduce). Write to new paths. Tests use tracked results only. The first command reports an error if the time limit expires before the intervention. The second command can still audit a completed run alongside that specific timeout using the saved frames. A faster machine may complete both runs.

```sh
python -B -m scripts.limited_stop_cases --original tmp/roll-cases-299 --folder tmp/check-cap
python -B -m scripts.limited_stop --folder tmp/check-cap --archive tmp/check-energy --output tmp/check-limited.json
python -B -m scripts.heavy_return --output tmp/check-heavy.json
python -B -m unittest scripts.test_limited_stop scripts.test_descent_loss scripts.test_stance_return
```
