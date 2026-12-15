# Wall pressure between touchdown and the final hold (#597)

**The 32 m model loses wall pressure during the transition at both solver steps. It still meets the earlier final-hold criterion.** At 22.8 seconds the finer saved trace shows zero wall force while the virtual feet carry 1,073 N. The coarser saved trace misses every such interruption.

## What the archives preserve

The [return calculation](../scripts/floor_return.py) records every 25 ms. The [landing summary](../scripts/landing_check.py) retains every fourth sample, giving 100 ms spacing. We checked ten readings from 22.0 through 22.9 s and ten from 23.0 through 23.9 s per completed run. The terminal 24 s reading is separate. The [saved report](../project/nine-wall-hold.json) keeps both the sampled minima and the independently recorded minimum across all solver ticks from 23 to 24 s inclusive.

Each pair shows 0.25 / 0.50 ms solver steps. The final column uses every tick in the hold.

| Drawing and wearer | Carried m | Zero readings at 22–23 s | Zero readings at 23–24 s | Minimum hold force N |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg | 50 | 0 / 0 | 0 / 0 | 21.22 / 21.19 |
| Short 120 kg | 50 | 0 / 0 | 0 / 0 | 12.73 / 12.72 |
| Tall 60 kg | 50 | 0 / 0 | 0 / 0 | 18.06 / 18.04 |
| Tall 90 kg | 50 | 0 / 0 | 0 / 0 | 3.21 / 3.18 |
| Tall 120 kg | 50 | Stopped | Unobserved | Unobserved |
| Tall 120 kg | 32 | 1 / 0 | 0 / 0 | 0.44 / 0.41 |
| Tall 120 kg | 10 | 0 / 0 | 0 / 0 | 1.68 / 1.65 |

The [solver-tick replay](../project/nine-range-landing.json) of the same two 32 m archives finds three separate interruptions per step size, totalling 74.75 / 56.50 ms. Sampling those intervals on this 100 ms clock reproduces the single fine reading and zero coarse readings. The other sparse traces cannot establish uninterrupted wall force during that transition.

## Why the original decision stands

The [22 s decision](../scripts/nine_expand_cases.py) tests a stationary reading and a projected endpoint. Both 50 m tall 120 kg controls stopped there and retain no return trace. The [positive wall check](../scripts/nine_return_matrix.py) applies during the hold starting at 23 s. The [separate minimum wall-share rule](../scripts/floor_return.py) applies when the feet are free. A loss of wall pressure with the feet loaded during the transition is therefore a separate finding. A positive final hold alone cannot establish continuous contact during the return.

Run `python -B -m scripts.nine_wall_hold` with the original [50 m](nine-inventory-runs.md), [32 m](nine-range-motion.md) and [10 m](nine-stock-motion.md) archives. No motion is rerun. Offline checks use `python -B -m unittest scripts.test_nine_wall_hold`.
