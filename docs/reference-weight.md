# What JLaservideo built and what R1 assumes

**The most informative test is the change from [7:06](https://www.youtube.com/watch?v=8ouS7G6k04A&t=426s) to [7:57](https://www.youtube.com/watch?v=8ouS7G6k04A&t=477s).** The drive stays behind the waist. He changes where the lines pull. By the second shot he can hang with his knees bent and his hands open. That isolates a design question our [R1 assembly](https://github.com/nikakogho/ODM/blob/b9a50896ff738d79304bba46396d207556c9936d/docs/assembly.md) leaves unresolved. Where do the lines act on the wearer, and where do the arms and knees have to move?

On 18 December 2026 I read the complete English auto-captions and checked individual frames throughout [the original video](https://www.youtube.com/watch?v=8ouS7G6k04A). Times below are approximate. Hardware markings come from frames. Explanations of intent and performance come from the presenter. The edit does not establish that each test used exactly the same hardware.

## How the design changed

| Sequence | Observations and narration | What that establishes |
| --- | --- | --- |
| [0:42–2:25](https://www.youtube.com/watch?v=8ouS7G6k04A&t=42s) | He starts with his earlier web shooter. More range exposes tumbling. He describes conflicting requirements for how the tether behaves in flight and under load. | Sending a line out and pulling against it are separate problems. |
| [2:30–5:23](https://www.youtube.com/watch?v=8ouS7G6k04A&t=150s) | The Emma Kites spool shows separate 2,000 lb breaking and 400 lb working figures. He reports repeated failures, unequal timing between paired shots and premature activation. The footage shows wood targets. | Counting four projectiles gives no measured number of reliable attachments or evidence of equal sharing. Neither spool figure is a wearer rating. |
| [5:40–6:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=340s) | He moves from an earlier single front reel to two rear waist motors and side spools. At [5:57](https://www.youtube.com/watch?v=8ouS7G6k04A&t=357s) the new motors are marked Flipsky 80100 130KV. A harsh first test leaves the drive visibly bent at [6:18](https://www.youtube.com/watch?v=8ouS7G6k04A&t=378s). The rebuild graphic says 3:1 at [6:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=382s). | He describes trading speed for torque. The edit does not identify the first failed component or establish why it failed. A planetary reducer is visible again at [11:08](https://www.youtube.com/watch?v=8ouS7G6k04A&t=668s). The final motor label and battery specifications remain unconfirmed. |
| [6:35–7:29](https://www.youtube.com/watch?v=8ouS7G6k04A&t=395s) | Two handheld controls are visible. The belt rides up, the frame tilts and he describes tipping forward when lifted behind his centre of mass. Sitting back helps in one pose. | The motors can lift him while balance remains difficult. Separate controls leave him responsible for coordinating the sides. |
| [7:36–8:26](https://www.youtube.com/watch?v=8ouS7G6k04A&t=456s) | At [7:44](https://www.youtube.com/watch?v=8ouS7G6k04A&t=464s) straps run down the legs. He says bending a knee removes their tension. At [7:50–7:52](https://www.youtube.com/watch?v=8ouS7G6k04A&t=470s) he illustrates the forward redirect. Waist belt and thigh loops are visible in the subsequent hang. At 8:26 he still has to combine deployment and winding. | The improved hang precedes the complete rig. No centre-of-mass measurement, upper-body load share or population fit test is shown. |
| [8:30–11:10](https://www.youtube.com/watch?v=8ouS7G6k04A&t=510s) | The long blade cases are a separate prop project. After the sponsor segment, [10:49](https://www.youtube.com/watch?v=8ouS7G6k04A&t=649s) shows loose line in a rectangular compartment beside the paired barrels. A rangefinder appears at 11:07. | The side equipment serves several functions. Loose line before deployment and line wound in during retrieval occupy different places. The footage does not document an automatic reset. |
| [11:40–14:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=700s) | He reports aiming low. At [12:53](https://www.youtube.com/watch?v=8ouS7G6k04A&t=773s) he grips the same moving lines he uses for balance. Around 13:16 a panel separates. He reports discomfort again around 13:47. [14:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=862s) shows the belt, thigh loops and equipment on both sides. | Passing the hanging test did not settle control, comfort or target integrity. The caption mentioning heat does not identify a hot component. |
| [14:30–18:09](https://www.youtube.com/watch?v=8ouS7G6k04A&t=870s) | Aiming high takes body motion. He braces a hand [indoors](https://www.youtube.com/watch?v=8ouS7G6k04A&t=926s), reaches the [barn opening](https://www.youtube.com/watch?v=8ouS7G6k04A&t=958s) and uses his boots [outside](https://www.youtube.com/watch?v=8ouS7G6k04A&t=992s) and [in the warehouse](https://www.youtube.com/watch?v=8ouS7G6k04A&t=1066s). The montage also shows airborne movement. | The climber participates in balance and wall contact. The edit gives no success rate, measured contact forces, continuous repeatable release cycle or controlled descent demonstration. |

## What this changes for our CAD

The [owned pair](../project/budget.json) is Flipsky 63100 140KV. The [earlier motion model](nine-ledger.md) assumes a 63100 with 16:1 gearing. R1 reserves RS04 space. Keep these three references separate from the 80100 shown in the video. The brand alone cannot justify reusing a motor model or assigning the footage's performance to R1.

The [R1 ledger](../cad/r1/report.json) allocates 8.56 kg to the brakes, 4.96 kg to limiters, about 3.49 kg to the wall frame and 0.80 kg to contacts. Together they account for **17.81 kg, about 63% of 28.16 kg**. I see no comparable four-point wall structure on JLaser. I cannot identify equivalent braking and protection hardware from the footage. These figures explain our assumptions. They provide no estimate of his weight or of removable mass.

**R1 handoff to [the R2 hip study](assembly.md)** — Keep the full-body adjustment goal and the prepared-site constraint. On the carrier drawing, distinguish the drive location, the point where each external line leaves the rig and the unresolved connection between them. Check space for hands and bent legs before accepting a carrier layout. The [existing arm comparisons](nine-support-gap.md) already show conflicts. The 1.46 m wall frame is our proposed solution to wall contact. Whether it earns that space is still open. Removing it would invalidate the existing support assumptions.

## Earlier weight comparison

**A lighter rig than our old 62.1 kg estimate looks plausible. Its weight is unknown.** I checked the YouTube transcript across the full video and inspected the early drive, hanging test and later wall sequence on 14 December 2026. I found no stated total or weigh-in in those checks. The figure in pounds at [2:25](https://www.youtube.com/watch?v=8ouS7G6k04A&t=145s) is a line rating.

## Three views of the same project

| Footage | What it tells us |
|---|---|
| [5:49 to 6:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=349s) | The narration describes two motors on a waist frame. There is a rebuild. The [close-up at 6:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=382s) shows a compact central assembly with shafts extending to both sides. The battery capacity, materials and complete parts list are unclear. |
| [6:59 to 7:58](https://www.youtube.com/watch?v=8ouS7G6k04A&t=419s) | JLaser describes pitching forward, then a change in where the lines pull. The later hanging test looks more balanced. The change in posture tells us little about the mass. |
| [8:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=502s) and [14:21](https://www.youtube.com/watch?v=8ouS7G6k04A&t=861s) | He says integration is still ahead. The later waist and thigh harness carries more equipment on both sides. Counting only the early reel assembly would understate the final load. |

The useful comparison is the compact packaging. The footage cannot establish which of our heavy allowances have equivalents in his build. It also cannot establish suitability across 60 to 120 kg wearers.

## Where the kilos came from

The [old winding inventory](traction-ledger.md) counted 62.143 kg after setting aside 4.600 kg from the original 66.743 kg. Its brake and air system, interfaces and supports, and gear units alone totalled 35.006 kg. Those are assumptions about our earlier design. None came from weighing JLaser's equipment.

The [later climbs](lower-ascent.md) use 30 kg of assumed gear with 60, 90 and 120 kg wearers. The [newer partial inventory](line-inventory.md) considers compact drive examples and 50 m of line. The complete weight is still unknown.

The [earlier simulation](loaded-study.md) used a **60 kg wearer plus 40 kg of equipment**. The 40 kg was a comparison case. Here is how much of that case the [earlier layout](cargo.md) explains, using [the drive estimates](../project/traction-ledger.json).

| Equipment group | kg |
|---|---:|
| Motor pair | 2.80 |
| Power and electronics | 4.50 |
| Full-body harness and line allowance | 2.60 |
| Two gear units | 5.20 to 5.40 |
| Two brakes | 5.80 |
| Two limiters carried over from the old estimate | 4.96 |
| **Assigned so far** | **25.86 to 26.06** |
| **Unassigned within 40 kg** | **13.94 to 14.14** |

The lighter and heavier settings both add to 40 kg. They shift 0.20 kg between the gear units and the unassigned mass. The eleven upper boxes total 23.26 to 23.46 kg. The remaining upper allowance is 0.54 to 0.74 kg. Of 16 kg below, 13.4 kg has no layout. No installed total has been measured.

## How much lighter could we go?

At 20 kg the assigned items alone exceed the trial by 5.86 to 6.06 kg. At 30 kg they leave 3.94 to 4.14 kg. As a sensitivity check, including the old 2.659 kg frame estimate and 0.8 kg roller allowance leaves just **0.48 to 0.68 kg** at 30 kg, before [interfaces and other missing functions](traction-support.md). These trials test arithmetic only. No target has been adopted.

For scale, the [ActSafe ICX manual, technical data](https://manuals.plus/skylotec/actsafe-icx-power-ascender-manual) lists 8.1 kg including the BLi200 battery for one commercial powered ascender. The [ActSafe ACX manual, page 72](https://cdn.ccbsafety.com/downloads/MAT-BA-0302-09_Skylotec_ACX_Manual_ENG_9-2024_v4.pdf#page=72) lists 13.7 kg with its battery. These are individual rope ascenders with different duties. Neither number includes a complete wearable system or estimates JLaser's gear.

The [drive comparison](drive-comparison.md) checks commercial prices and the 20, 30 and 40 kg allowances. Even moving all power and electronics down leaves the mechanical groups too heavy for the upper share of the 30 kg case. All work remains virtual.
