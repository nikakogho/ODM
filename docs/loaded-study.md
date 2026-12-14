# Does the moving model reach the balanced pose?

The [later four-point test](start-shift.md) measures sensitivity to shifting an already balanced model with lighter gear. The original approach to balance remains a separate question.

**It reaches nearly the same pose, but loses contact on the way.** Inserting the previously calculated equilibrium into the moving model works at time zero. Starting from the original pose is a different test. With the two contacts fixed from the beginning, the load on at least one drops to zero before the model settles. A final balance check alone misses this failure.

[Dashboard](http://127.0.0.1:8765/#carried) | [Layout and static checks](packed-study.md) | [Original preparation](../project/loaded-settle.json) | [Imported poses](../project/loaded-start.json) | [Fixed contacts during preparation](../project/loaded-fixed.json)

## Three ways to start

These checks use the same synthetic short 60 kg body and 40 kg of equipment. The percentages show the weaker contact's share of the wall force. The model requires at least 10%. Results below use the finer 0.5 ms initialization step where applicable.

| Initialization | Lighter gear estimate | Heavier gear estimate |
|---|---:|---:|
| Original preparation, then find two contacts | 3.59% | 1.22% |
| Insert balanced state at +15 mm | 12.08% | 10.00093% |
| Insert balanced state at +20 mm | 12.25% | 10.19% |
| Fix contacts for +20 mm, start from original pose, lowest during setup | 0% | 0% |
| Same run at four seconds | 12.24% | 10.19% |

The two settings are offsets in the virtual wall model. They give different solved poses. The heavier estimate at +15 mm barely meets the threshold. None of the checks is an ascent or a demonstration of human suitability.

### The original preparation settles in a different pose

The [original preparation check](../scripts/loaded_settle.py) first lets the existing wall model react to the moving centre of mass for four seconds. Both equipment estimates pass the five final checks on speed, acceleration and joint separation. The subsequent contact solver can reproduce the required force and moment, but requires about 44 or 46 mm of rearward translation and fails the minimum share. Both translations are outside the 20 mm comparison window. Halving the step from 1 to 0.5 ms made no material difference.

### The calculated state is consistent at time zero

The [import check](../scripts/loaded_start.py) sets both segment orientations from the static solution, reconstructs their positions from the original suspended geometry, and sets body velocities to zero. It retains the centred control's remaining simulation state, updates the two tension and length diagnostics, and checks a local JSON round trip of the runtime object. The two-contact law is present from the first force evaluation.

All four imposed poses match. Re-registering contacts against their own load checks internal consistency. The stronger evidence comes from evaluating the full equations of motion with those positions frozen. Initial segment accelerations remain below 0.00000001 in metres or radians per second squared. Independent joint and force checks and one small integration step versus two half steps are recorded in the results.

This is a local simulation import. The original sealed scenario loader rejected the changed whole-body centre of mass. The archived checkpoint and its acceptance criteria remain unchanged. The experimental runtime has its own integrity digest and carries no inherited acceptance. A successful in-memory check does not show that the default workflow can reach the pose.

### Fixing the contacts early exposes the transient

The [fixed contact check](../scripts/loaded_fixed.py) carries over just the chosen local contact coordinates. It starts again from the original model geometry with the revised mass properties. The upper segment starts about 0.20 radians away from the calculated orientation. At four seconds the difference is below 0.00004 radians. The final speed, acceleration and joint checks pass at both time steps.

The weaker contact first fell below 10% at 69 ms in all four runs. One contact first carried zero at 87 to 88 ms. No sample lost both contacts at once. We count sampled integration states separately from the intermediate evaluations inside each step. A sampled loss means the simulated contact carried no normal force. It does not measure a physical separation distance.

## What changed in the body model

The [mass calculation](../scripts/loaded_body.py) first reproduces the archived centred control's initialization and wall setting hashes. The revised model preserves the starting joint, lower geometry and mount positions. The lower segment contains 33 kg of person mass and 16 kg of centred equipment. Its equipment layout is still incomplete. The upper segment combines 27 kg of person mass with 24 kg of equipment.

The eleven boxes account for 23.26 or 23.46 kg. The remaining 0.74 or 0.54 kg is a point mass at the centre of the four front boxes. We use the hip convention and uniform box densities. The full inertia matrix includes the coupling between height and depth. The tests independently sum eight weighted points per solid and compare every matrix entry. No physical mass distribution has been measured.

**Follow-up after the [gear weight comparison](reference-weight.md).** Find out how far the virtual start can differ from the calculated pose while keeping both contacts loaded throughout preparation. Keep the same two gear estimates and the existing 10% criterion. Check both time steps and stop before an ascent.

## Reproduce

Use Python with NumPy and Node. Each command writes to a fresh file. Downstream checks use the committed upstream results. The last script uses four isolated workers. The unit tests check the recorded comparisons without repeating the four-second runs.

```sh
python -B -m scripts.loaded_settle --output tmp/active.json
python -B -m scripts.loaded_start --output tmp/registered.json
python -B -m scripts.loaded_fixed --output tmp/fixed.json
python -B -m unittest scripts.test_loaded desk.test_server
```
