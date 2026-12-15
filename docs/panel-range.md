# Which panel adjustment helped at 60 and 120 kg?

**The same choice won or tied on each drawing across all four motions.** Separate width and length settings reduced peak edge error on 11 of 13 synthetic drawings. One scale worked better on the broad-chest drawing. The middle drawing tied. The simulations use 30 kg of equipment in addition to the wearer's mass.

[Choose a drawing on the desk](http://127.0.0.1:8765/#overview) · [Angles and paired scores](../project/panel-range.json) · [Reproduce the comparison](../scripts/panel_range.py)

## What changed with the simulated motion?

We froze each drawing's two [waist-matched alternatives](panel-waist.md) once, then applied each of the four torso movements to every drawing. The percentages are the largest absolute difference between a moving edge length and its target, divided by the target. There are 560 upper-panel edges per drawing. The table uses the finer time step.

| Wearer | Sole | Torso tilt | Worst with one scale | Worst with two | Broad chest, one → two |
| ---: | --- | ---: | ---: | ---: | ---: |
| 60 kg | Short | 6.94–7.40° | 20.12% | 11.04% | 8.06% → 9.91% |
| 60 kg | Long | 6.97–7.44° | 20.17% | 11.09% | 8.10% → 9.96% |
| 120 kg | Short | 12.56–13.79° | 27.17% | 18.78% | 14.71% → 17.01% |
| 120 kg | Long | 12.56–13.74° | 27.11% | 18.71% | 14.66% → 16.95% |

The short body drawing set the one-scale maximum in every replay. With two settings the maximum came from the middle-waist, larger-thigh drawing at 60 kg and the broad-hip drawing at 120 kg. These are labels for groups that differ in multiple dimensions. Thigh circumference alone cannot explain that result.

A possible way to choose between settings while putting the rig on is to compare the two **upright** edge errors after matching the waist. On these examples the smaller upright error also gave the smaller moving error. We noticed this after seeing the results. On the broad-chest drawing the two upright errors differ by less than 0.001 percentage points. Before relying on the rule even in the drawing model, test it on paired survey measurements and keep both fixed-choice comparisons.

## What was checked?

- We repeated the first three seconds of each [ascent](continuous-climb.md) using the original equipment split, with 7.01 kg below the waist. We checked every saved trace field and contact event against the [earlier runs](../project/shape-climb.json). The eight runs include both 0.50 and 0.25 ms integration steps, with 121 observations 25 ms apart per run.
- We recorded the two segment angles before updating each sampled state. The shorter-sole 120 kg angles matched the [original transfer](split-motion.md) exactly on both grids. All its joined scores reproduced. We used the [landmark alignment](../scripts/frame_fit.py) for each wearer mass and checked the rotations independently against upper pitch minus the change in lower pitch from flat.
- Halving the time step changed individual moving scores by less than 0.001 percentage points. Every moving maximum occurred on a lengthwise edge. The algorithm treats differences within one millionth of a percentage point as ties. Unsampled peaks remain possible.

## Scope

Short and long refer to sole geometry from the shorter and taller profiles. At a given mass the dynamics model holds the other body geometry fixed. We applied its relative torso rotation to the [13 synthetic body drawings](rig-profiles.md) separately. The first simulated stance was already tilted. The transition from upright to that stance is missing. These replays cannot establish fit throughout the mass range, an adjustment mechanism, material strain or suitability for human use.

Use Node and the simulation environment with a fresh output path.

```sh
python -B -m scripts.panel_range --output tmp/check-panel-range.json
python -B -m unittest scripts.test_panel_range
```
