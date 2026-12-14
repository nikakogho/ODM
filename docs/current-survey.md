# Does the revised drawing work across the size range?

**Keep both shoulder shapes in the comparison.** The inward curve helped on [recorded arm movements](shoulder-map.md), but it also brought the shoulder strips into the head or neck on more builds. At the original resolution the new model flagged 956 of 5,428 builds across two poses. The earlier [Lower bands](combined.md) drawing flagged 943. The [dashboard](http://127.0.0.1:8765/#range) shows each mass group.

## Compare the same builds

We use [paired survey dimensions](rig-profiles.md) within 60–120 kg. Each record supplies dimensions to the model, never a mass-based size assignment. Equipment is represented separately by fixed-size blocks that rotate with the rear panels. We use the original wrist directions throughout. Each build appears once per pose. A build in the last row counts once even if both poses had a problem.

| Pose | Lower bands | Current | Newly flagged | Newly clear | Current on finer grid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standing | 934 | 946 | 12 | 0 | 949 |
| Right knee raised | 44 | 59 | 15 | 0 | 65 |
| Either | 943 | 956 | 13 | 0 | 960 |

At 56 points per ring the earlier model flagged 946 builds in either pose. The current drawing added 15 and cleared one. Both resolutions showed zero equipment overlaps. The broad harness count includes panel or band crossings with the body, folds, panel overlaps, degenerate surfaces and the two thigh bands crossing each other. A separate check found one current drawing with a panel crossing the belt in the step at each resolution. One panel fold also appeared at each resolution. The [paired follow-up](panel-exception.md) found both events in the same right-step drawing on all three grids.

### Where the differences came from

The models differ at the waist rim, connecting panels, lower belt edge and shoulder strips. Compare named contacts to distinguish their effects.

- Each shoulder strip crossed the body on 39 builds, up from 25. Looking at the left strip, 13 builds gained a head crossing and two gained a neck crossing. A build can have both. The finer comparison also showed increases. Both the neck and the head move rigidly with the torso here.
- Each hip panel crossed the body on four builds instead of twelve. That local improvement cleared no entire build at the original resolution.
- Holding the revised panel and shoulder geometry fixed, switching just the lower belt edge changed zero belt-to-body pairs. Neither of these poses reproduced the belt-to-thigh problem seen in the [recordings](belt-curve.md).
- The two thigh bands crossed each other on 694 builds at both resolutions. The [thigh study](thigh-shape.md) shows how strongly this depends on the assumed body outline and stance.

### What this decides

The 13 aggregate examples missed a tradeoff visible on individual survey dimensions. Test a shoulder curve that retains the earlier shape near the head and neck and changes only the lower front section. Compare both the survey and the recorded movements before replacing the current reference. Diagnose the isolated panel fold and belt crossing separately.

The highest group includes just 58 survey records, 28 of them flagged. These counts describe a military survey and a simplified drawing. They cannot predict a wearer's fit or validate a single adjustable size. Each model is still redrawn for each set of body dimensions. No donning mechanism, material response, load support or human use has been established.

## Repeat

[Aggregate comparisons](../project/current-survey.json) include paired additions and removals, named contacts and seven mass groups. The 28-point run checks the earlier aggregate totals, named issues and mass groups before the 56-point comparison. The survey loader verifies the pinned public input files and reproduces the 13 profile summaries. Only aggregate results are stored.

```text
node --test scripts/test_belt_between.js
python -B -m scripts.current_survey --output tmp/current-survey-repeat.json
```

The Python command needs NumPy, Node and access to the same survey mirror as the profile study. Use a new output destination.
