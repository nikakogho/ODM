# Does the old contact result survive a lighter machine?

**Do not carry the October fixture result into a lighter proposal.** With the same geometry, the 40 kg equipment comparison passed all six nominal cases. It failed six of the uncertainty cases. In three, equilibrium would require the lower contact row to pull on the wall. An ordinary unilateral contact cannot do that.

Even 60 kg of equipment missed the existing 10% minimum row share in one case. The old 66.743 kg comparator passed all 54. None of these equipment masses is a measured machine weight, a target or an instruction to add ballast.

## Static comparison

Each row holds the virtual equipment mass constant and varies the surrogate separately. The six nominal cases use the 60 and 120 kg endpoints at three static offsets. The other 48 cases combine the same offsets with all 16 October corners for surrogate mass, support height and the two centres of mass. The cases are deliberate stress tests. Fractions are not failure probabilities.

| Equipment only | Nominal passes / 6 | All passes / 54 | Negative reactions | Lowest row share |
| ---: | ---: | ---: | ---: | ---: |
| 5 kg | 0 | 13 | 25 | −38.83% |
| 10 kg | 2 | 23 | 16 | −32.78% |
| 20 kg | 5 | 37 | 9 | −21.99% |
| 30 kg | 6 | 47 | 6 | −12.63% |
| 40 kg | 6 | 48 | 3 | −4.44% |
| 50 kg | 6 | 51 | 0 | 2.78% |
| 60 kg | 6 | 53 | 0 | 9.20% |
| 66.743 kg (original) | 6 | 54 | 0 | 13.14% |

The only failing criterion at the lighter trial masses involved the lower row. A positive reaction below 10% misses the study margin. A negative value means the assumed contact state is mechanically inconsistent. The linear solver does not predict what happens after contact is lost.

## Why less mass changes the result

The two bodies have different centres of mass. Removing virtual equipment mass changes their combined moment relative to the wall forces. A smaller total force can therefore coincide with a more uneven distribution between the contact rows. Changing a real assembly could also move its own centre of mass. The study isolates the mass change.

At each fixed pose the equilibrium matrix has full column rank and stays constant. The gravity vector is linear in both masses. Each reaction and each row margin (reaction minus 10% of the total normal force) is therefore affine in equipment mass for each surrogate endpoint. Intersecting those inequalities gives approximately **61.328–81.772 kg** for this one frozen geometry over the tested poses. Checking both surrogate endpoints covers intermediate masses in the same fixed geometry. No continuous claim is made for body shape, moving contacts or the space between sampled poses.

The independent whole-body moment calculation agreed with the separate-body solver within 2 × 10⁻¹² N on the eight trial masses. The tests also re-solve 1 g either side of both computed endpoints. This is an algebraic check of a virtual fixture. The interval has no standing as a hardware or human rating. The [dynamic fault check](contact-convergence.md) uses a different, controlled pad and cannot validate this geometry.

## Decision and reproduction

Keep the original as a reference case. Require a fresh mass distribution and contact check for any new layout before spending on its parts. Preserve the lighter counterexamples as regression cases. The next comparison should test a genuinely different load distribution against these same cases.

[Protocol frozen in 059acad1](../work/contact-mass-v1/protocol.json) · [All results by pose](../work/contact-mass-v1/summary.json) · [Original model](../scripts/contact_fixture_design.py)

Run from the repository root with NumPy installed and a fresh output path. The offline tests also recompute all 432 cases.

```powershell
python -B -m scripts.contact_mass --output tmp/mass-check.json
python -B -m unittest scripts.test_contact_mass
```
