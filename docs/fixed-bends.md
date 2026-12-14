# The support still crosses arms near the pull point

**[The point test](pull-occupancy.md) confirmed that the point itself can be inside an arm.** We kept one shape on the waist throughout both recorded climbs. All twelve options showed crossings on all thirteen body drawings. Most of the conflicts shared by all options involved the end of the support nearest the pull.

[Compare the paths](http://127.0.0.1:8765/#overview) | [All results](../project/fixed-bends.json) | [Why the replay changed](arm-gaps.md)

## The preferred bend changed

These are virtual drawing coordinates. In the [earlier screen](bent-support.md), the bend 30 cm back and 30 cm up had the lowest total. The earlier replay changed the support shape between intervals and excluded most of the motion. Here we use the same fixed shape throughout and test the two support segments against arms, forearms, hands and thumbs independently of wall placement. The free line is excluded. This new ranking applies only to the wider comparison.

| Bend relative to the original lower point | 60 kg start | 120 kg start |
|---|---:|---:|
| 30 cm back, same height | **1,184** | **1,184** |
| 30 cm back, 15 cm up | 1,488 | 1,490 |
| 30 cm back, 30 cm up | 1,949 | 1,950 |
| Best choice per body shape, using the whole replay | 1,157 | 1,155 |
| Best choice per shape and frame, even switching during movement | 631 | 628 |

Each column covers **100,984 scenes**. We replayed 7,768 usable frames across 13 body drawings. A crossing in any of the three shoulder models counts once per scene. The last two rows grant advance knowledge of the movement and use all twelve options. A single choice per shape approximates the flexibility of adjustment when putting the rig on. Allowing a change every frame provides a lower bound for this menu only.

With the lowest total, 179 and 181 distinct frames were affected. The two recordings come from one person and contain repeated movement. The counts do not estimate user risk. Doubling mesh resolution kept the same lowest-count option, with 1,187 and 1,189 flagged scenes. The [original mobility data](body-lateral.md) is from the CMU Graphics Lab Motion Capture Database, funded by NSF EIA-0196217.

## Where to look next

We split the second support segment at 75% of its length. In **521 of 631** and **515 of 628** scenes with no clear option, every route had a crossing in the last quarter. Different shoulder assumptions or sides can be responsible across options. At the higher mesh resolution these counts were 521 of 634 and 522 of 633. The shared area is a reason to inspect the endpoint. It does not establish that the endpoint touches the body.

The simulations still assume 40 kg of carried equipment. Changing a thin support line in a drawing does not account for stiffness, material mass, available space or startup under that new mass. The next comparison needs to separate a blocked pull point from a blocked path to it. Only a change in the force geometry or mass distribution calls for another startup comparison at this stage.

## Reproduction

With the movement dependencies and local traces from the [arm check](arm-gaps.md), run `python -B -m scripts.fixed_bends --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/new-fixed-bends.json`. Use another output path and add `--resolution 64` to repeat the mesh comparison. The script checks the previous path against the independently measured arm distances. Run `python -B -m unittest scripts.test_arm_gap_report` to check both summaries.
