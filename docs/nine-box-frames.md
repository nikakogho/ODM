# What did the 730 samples miss?

**The 2.163 L volume intersects the right hand and thumb on the short drawing at frame 790 of clip 01_02.** The earlier schedule included frames 780 and 792 and missed the crossing. Both mesh resolutions reproduce it. This rules out that specific volume under the recorded poses.

[Recorded check](../project/nine-box-frames.json) | [Original whole-box result](../project/nine-box-witness.json) | [Calculation](../scripts/nine_box_frames.py)

## One recorded window

We replayed the original whole-box comparison on all 25 recorded frames from 778 through 802 at 120 Hz. Frame numbers start at zero. The larger 4.239 L chest control has crossings at all 25 frames. The smaller box has the following body crossings and no harness or equipment crossings in this window.

| Frame | Smaller box on both meshes |
| ---: | --- |
| 788 | Right thumb |
| 790 | Right hand and thumb |
| 795 | Right hand and thumb |

At frame 790 an edge sample on the hand lies 0.199 drawing mm inside the nearest box face on both meshes. A thumb vertex lies 0.846 mm inside on the coarse mesh and 0.888 mm on the finer one. These small geometric intersections are sensitive to the assumed body surfaces. They do not give physical penetration or a required displacement.

Frame 788 also triggered triangle clipping on both meshes. The finite vertex and edge samples found no interior witness there. We kept the triangle result and used frame 790 for the separate positive witness.

## The standing wall does not remove this example

At frame 790 the body stays at least 102.58 drawing mm inside the earlier standing wall plane. The smaller box stays 115.36 mm inside. The result holds on both meshes with the 60 and 120 kg standing references. A fixed plane cannot tell us which arm movements occur during a loaded climb.

## Scope and stopping rule

The two clips contain 7,910 valid frames. Of the earlier 730 samples, 728 are distinct recorded frames and two are the separate standing and step controls. Removing the scheduled frames and the [earlier hand windows](nine-hand-review.md) left 7,182 records. The search started with the short drawing, in clip and frame order. It checked the coarser body mesh first and repeated any detected crossing on the finer mesh. It stopped after 488 records at the first common positive interior sample, then reviewed the surrounding window using the original whole-box worker.

This was a search for a counterexample. It does not estimate how often contact occurs or establish continuous clearance, population fit or human suitability. The remaining frames and drawings were not exhaustively screened.

## Repeat with cached recordings and a fresh output

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_box_frames --output tmp/box-frames-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_box_frames
```
