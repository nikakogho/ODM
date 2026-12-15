# Where does the 30.51 kg sit?

**The nominal weight adds up. The motion model omits the boxes’ side-to-side imbalance.** The [audit](../project/nine-lateral.json) matched the vertical and front-to-back upper centres in the short and tall replays at 60 and 120 kg, at both time steps. The [fit screen](nine-turn-joint.md) and replays share the same box arrangement. The survey drawings have individual placements, while the short and tall replays use 155 and 160 mm reference planes.

## Side-to-side balance

Using box centres as mass centres, the paired components cancel and the battery sits on the middle line. The 0.80 kg controller at −164.5 mm and 1.20 kg electronics allowance at +164.5 mm leave a first moment of +65.8 kg mm. The nine boxes weigh 19.81 kg together, putting their centre 3.32 mm toward the heavier side.

The [standing calculation](../scripts/nine_depth_stance.py) considers forward and backward pitch. Both moving segments have zero lateral offset in the [short](../project/nine-row-heavy-motion.json) and [tall](../project/nine-tall-motion.json) replays. If all other mass were centred, the combined wearer and gear offset would be 0.73 mm at 60 kg and 0.44 mm at 120 kg. Neither estimate measures actual balance or explains the [tall 120 kg stops](nine-return-matrix.md).

## What is missing from the drawing?

The [mass allocation](../scripts/layout_split.py) counts 50 m of line at an illustrative 82 g/m, or 4.10 kg. Together with 0.80 kg of rollers and a 2.11 kg harness allowance, it assigns 7.01 kg to the lower segment before the separate 3.49 kg frame estimate. About 0.20 kg remains unassigned above the joint. The nine boxes include no separate volume or centre for stored line. Buying a different stock length alone changes neither the carried mass nor its position. A change in carried length would also affect the lower segment mass and moments, which cannot be determined from length alone.

## Reproduce

Run the [calculation](../scripts/nine_lateral.py) with the contact study environment and a fresh output path.

```shell
python -B -m scripts.nine_lateral --output tmp/lateral-repeat.json
python -B -m unittest scripts.test_nine_lateral
```
