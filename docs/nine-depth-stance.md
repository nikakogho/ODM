# Can the pack clear the body and still balance?

**37 of 64 virtual bodies passed all three checks with the lighter equipment estimate.** At the largest spacing, every pack cleared the moving drawing and every paired model balanced at the start. The remaining 27 drawings had harness crossings. The smallest balance margin was just **0.52 mm** on a synthetic heel.

[Change the assumptions on the dashboard](http://127.0.0.1:8765/#overview) | [Pack clearance](../project/nine-depth-close.json) | [Paired dimensions](../project/nine-depth-inputs.json) | [Balance](../project/nine-depth-stance.json) | [Heel sensitivity](../project/nine-depth-edge.json)

## What the three checks mean

1. Do the nine equipment boxes stay clear of the body and harness?
2. Do the harness surfaces avoid crossing each other and the body?
3. Does the floor support point stay inside the drawn sole at the start with no line pull?

Each [survey drawing](panel-pilot.md) kept its own mass, height, body dimensions and pack setting. We chose that setting from the back of the standing model, rounded up to a 5 mm grid after allowing 2 mm. The table shows extra distance beyond that setting. Each choice stayed fixed through standing, a right step and 25 left-turn samples. The first two checks use both meshes and [lower thigh bands](nine-depth-lower.md). The third uses a separate static model.

| Extra distance | Drawings with gear hits | Harness issues | Failed starts | Passed all three |
| --- | ---: | ---: | ---: | ---: |
| 0 mm | 38 | 27 | 0 | 16 |
| 5 mm | 5 | 27 | 0 | 36 |
| 10 mm | 0 | 27 | 0 | 37 |

Columns overlap. For example, four of the five drawings with gear hits at 5 mm already had harness issues. The nine boxes crossed other surfaces in 164, 5 and 0 of 1,728 sampled poses respectively. All of these crossings were in turns. At 5 mm both meshes found the same box crossing the waist on five drawings, including four where the mannequin's thighs stayed apart. These equipment results also held with the earlier thigh rule.

## What changes at the ends of the weight range?

The paired sample spans 60.3 to 113.2 kg. To check the requested endpoints we separately assigned 60 and 120 kg to **every** shape. Those are artificial combinations. We use counts to compare assumptions on the same drawings. The [survey release](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx) gives reasons to avoid population estimates from the pooled data.

Each row below uses 10 mm extra spacing. The two equipment masses change only the [battery estimate](nine-pack.md). Neither represents a weighed assembly. The [cost estimate](nine-scope.md) uses different hardware from the motion simulation.

| Equipment | Wearer mass | Smallest margin | Failed starts | Passed all three | Failed starts with heel 2.34 mm forward |
| --- | --- | ---: | ---: | ---: | ---: |
| 30.51 kg | Paired | +0.52 mm | 0 | 37 | 1 |
| 30.51 kg | 60 kg | -4.78 mm | 7 | 36 | 10 |
| 30.51 kg | 120 kg | +4.23 mm | 0 | 37 | 0 |
| 31.56 kg | Paired | -2.79 mm | 2 | 36 | 8 |
| 31.56 kg | 60 kg | -8.58 mm | 12 | 32 | 23 |
| 31.56 kg | 120 kg | +0.12 mm | 0 | 37 | 1 |

A negative margin means the required floor support point falls behind the heel. At 60 kg with 30.51 kg of gear, even choosing the best of the three settings for each drawing **after seeing all poses** leaves one drawing unable to clear equipment and balance together. With 31.56 kg of gear the count is eight. This is a limit on the tested choices. It gives no adjustment procedure a wearer could use.

## What the model can tell us

The [calculation](../scripts/nine_depth_stance.py) balances the upper segment against a spring and sums the lower body, frame and upper moments about the joint. The lower fraction of wearer mass stays at 55%. Each drawing uses all nine earlier frame mass distributions. We require positive margin with every one. The 25 controls reproduce the [seven short-model positions](nine-depth.md) and nine archived starts at each equipment mass. [Independent checks](../scripts/test_nine_depth_stance.py) reconstruct the frame moments from the 16 segments and solve the upper balance by bisection. Frame differences changed margins by less than 0.01 mm within each of these comparisons.

The [paired data](../scripts/nine_depth_inputs.py) recover foot length, which exceeded the drawn outline on all 64 bodies by a median 28.93 mm. [The survey does not locate the heel contact edge](nine-heel-evidence.md). Length alone cannot tell us where to put it. With the lighter equipment and paired masses, the break-even rear reach from the joint varies from 50.26 to 63.40 mm. Moving the synthetic edge in either direction by [the difference between two existing drawings](nine-foot.md) holds everything else fixed. That contrast is not a measured error range.

**Keep 10 mm as the clearance comparison.** A smaller fixed setting gave up clearance without solving the light endpoint. Focus next on the remaining harness crossings. The surfaces omit thickness and pressure. The frame positions, body mass distribution and sole contact still rely on assumptions. These tests establish neither balance in motion nor physical fit.

## Reproduce

Use the existing survey and motion inputs with Node and the contact study environment. Use fresh paths. The stance replay verifies the archived inputs and all three clearance settings in memory. Reports contain aggregates only.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_close --output tmp/close-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_inputs --output tmp/inputs-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_stance --output tmp/stance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_edge --output tmp/edge-repeat.json
python -B -m unittest scripts.test_nine_depth_close scripts.test_nine_depth_inputs scripts.test_nine_depth_stance scripts.test_nine_depth_edge
```
