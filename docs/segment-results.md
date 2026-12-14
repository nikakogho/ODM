# Do the rear boxes fit the climb model?

**The drawing puts the weight farther back than the simulation allows under both equipment splits tested.** At 120 kg neither split produced a verified forward climb with enough force at both contacts. The [follow-up simulation](spatial-start.md) separates the position of the equipment from the body and tests whether the model can balance.

[See the comparisons on the desk](http://127.0.0.1:8765/#carried) · [Why the boxes moved](pack-tilt.md) · [Previous balance study](carried-middle.md)

## Where the weight went

The [inventory audit](../project/segment-inventory.json) accounts for all 103 retained entries in the [62.143 kg estimate](carried-mass.md) by their original zero-based indices. Four earlier-stage entries stay excluded. The purchased pair still counts once. No entry has a measured assignment to either body segment.

* The rear boxes represent 17 entries totalling 35.337 kg.
* The archive links another four entries (9.483 kg) to that group by name. Whether the interfaces and supports would move with the boxes is unknown.
* The remaining 82 entries include a shared harness, two distributed line estimates and 79 entries without a segment assignment.

We asked how much gear **at most** could move with the lower body if the rear group moves with the upper body. Assigning everything else to the lower segment gives 26.806 kg (43.14%) for the boxes alone and 17.323 kg (27.88%) when the supports also move with them. Even the larger allowance excludes the earlier 45% and 50% trials under this interpretation. These extremes help test the model. They do not describe an installed arrangement.

## What happened in the virtual climb

For each row we recalculated the start, keeping 55% of person mass on the lower segment. We ran a quiet control and two opposite disturbances at both 0.50 ms and 0.25 ms. The table shows the lowest share of wall force at either contact over all force evaluations at the finer step. The project uses 10% as a comparison threshold.

| Person | Upper gear | Quiet | Forward | Reverse |
|---|---|---:|---:|---:|
| 60 kg | Boxes | 39.48% | 39.80% | 24.67% |
| 60 kg | With supports | 42.80% | 26.04% | 35.14% |
| 110 kg | Boxes | 36.27% | 13.77% | 33.34% |
| 110 kg | With supports | 10.96% | Tilt stop, unverified | 10.96% |
| 120 kg | Boxes | 28.62% | **5.67%** | 29.37% |
| 120 kg | With supports | 11.40% | Tilt stop, unverified | 11.40% |

All [36 runs](../project/segment-results.json) returned results. Fifteen of 18 pairs passed the comparison. The 120 kg boxes-only forward pair finished below threshold at both steps. The other two forward pairs with stops lost contact in the sampled record at 2.04 s at both steps. Both coarser runs failed the body residual and interface mismatch checks. Both finer runs passed those numerical checks. We cannot verify the two stopped pairs. At 120 kg the sensor first recorded the tilt fault at 3.34 s and the frame log at 3.36 s. We kept both labels and the frame audit error.

The archived start check remains false because the previous equipment inputs differ. The new comparisons require the declared equipment split, correct segment totals, matched quiet starts, a common prefix, signed exposure, paired positions and loads, and agreement between the two time steps. We did not search intermediate splits. There is no monotonicity assumption.

## Why the drawing matters even when the climb passes

The [adapter](../simulation/src/odm_sim/e02_engineering_inputs.py) increases segment masses while keeping their centres and radii of gyration fixed. The upper centre stays at joint depth across the ten source traces. The [standing drawing](../scripts/segment_depth.js) places the boxes behind that point. We tested two assumed joint depths, the hip midpoint and waist centre, on each of 13 synthetic examples. These are alternative coordinate alignments. Neither is measured. We crossed them with each mass independently.

For upper mass M and radii of gyration about its centre, the implied depth variance is V = (rx² + ry² − rz²)/2 = 30,487.8 mm². If mass m sits a distance d behind that centre with internal depth variance w, the rest must sit an average of md/(M−m) ahead to balance it. Even giving that remainder zero internal variance requires

    V ≥ (m/M)w + m d²/(M−m).

Only the 35.337 kg group is position-constrained. In the second split the supports add to M and are free to move anywhere in this calculation. The [depth comparison](../project/segment-depth.json) first places the group at the midpoint between boxes. It then reconstructs the [132 loose placements in 32 orientations](pack-offset.md), including each uniform rectangular proxy's depth variance (depth²/12) and the spread of their centres. The group centre can move up to 32.0 mm toward the wearer within the boxes.

Across the seven sampled masses from 60 through 120 kg in 10 kg steps, neither split met this necessary condition in any of the 4,224 variants at 0, 11, 16 or 28 mm additional rear displacement. The most favourable case, 120 kg with supports, allows the midpoint at most 259.49 mm behind the assumed joint. The closest drawing is 261.75 mm before adding displacement and 272.75 mm with 11 mm added. **A 3 mm change in assumed joint depth could reverse the closest exclusion.** This is evidence about consistency between two models. It cannot establish whether a real pack can fit.

## Could a different split explain the drawing?

We [solved the same inequality](../project/segment-limit.json) for the minimum remaining upper mass u = M−m, with no prescribed gear split. At equality,

    V u² + m(V−w−d²)u − m²d² = 0.

At 11 mm the most favourable uniform placement needs 70.81 kg besides the boxes on the upper segment. Even putting all equipment there leaves too little at 60, 70, 80 and 90 kg. At 100, 110 and 120 kg the most gear that could be on the lower body is respectively 1.60%, 8.84% and 16.08% of the inventory. Those are necessary bounds on one axis, with the most favourable origin across all examples. They establish neither a complete inertia tensor nor a climb result. Dropping all internal variance while retaining the shifted group centre reduces the requirement to 67.19 kg and changes the 90 kg conclusion.

The next comparison should separate body and equipment mass properties, keep an unchanged centred control and check how the solver treats shifted centres, contact coordinates and products of inertia. No hardware or human use decision follows from these runs.

## Reproduction

Use fresh output paths from the repository root. The inventory, inverse check and offline tests use tracked data. The depth export and climb collection also use the previously verified local span traces under `tmp/span-motion-v1`. Raw simulation logs remain local.

```sh
python -B -m scripts.segment_inventory --output tmp/new-inventory.json
python -B -m scripts.segment_depth --output tmp/new-depth.json
python -B -m scripts.segment_limit --output tmp/new-limit.json
python -B -m scripts.segment_cases --folder tmp/new-boundary
python -B -m scripts.segment_results --folder tmp/new-boundary --output tmp/new-results.json
python -B -m unittest scripts.test_segment_results
node --test scripts/test_segment_view.js
```

The exporters check the tracked inputs. The paired report includes elapsed times, so compare case identities, audit fields, outcomes and numerical values across runs.
