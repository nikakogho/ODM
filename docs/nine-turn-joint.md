# What changes when the opposite turn counts?

**Keep the right hip curve as the comparison model.** Adding 24 right-turn poses preserved the same five recoveries. Curving the other side gained nothing in this sample. The combined result remains 108 of 128 drawings across the wearer range with both gear estimates.

[Geometry comparison](nine-turn-pair.md) | [Standing assumptions](nine-donning.md) | [Joint calculation](../scripts/nine_turn_joint.py) | [Results](../project/nine-turn-joint.json)

## Require the same drawing to pass every check

For each of two groups of 64 drawings we took the union of equipment and harness conflicts across poses. We then checked standing on the remaining drawings. Each had to pass all nine frame variants across the full 60–120 kg wearer interval at the original placement with the upper rows shifted 10 mm inward. The two gear estimates are separate cases. No mass or stiffness change is credited to the panel.

| Across 51 poses | Geometry clear | With 30.51 kg gear | With 31.56 kg gear | With both |
| --- | ---: | ---: | ---: | ---: |
| Original panels | 111 | 110 | 103 | 103 |
| Right curved | 116 | 115 | 108 | 108 |
| Both curved | 116 | 115 | 108 | 108 |

The [earlier comparison](nine-hip-joint.md) only refined the right hip and thigh meshes. The new comparison refines both sides. Repeating the first 27 poses gave the same counts even with this change. All five drawings that hit the harness on a right turn were already excluded by the original poses. Checking only the 24 right turns would have counted 114 at both equipment masses in each variant.

The right curve gained four drawings in the first group and one in the second, with none lost. This left 53 and 55 passes. Of the 20 misses, 12 had harness conflicts and another eight failed a standing check. Moving the assumed heel 2.34 mm forward or backward changes the total to 101 or 114. The counts describe drawings and sampled poses. They give no population percentage, material behaviour, working adjustment or guarantee of a successful return under load.

## Reproduce

Generate the scratch records from [the turn comparison](nine-turn-pair.md#reproduce). Use a new output path. The calculation checks input hashes and both original control rows in each group, then verifies the union of drawing identities for the full pose set. In the JSON, minimumKg describes only the geometry-clear subset in that row.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_turn_joint --folder tmp/turn-repeat --output tmp/turn-joint-repeat.json
python -B -m unittest scripts.test_nine_turn_joint
```
