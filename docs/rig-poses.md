# Sixteen poses for the virtual rig

The [pose library](../project/rig-poses.json) summarises **7,910 simultaneous observations of one performer**. Each pose combines typical directions from one group of similar frames. The collection includes separate left and right steps, a forward lean, turns and one- and two-arm reaches. The order has no timing meaning. Transitions in the viewer are synthetic.

The source is the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. The [earlier marker study](body-lateral.md) identifies the two playground climbs. The [extractor](../scripts/rig_poses.py) verifies the local files against the [existing digests](../work/body-lateral-v1/protocol.json) before reading their 120 Hz point coordinates. A frame must have every named marker, including those used for sign checks. No gaps are filled.

| Clip | Complete | Omitted | Right shoulder to right of left | Front waist ahead of back | Clavicle ahead of C7 | Both toes ahead of heels |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01_02 | 3,728 | 618 | 3,728 | 3,728 | 3,728 | 3,728 |
| 01_04 | 4,182 | 116 | 4,182 | 4,182 | 4,163 | 4,182 |

## What the vectors mean

X points to the performer’s right along LBWT to RBWT. The right back-to-front waist vector sets forward after removing its lateral component. In the original coordinates, up is the normalized cross product of right and forward. The export orders components as **right, up, forward**. This swaps the last two axes relative to right, forward, up. In exported coordinates use `torsoRight × torsoUp` for torso forward.

- **Torso.** The origin is midway between the back waist markers plus half the forward depth. Torso up points to the shoulder midpoint. The shoulder line points right after projecting out torso up. The basis is orthonormalized again after taking medians. Shoulder motion can influence the apparent trunk rotation.
- **Arms.** Each side runs from SHO to ELB to WRA. The wrist uses one marker, so forearm rotation and marker placement can shift the apparent direction. Raised means the wrist is above its own shoulder in pelvis coordinates. The single left reach has a bent elbow and a downward-sloping upper arm.
- **Legs.** Each side runs from a waist proxy to KNE to ANK. The right proxy is midway between RBWT and RFWT. The left is its reflection across the pelvic midline because the second clip lacks LFWT. The proxy is above the hip joint and can understate thigh lift. These directions cannot recover joint centres, limb twist or foot contact.

## How much variation is hidden?

Frames are grouped by which wrists are raised. Among frames with neither raised, each outer 5% of projected shoulder turns gets a separate group. The remaining low-wrist frames form six groups, each single-wrist category two and the two-wrist category four. These exploratory choices follow inspection of the recordings and give less frequent postures a place in the viewer. All four two-wrist poses come from 01_04.

Within each category, grouping starts at the normalized coordinate median of the ten unit vectors. Each new seed comes from the 95th percentile of distance to the nearest existing seed. Assignment uses summed squared vector differences over all ten directions together. The extractor alternates assignment and normalized component medians until assignments stop changing. No raw frames, timestamps or trajectories are exported.

The pooled root mean square angular difference from each frame to its group pose is **13.5°**. Across groups it ranges from 3.15° to 24.12°, highest for the right turn. These values describe spread within the source recordings. They cannot establish anatomical accuracy, predict garment movement or validate fit across the project’s mass range.

## Comparing the two recordings

`byRecording` keeps the pooled group assignments and recomputes each median separately within each recording. Subsets with fewer than 30 observations are omitted. Clip 01_02 contributes nine poses using all 3,728 complete samples. Clip 01_04 contributes 15 poses using 4,174 samples. Its eight forward-lean samples remain in the pooled estimates only. Eight pose IDs occur in both clip-specific sets. Comparisons across all available poses include a difference in pose mix. Restricting comparisons to shared IDs removes that difference, though both clips still informed the group definitions.

With NumPy and ezc3d, run `python -B -m unittest scripts.test_rig_poses`. If ezc3d is installed only in `tmp/pose-study`, first set `$env:PYTHONPATH='tmp/pose-study'` in PowerShell. The offline tests include exact reproduction when both C3D files are in that folder. A fresh export with `python -B -m scripts.rig_poses --output tmp/rig-poses-repeat.json` uses cached files when available and otherwise retrieves each missing recording from CMU in a temporary directory. Both paths verify the same SHA-256 digests.
