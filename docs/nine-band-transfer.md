# Does the height setting matter when the left hand passes the box?

**The lowest setting, labelled tall, cleared 88 of the 108 earlier fit and standing passes.** It cleared every drawing that any of the three settings could recover on this frame. The remaining 20 had a left hand crossing at every setting. Matching a setting to the nearest reference stature cleared only 62 of those 108.

[Aggregate comparison](../project/nine-band-transfer.json) | [Calculation](../scripts/nine_band_transfer.py) | [Earlier survey](nine-band-survey.md) | [Recorded counterexample](../project/nine-band-replay.json)

## Fixed settings on frame 3817

The comparison uses zero-based frame 3817 of clip 01_04. The [previous 58 samples](nine-band-survey.md) cleared all three heights on every survey drawing. Adding this frame gives the same counts as testing it alone.

| Height choice | Storage clear across 128 | Storage clear among earlier 108 |
| --- | ---: | ---: |
| Short reference | 97 | 77 |
| Middle reference | 67 | 50 |
| Tall reference | 108 | 88 |
| Nearest reference stature | 79 | 62 |
| Best setting after seeing results | 108 | 88 |

The two counts of 108 refer to different groups. All 20 prior misses clear the storage check at the tall setting, while 20 earlier passes fail it. Moving from the short setting to the tall setting recovers 11 prior passes and loses none. Moving from the middle setting recovers 38 and loses none.

Both mesh resolutions identify the same failed drawings at each height. Every storage failure involves the left hand and the left box. Three middle-setting failures also involve the left forearm. No storage conflict with a primary harness surface or existing equipment was recorded. Separately, the baseline harness check found four left hip conflicts with the thumb, including one with the hand. All four were among the earlier 20 misses.

## What transfers

We used the same 1.501 L pair and [three fixed heights](../project/nine-band-adjust.json). The nearest rule uses the same synthetic statures as the prior survey. The best available setting must remain fixed for a drawing across the samples. The earlier 108 identities were recovered from the right hip panel comparison and the standing screen at both gear estimates. No balance calculation was repeated for the changed mass distribution.

The synthetic controls are separate from the 128 drawings. The original middle and tall failures recur with the same measured overlap on both meshes. The middle control clears this frame at the two other settings. The tall control still fails at all three.

The frame was selected because of a known failure. It tests the same left hand movement across different drawings. It cannot establish which setting would work best across a full recording, what movement would occur under load or whether anyone could use the system.

## Repeat locally

Use the verified clips, survey inputs and original [turn records](nine-turn-pair.md#reproduce). Keep the drawing-level batches local and use fresh paths.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_band_transfer --folder tmp/transfer-repeat-618
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_band_transfer --folder tmp/transfer-repeat-618 --turns tmp/turn-531 --output tmp/transfer-repeat-618.json
python -B -m unittest scripts.test_nine_band_transfer
```
