# Are the three storage drawings in the earlier fit result? (#610)

**No.** The [108 of 128 comparison](nine-turn-joint.md) used individual survey records. The [short, middle and tall drawings](rig-profiles.md) are synthetic subgroup medians. None matches a member of the earlier set on all 13 drawing dimensions. We excluded mass from the identity test because wearer mass varies independently.

**The 1.90 L pair introduces a new conflict.** Without the proposed storage, the three drawings cleared the original geometry checks on all 58 poses at both main mesh resolutions. With the storage included, the left thigh band crosses the left box on the tall drawing in all seven additional frames. The earlier fit result cannot establish clearance for this new volume.

## What we matched

- The 108 result uses the right hip curve. The [earlier 105 result](nine-donning.md) used a different setting rule and precedes that change. We verified the same curve function as the [seven-frame storage check](nine-offset-guard.md), original left panel and revised right panel, right-side shift 0.5 in drawing units. The existing nine equipment boxes use the 10 mm upper-row adjustment. Each drawing keeps its own standing depth.
- We replayed the [51-pose protocol](nine-turn-pair.md) plus frames 1292, 1312–1315 and 1318–1319 of 01_02 on each of the three drawings. The original screen tests harness and equipment crossings on both meshes with additional hip-to-thigh checks at two finer resolutions. It excludes the new storage boxes.
- The standing comparison uses the original heel assumption, nine frame variants and separate 30.51 and 31.56 kg equipment estimates. Each drawing clears the modelled 60–120 kg interval at that setting. This calculation retains the earlier allocation of line mass.

Do not merge these results into a new fraction or carry the standing result over to the [shifted line mass](nine-offset-shift.md). The seven recorded frames give a direct comparison with and without the new boxes. We have not screened the original harness against every other recorded frame or demonstrated physical adjustment.

[Saved results](../project/nine-fit-audit.json) · [Comparison](../scripts/nine_fit_audit.py) · [Checks](../scripts/test_nine_fit_audit.py)

Run `python -B -m scripts.nine_fit_audit` with the verified pose and survey inputs and Node. The offline checks run with `python -B -m unittest scripts.test_nine_fit_audit`.
