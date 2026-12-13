# Can all six lengths stay fixed?

**Yes, if the surrogate can move relative to the carrier on an ideal sliding plane.** All 1,728 off-centre cases have a static solution under this assumption. The largest simulated slide was **3.63 mm**, and the largest carrier roll was **0.39°**. These are observations from the virtual model. No travel requirement, fit tolerance or prediction of real motion follows.

| What could move? | Off-centre cases balanced | What was held fixed? |
| --- | ---: | --- |
| [Neither body](contact-lateral.md) | 0 / 1,728 | All geometry |
| [Both together](contact-rotation.md) | 0 / 1,728 | Equal support lengths and relative pose |
| [Both together, with lengths released](contact-lateral.md) | 1,728 / 1,728 | Relative pose and orientation |
| [Bodies separately, on a frictionless plane](../work/contact-relative-v1/summary.json) | 1,728 / 1,728 | Two support lengths and four strap lengths |

**The change is the contact assumption.** The back contact is a point on the surrogate moving over an infinite carrier plane. The common-pose proof required all the strap directions to be perpendicular to the carrier's lateral axis. Here a relative displacement gives the straps lateral components. The carrier can tilt and the surrogate's forces can still balance. A common tilt by itself could never do that.

The [archived fixture](contact-fixture-test-plan-2026-10-23.md) describes a roller on the carrier facing the surrogate. That reverses which body supplies the surface. It has no measured contact law. Do not equate it to the new plane or assume these virtual states would be reached from rest.

## How the calculation works

The [protocol](../work/contact-relative-v1/protocol.json) was committed in `d7dcc029` before running. Each of the 432 centred cases supplies its own reference lengths. The offsets ±10 and ±25 mm move only the local mass centre. All four wall contacts remain frictionless. Each case is a separate static question.

1. Rotate the carrier about the wall normal. The two fixed lengths determine the eye midpoint on the branch below the anchors. In the wall plane the midpoint gap is perpendicular to the half-difference of the two projected line vectors. Its magnitude follows from their common length.
2. Allow two translations of the back point along the carrier plane plus relative pitch. The strap length equations are paired by symmetry. For a given relative lateral displacement, their two independent constraints determine the vertical displacement and pitch near the centred pose.
3. Find a stationary point of gravitational potential in carrier roll and relative lateral displacement. Use implicit derivatives of the two length constraints. Solve the four equations together starting at the centred state.
4. Rebuild all endpoints and forces. Check six lengths directly, the wall and back contact planes, nonnegative reactions, the 10% minimum row share and the twelve equations of separate-body balance. A stationary point alone is insufficient. The four wall reactions remain nonunique.

All 432 centred cases reproduced. There were zero numerical failures. The maximum absolute length error was below 10⁻¹⁵ m. All forces and moments balanced within 10⁻⁷ N or N·m. The minimum row share was 14.969%. A separate force-based calculation at nominal height, with a 120 kg surrogate and 40 kg equipment, predicted approximately +0.810 mm slide and −0.0929° roll for a small +10 mm offset. The nonlinear result agreed to the displayed precision.

The [checks](../scripts/test_contact_relative.py) also differentiate energy using endpoint constraints, test mirrored poses and replay the saved grid. An independent audit reproduced the report. The [solver](../scripts/contact_relative.py) uses NumPy and SciPy. Use a fresh output filename.

```powershell
python -B -m scripts.contact_relative --output relative-replay.tmp
python -B -m unittest scripts.test_contact_relative
```

Only existence in the specified virtual family is established. Uniqueness, dynamic stability, finite contact geometry, material behaviour, obstruction by the body and the path between poses remain open.
