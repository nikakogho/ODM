# What changes when the arms go up?

A [Québec construction harness project](https://pharesst.irsst.qc.ca/rapports-scientifique/21/) considered movement and suspension separately. The [research team's presentation](https://medias.irsst.qc.ca/videos/2312_rvs_HD_Bertrand_fr_pdf.pdf) reports that one of the studied layouts ranked well during most movements but poorly for raising the arms. That matters for a climbing illustration with reaching movements. Separately, [NASA's treadmill comparison](https://ntrs.nasa.gov/citations/20000039308) compared different ways of sharing a load between the shoulders and waist during exercise. Neither study measures ODM or certifies a particular layout.

## Check against recorded motion

We asked whether a fixed shoulder location in an upper torso reference frame would reproduce shoulder markers more closely than using waist orientation. We used [two CMU playground climbs](body-lateral.md) of one participant. We fitted the average offset of each shoulder in one recording, then reconstructed both shoulder points in the other. All models receive the observed C7 position on each frame. None uses test shoulder points to establish its orientation.

| Orientation reference | Clip 01_02 | Clip 01_04 |
| --- | ---: | ---: |
| Back waist direction and trunk axis | **36.0** | 38.8 |
| Upper chest direction and trunk axis | 46.0 | 49.9 |
| Upper chest direction and upper spine axis | 47.3 | 50.5 |
| Alternative sternum marker and upper spine axis | 37.8 | **37.7** |

Errors are the root mean square of three-dimensional point distances in mm. We excluded 92 frames in the first clip and 38 in the second, leaving 4,254 and 4,260 complete frames respectively. The fourth reference was an exploratory sensitivity check added after the first three comparisons.

For the waist reference the error rose from 35.2 to 50.3 mm in the first clip and 37.4 to 43.6 mm in the second when comparing neither elbow above C7 with both above C7. The clips had only 96 and 1,148 both-raised frames respectively. This retrospective grouping uses the elbow projection along the trunk axis. It approximates arm elevation and cannot establish a cause.

**Keep the reach and asymmetric poses.** Simply changing which chest point defines orientation can reverse the ranking. A rigid offset leaves movement unexplained. The numbers describe markers on a single person. They give no physical clearance, harness slip, pressure or safety limit.

## Reproduction

The [script](../scripts/harness_shoulders.py) constructs orthonormal frames. The trunk axis runs from the back waist midpoint to C7. The upper spine axis runs from T10 to C7. Upper chest direction uses the cross product of the C7-to-CLAV vector and the upper spine axis, replacing CLAV with STRN in the fourth case. The first frame uses the back waist pair for its lateral direction. The [aggregate results](../project/harness-shoulders.json) retain all arm groups and percentiles.

Motion data came from the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. Use the same [reader dependencies and source hashes](body-lateral.md). Run `python -B -m scripts.harness_shoulders` and `python -B -m unittest scripts.test_harness_shoulders`.
