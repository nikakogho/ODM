# Do the five recovered drawings also pass the standing test?

**Yes. The revised right hip panel increased the combined count from 103 to 108 of 128 drawings.** Both comparisons hold the upper equipment rows 10 mm closer to the body, use the same pose samples and include the same finer right thigh checks. Four recoveries came from the first group and one from the second. No previously passing drawing was lost.

[Joint calculation](../scripts/nine_hip_joint.py) | [Results](../project/nine-hip-joint.json) | [Panel comparison](nine-hip-cell.md) | [Standing assumptions](nine-donning.md)

## Compare on the same drawings

Each model had to clear the harness and equipment in 27 sampled poses. With its own dimensions held fixed, it also had to stand in the model at every wearer mass from 60 to 120 kg, on each of nine frame variants. The last column requires the same drawing and setting to pass separately with both equipment estimates. The equipment masses are two discrete examples.

| Fixed placement | Clear geometry | Pass with 30.51 kg gear | Pass with 31.56 kg gear | Pass with both |
| --- | ---: | ---: | ---: | ---: |
| Earlier panel, original checks | 112 | 111 | 104 | 104 |
| Earlier panel, refined thigh checks | 111 | 110 | 103 | 103 |
| Revised panel, refined thigh checks | 116 | 115 | 108 | 108 |

The earlier 105 count allowed a second equipment setting and used only the original meshes. It does not isolate the panel change. For this comparison we kept the original two meshes for all surfaces and added two finer checks for the right hip panel against the right thigh. We repeated the earlier standing calculations with their original mass centres. No mass or stiffness change has been estimated for the panel.

## What still fails?

Twelve drawings had a harness conflict. Another eight cleared the surfaces and missed a standing check with the heavier equipment estimate. The two groups finished at 53 and 55 of 64. In the earlier sensitivity test, shifting the assumed heel forward or back by 2.34 mm changes the revised combined result to 101 or 114 respectively. The heel assumption matters more than the five recovered cases.

Keep the curved panel in the next comparison. Check the opposite turn before assuming a benefit on both sides. The sample covers left turns and a right step. These surfaces have no thickness and can miss conflicts between sampled poses. This comparison cannot establish actual fit, a working adjustment, loaded motion or human suitability.

## Reproduce

Generate the two scratch files from the [panel comparison](nine-hip-cell.md#reproduce). The joint calculation reruns the earlier pose flags or accepts the same optional local cache after checking its hashes. The output contains aggregate counts only.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hip_joint --folder tmp/hip-repeat --output tmp/hip-joint-repeat.json
python -B -m unittest scripts.test_nine_hip_joint
```
