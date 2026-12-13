# Does upper arm length rule out the line being in reach?

**No.** With the shoulder aligned in depth with the simulated joint, a freely pivoting segment could reach a line in every sampled frame for all 5,428 survey records. The same segments pointed straight down missed every line. A drawing with arms down leaves a large question about other poses.

This is an intentionally generous geometric test. It grants every possible direction, including directions a human joint could never take. It checks the entire segment from shoulder to elbow. A different direction can be selected at each instant. No evidence here shows a person reaching a line, colliding with it or completing a continuous movement.

## How much the assumed shoulder position matters

| Assumed shoulder depth relative to joint | In reach in at least one frame | In reach in every frame | Never in reach |
| --- | ---: | ---: | ---: |
| Half the record's chest depth farther from the wall | 5,426 | 5,410 | 2 |
| Same depth | 5,428 | 5,428 | 0 |
| Half the record's chest depth closer to the wall | 5,421 | 5,414 | 7 |

Eight records change between ever and never when only depth changes. The three placements illustrate sensitivity. They are not measured offsets or a limit on how far a shoulder can move. The [saved counts](../project/arm-reach.json) are for the survey sample only. Five records weigh exactly 60 kg and two weigh exactly 120 kg.

## Where the measurements end

The [ANSUR II measurement handbook](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf) defines standing shoulder height and shoulder-to-elbow distance in §§6.4.2–3, seated breadth across the shoulder landmarks in §6.4.9 and standing navel height in §6.4.91. We used the [pinned survey files](fit-study.md) in memory. Each record supplies its own measurements together. We did not publish participant data.

The model places the navel at the height of the replay joint and mirrors the right shoulder to the left. It uses the measured height difference above that joint, half the seated breadth to each side and the distance between the acromion and radiale as segment length. The survey supplies no measured relationship between these landmarks and the replay joint. The lines and arms have zero thickness. An intersection is possible for this ideal segment if the shortest distance from its pivot to the finite line is less than its length. The downward check uses the horizontal separation alone.

The [plan](../work/arm-reach-v1/protocol.json) assigns each profile to the closest recorded person mass in 10 kg steps, with ties upward. Equipment remains separate. We transformed the two line segments into joint-relative upper-body coordinates for every frame of the corresponding climb. At least one same-side line must be in range. A 0.01 mm tolerance leaves near-threshold observations unresolved. No record had an ambiguous closest frame. Within the two offset cases some individual frames are near threshold, which the every-frame column conservatively excludes.

## Reproduce

[Source](../scripts/arm_reach.py) · [Offline checks](../scripts/test_arm_reach.py). With NumPy, run `python -B -m unittest scripts.test_arm_reach`. To regenerate the aggregate from both checksum-verified survey inputs, run `python -B -m scripts.arm_reach --output tmp/arm-reach-repeat.json` with a fresh path. The script independently checks selected distances using triangle areas and endpoint distances.

**Decision.** Include posture whenever discussing the drawing. Keep the physical fit question open until body, line, back contact and fitting positions share a measured reference.
