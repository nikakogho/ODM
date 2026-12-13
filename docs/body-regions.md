# Can one pattern represent both sides of the upper and lower body?

**Keep four regions visible in the design model.** Pairing each shoulder with the thigh on the opposite side gave the smallest average error in the first recording. Grouping shoulders together and thighs together narrowly won the second. One fixed grouping would hide that reversal. None of the pairings has a physical interpretation established here.

We used the [same CMU recordings](body-lateral.md) to examine three-dimensional changes across the full body. On each side, we measured the straight-line distance from the back waist marker to the shoulder marker and from that waist marker to the thigh marker. These four distances are independent of global orientation. They are chords between external markers, not surface paths, webbing lengths or adjustment travel.

### Error representing all four distances with a simpler model

Each column tests a recording using directions learned only from the other recording. Values are root mean square errors in mm across the four distances and all complete frames.

| Representation | 01_02 | 01_04 |
| --- | ---: | ---: |
| Four constant means | 29.12 | 24.33 |
| One shared variation | 9.51 | 8.66 |
| Upper pair and lower pair | 8.78 | **7.10** |
| Left pair and right pair | 7.99 | 7.51 |
| Opposite pairs | **7.47** | 7.18 |

The opposite pairing had the largest individual error among the paired models in the second recording, 59.53 mm versus 38.89 mm grouped by level. Rescaling each distance by its training mean gave the opposite pairing the lowest average percentage error in both recordings. Its margin in the second was just 0.01 percentage points. Both the recording and the chosen metric matter.

The [calculation](../scripts/body_regions.py) fits the leading principal component of each group after centring on training means. Each test frame is projected onto the frozen directions using all measured distances. This tests compression with knowledge of the whole pose. It does not predict an unseen point or an upcoming movement. The [separate lateral test](body-lateral.md) predicts thigh position from knee measurements.

The test kept 4,259 and 4,260 frames respectively. It required six named points and ignored duplicate tracks. It used the same two clips of one person as the earlier work. See the [full results](../project/body-regions.json) for normalized errors, side-specific errors and worst frames. Without matched surface motion and garment measurements, this cannot establish an actual connection between body regions.

The motion data were obtained from the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. Use the [same dependencies](body-lateral.md) and run `python -B -m scripts.body_regions` and `python -B -m unittest scripts.test_body_regions`.
