# Can the rear boxes balance before a climb?

**The original simulation settled. Moving the same estimated weight behind the torso left it rotating at all three wearer masses.** The problem appeared before a climb could start. A separate calculation found that keeping the lower body in its old pose would require the upper wall contact to pull. The virtual wall can only push.

[See the balance comparison](http://127.0.0.1:8765/#carried) · [Why the previous weight split mattered](segment-results.md) · [Starting states](../project/spatial-start.json) · [Mass properties](../project/spatial-sweep.json)

## What changed

We kept the person and the 62.143 kg equipment estimate separate. The lower segment still carries 55% of person mass and all 26.806 kg outside the two boxes. The 35.337 kg rear group moves with the upper segment. This is one extreme of the inventory audit. None of those assignments are measured.

The drawing now changes the centre and rotational inertia of the upper segment. We treated the raised boxes as two uniform solids of equal mass with the earlier 11 mm displacement. We aligned the simulation joint with either the hip midpoint or the waist centre in the standing drawing. The two choices change height as well as depth. These are assumed alignments. We used one middle example at every wearer mass for the starting tests.

| Wearer | Combined centre moves back in standing drawing, hip / waist | Final angular speed, hip / waist | Original start |
|---|---|---|---|
| 60 kg | 8.3 / 8.5 cm | 2.964 / 2.292 rad/s | Settled |
| 110 kg | 5.9 / 6.0 cm | 0.506 / 0.625 rad/s | Settled |
| 120 kg | 5.6 / 5.7 cm | 1.639 / 0.519 rad/s | Settled |

Speeds are the larger of the two segment speeds after four simulated seconds, using the corrected wall reference and the finer step. The original start check requires at most 0.01 rad/s along with four other conditions. No shifted case qualified for an ascent. The speed values describe failure of this particular initialization. Later postures during that failure have no physical interpretation.

## Which change caused the failure?

The [31 starting tests](../project/spatial-start.json) separate several possible explanations.

* **Three original controls.** At the original 1 ms step, reconstructed initialization and two-contact adjustment hashes exactly match the previous study at 60, 110 and 120 kg.
* **Twelve shifted starts.** Two alignments at each mass and steps of 1 and 0.5 ms. We kept the starting joint, lower frame and upper attachment coordinates fixed in world space to within 2 × 10⁻¹⁵ m. The old settling model computes wall contact using the combined centre of mass. Moving that centre opened an artificial 47–86 mm gap. All twelve failed. This alone could have explained the failures.
* **Twelve starts with the wall reference restored.** We subtracted the rotated centre shift and its angular velocity contribution from the contact calculation at every evaluation. This recovers the original geometry reference in the current pose. The true combined centre still sets the moment arms. All twelve began with the original 5.58 mm of simulated compression, subsequently lost contact during at least one evaluation, and failed both speed and both acceleration checks. All twelve passed the final joint position check. Halving the time step agreed on these outcomes. This does not prove trajectory convergence.
* **Four inertia controls at 120 kg.** We gave the centred model each new inertia tensor without moving the mass centre. Both passed the starting checks and contact adjustment at both steps. These artificial controls isolate a variable. They cannot represent the boxes as drawn.

The virtual settling stage uses a movable wall reaction before the two fixed contacts are registered. The second comparison corrects its depth and speed reference. It does not replace this stage with realistic body contact. We never registered the two contacts on a failed start.

## Why just waiting longer may not help

As an independent check, we held the lower body in its original settled pose. In this solver the external lines and wall contact act on the lower segment. The upper segment has gravity and an elastic joint at rest. Its pitch balance is

    0 = joint torque + upper weight × (y sin θ + z cos θ).

Here y and z are the upper centre coordinates relative to the joint. The [joint law](../simulation/src/odm_sim/stage08a_multibody_3d.py) gets stiffer beyond its soft limit. Throughout these cases, upper weight times the centre distance is smaller than even the initial pitch stiffness. The torque decreases strictly on the tested branch, so the bracketed root is unique. The three centred solutions agree with the settled upper angles to within 0.005 degrees.

With the boxes behind the torso the upper angle would have to change by 26–37 degrees, beyond the model's soft limit in all six cases. We then kept the other external loads fixed and allowed the two contacts to share their original total normal force freely. The change in gravity moment divided by that force would move the centre of pressure down 1.21–1.42 m. The contacts are only about 0.75 m apart. Every solution requires a negative upper force. We reconstructed the reference force from elastic compression at rest, reproducing the recorded minimum share to within 0.0001. This approximation is small compared with the deficit.

This rules out **reusing that lower pose and those loads** in the simplified model. A different posture or a different distribution of mass could change the result. The next check should allow the lower body to rotate and test whether the combined equations admit an equilibrium before another timed simulation.

## Mass properties and checks

The [mass calculation](../scripts/spatial_body.py) uses the archived radii for the upper person fraction, an assumption inherited from the original model. The centred arithmetic control assigns the same radii and centre to the cargo. For displaced cargo the combined inertia about the new centre is the sum of the two central tensors plus

    (m1 m2 / (m1 + m2)) × (|d|² I − d dᵀ),

where d separates the two centres. The [solver extension](../scripts/spatial_body.py) substitutes the full tensor and its inverse for this upper segment only in isolated workers. The original coordinate axes and joint law stay fixed. A rotated, spinning test with all three products of inertia checks force balance, angular momentum balance and matching joint accelerations. The original kernel is restored after exit.

We also checked 13 standing shapes and seven wearer masses with uniform boxes. For the middle example the [packing sweep](../scripts/spatial_sweep.py) rebuilt 4,224 previous loose arrangements of individual rectangular estimates. Each arrangement reproduced the earlier depth moments and produced nonzero products of inertia. At 120 kg the rearward upper centre shifts span 101–126 mm for the hip reference and 104–129 mm for the waist reference. In the latter set the largest difference in rotational energy relative to using just the diagonal is 18.4%, maximizing over spin directions. This value describes sensitivity to the choice of axes. We did not simulate those individual packings.

## Reproduction

Use fresh paths. The reports pin source hashes, scenario inputs and the reference pair. The raw worker outputs stay local. The control preparation uses the same reference archives as the earlier climb comparison.

```sh
python -B -m scripts.spatial_sweep --output tmp/new-sweep.json
python -B -m scripts.spatial_start --folder tmp/new-start
python -B -m scripts.spatial_wall --folder tmp/new-wall
python -B -m scripts.spatial_report --first tmp/new-start --second tmp/new-wall --output tmp/new-summary.json
python -B -m unittest scripts.test_spatial_body
node --test scripts/test_spatial_view.js
```

The simulations are virtual and unoccupied. These outcomes do not authorize human use.
