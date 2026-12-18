# ODM · full-body climbing assistance

The goal is a low-cost, full-body system for contact-assisted climbing. A wearer in the 60–120 kg range should be able to adjust it when putting it on. **The wearer carries both the drive and its power supply.** Equipment mass is separate. Owned parts are optional.

**[Open the interactive assembly](http://127.0.0.1:8765/cad/index.html)** · [Dashboard](http://127.0.0.1:8765/#overview) · [Design decisions and limits](docs/assembly.md) · [Three scheduled decisions](cad/plan.json)

![The full-body equipment assembly in the CAD viewer](cad/preview.png)

## R2 · Compact hip layout

Download the standing studies for the [short reference](cad/short.step) or [tall reference](cad/tall.step). [The source](cad/build.py) generates both from one layout. To rotate the models locally, run `python -B desk/server.py --open` from the repository root and select **Open 3D assembly**.

The equipment is now 664 mm wide. Choose **R1 · Frame** to compare the earlier 1,459 mm frame. The new outlets cleared both body drawings in 17 sampled poses each, but moving them forward brought back forearm conflicts. The next question is how the carrier interfaces with the waist. Balance and wall support remain unresolved.

The carried items retained from R1 add up to 23.67 kg before the new carrier and line hardware. The $2,900.22 price comparison includes past purchases. Installed weight and total cost are unknown.

**Concept only.** These are space reservations and open garment surfaces. The adjustment hardware, power match and protection system are unresolved. No fabrication or human use.

## Earlier simulation archive

### Storage and pack adjustment

**Keep the smaller storage shape and individual pack adjustment in the virtual model.** The smaller shape helped 39 more drawings pass across two follow-up groups. Every earlier pass was retained.

| Body drawings, 128 per group | Original shape | Smaller shape |
| --- | ---: | ---: |
| [Used to choose the shape](docs/nine-trim-stance.md) | 89 | 109 |
| [Second group](docs/nine-holdout-joint.md) | 78 | 99 |
| [Third group](docs/nine-third-group.md) | 83 | 101 |

Each group used the same 60 poses and a separate standing check across 60 to 120 kg. The [three-position comparison](docs/nine-three-settings.md) lost four of the second group's 99 passes with the nearest setting. Even choosing by standing fit lost one when the drawing moved. A seven-position alternative recovered that case after the fact. It needs a separate comparison. [Arm clearance](docs/nine-span-transfer.md), physical adjustment and [usable packing space](docs/nine-trim-space.md) remain open.

**The next challenge is landing.** The [centred 3D model](docs/nine-descent-replay.md) reproduced the earlier descent before floor contact. The [smaller shape and off-centre comparisons](docs/nine-trim-descent.md) tracked both feet and stopped before the landing. These replays prescribe recorded drive motion. They do not establish the drive response to changed loads. [Sideways sway](docs/nine-decay-sensitivity.md) also depends on an unmeasured joint property.

**We have no complete price.** The [two-size estimate](docs/nine-trim-cost.md) comes to $2,483.93 additional, or $2,900.22 including $416.29 already spent. Matching the simulated battery capacity with either priced example exceeds $3,000 before missing costs. The [half-metre simulation](docs/nine-trip-charge.md) drew less than 0.2% of that capacity. Current also flowed back during descent. Equipment weight, dimensions, electrical response and price still need to match in a single design.

## Earlier larger storage shape

**[Both virtual returns finished with 28.16 kg of equipment.](docs/nine-region-motion.md)** The short 60 kg and tall 120 kg models climbed half a metre at a prepared site and returned. Both lost floor contact twice after landing at both simulation time steps. These cases use 10 m of line and a 0.93 kg enclosure allowance. They do not establish longer travel or human safety.

**[Only 89 of 128 drawings passed all three checks.](docs/nine-region-joint.md)** On the same 60 poses, 12 drawings had a harness or equipment conflict. Storage ruled out 23 more. Another four could not balance while standing across the whole 60 to 120 kg range. The [teal region in the viewer](http://127.0.0.1:8765/#turn-view) shows the estimated space around the hips. [The full recordings](docs/nine-direct-field.md) cover three separate reference bodies. Actual packing and adjustment at donning remain unverified.

**The earlier returns assumed no twisting.** The drawing puts more weight on one side. Even [moving the stored contents](docs/nine-region-bias.md) cannot offset that estimate with equal inventory and all other masses centred. In an earlier [reduced hold](docs/nine-roll-hold.md), allowing roll still left a turning moment about the vertical axis. The completed returns assume equal pulls.

The [two-size comparison](docs/nine-package-room.md) costs $2,483.93 additional, or $2,900.22 including $416.29 already paid, before missing costs. It uses different drive and power assumptions from the simulations. The [cheaper price examples](docs/nine-retained.md) lack evidence of equivalent performance.

## Earlier storage estimate

**[A full replay leaves about one litre of irregular space per side.](docs/nine-free-frames.md)** The conservative grid covers 7,910 available frames and two controls on three drawings. [Losing a single layer](docs/nine-free-margin.md) brings it below the smallest 10 m catalogue estimate. The next check will distinguish cells inside the body from [cells excluded only by a rectangular bound](docs/nine-exterior.md).

[Moving unused line to a prepared site](docs/nine-site-stock.md) changed wall force in opposite directions at the two weight extremes. It did not prevent either interruption in floor contact. The [fully carried system remains the reference](docs/nine-site-scope.md). With two example harness sizes and paired storage, the [lowest priced comparison](docs/nine-package-room.md) leaves less than $100 to the $3,000 stretch before missing items. The electrical behaviour of that package under load is unknown.

## Why adjustable boxes failed

**[The adjustable boxes still interfere with the left hand.](docs/nine-band-replay.md)** [Rotate the drawing](http://127.0.0.1:8765/#turn-view) to see the hand in orange and the two boxes in blue. All 128 drawings cleared the storage check in 58 poses. [One additional reach](docs/nine-band-transfer.md) eliminated 20 of the 108 earlier passes at all three settings. [Shrinking the boxes](docs/nine-band-inset.md) moved the crossing to the very next frame.

A separate [short 60 kg comparison](docs/nine-short-stock.md) completed the virtual trip at both time steps, with two interruptions in floor contact after touchdown. It used the original mass location. No simulation has shown a single layout that clears the full-body checks and meets the motion and cost goals together.

For the earlier 32 m assumption, even [two independently positioned boxes](docs/nine-free-limit.md) in this region fall short on the tall drawing with equal shares. The [irregular space comparison](docs/nine-free-shape.md) relaxes the shape constraint. The 10 m case only represents the short simulated trip.

## Earlier fixed-height pair

**[Reject the current boxes behind the hips.](docs/nine-offset-guard.md)** They cleared the body but crossed the tall model's left thigh band in seven frames. [View the strongest clash](http://127.0.0.1:8765/#turn-view) and rotate the drawing. Even [trimming the boxes](docs/nine-offset-cut.md) would leave too little room for the largest of three [short-trip estimates](docs/nine-offset-space.md).

The [shifted-weight model](docs/nine-offset-motion.md) finished the return in both runs with the tall 120 kg wearer. Floor contact broke twice after landing. The simulation held the stored mass constant and did not model the thigh band. The next comparison must check that the body, harness and equipment all clear the same space before running another return.

## Earlier body-only check

**[Two small volumes behind the hips cleared the body in all 7,910 valid recorded frames.](docs/nine-lower-offset.md)** [Rotate the drawing](http://127.0.0.1:8765/#turn-view) to see both gold boxes. The three drawings use the same performer's movements. The pair totals 1.90 L and sits 14 cm behind the weight position used in the earlier climb. That changed its [mass distribution and inertia](docs/nine-offset-shift.md).

The [32 m return](docs/nine-range-landing.md) lost wall pressure three times while the feet took the weight. Pressure recovered before the final second. The [100 ms log](docs/nine-wall-hold.md) missed all three interruptions on one run. Completion alone cannot establish continuous contact.

[Leg movement coverage](docs/nine-leg-coverage.md) · [Different box shapes](docs/nine-lower-pair.md) · [Sliding the edges](docs/nine-lower-limit.md) · [Dividing the space](docs/nine-lower-capacity.md) · [Split costs](docs/nine-split-budget.md)

## Earlier weight comparison

**[None of the 15 tested pelvis layouts matches the motion simulation.](docs/nine-lower-match.md)** Even the lowest surface in those drawings sits more than 45 mm above the point where the model puts the line weight. Every layout also overlaps moving parts. The next comparison will check space near the hips and upper legs, then account for how much line is stored and how much is deployed.

On the [tall 120 kg model](docs/nine-range-motion.md), the 32 m comparison with 29.04 kg of gear finished twice. The minimum wall force in the final second was only 0.41 to 0.44 N. The model still lost floor contact twice after landing. All inventory comparisons cover the same half-metre trip.

## Earlier comparison of equipment weight and hand clearance

**[The tall 120 kg model finished the return with 3.28 kg less equipment.](docs/nine-stock-motion.md)** Both simulations finished the half-metre trip with 27.23 kg of gear. A shift of just [0.30 mm in the projected foot position](docs/nine-stock-return.md) kept the model in contact with the wall. The feet still lost contact with the floor twice. We reduced the inventory from 50 m to 10 m for this comparison. [The shorter case cannot represent the earlier range goal.](docs/nine-inventory-scope.md)

**[See the missed reach on the dashboard.](http://127.0.0.1:8765/#turn-view)** The new 2.16 L box cleared 730 poses, then caught the right hand between samples. [Shrinking it to 1.90 L](docs/nine-box-trim.md) still left a crossing in a different recording. The return simulation keeps this mass on the lower body. It cannot establish that a chest location would work.

[Split storage](docs/nine-map-split.md) · [Inventory across all ten runs](docs/nine-stock-scope.md) · [Remaining costs](docs/nine-stock-budget.md) · [Model comparison](docs/nine-box-view.md)

## Earlier storage limit

**[Even with individual adjustment, one chest box is too small on the shortest model.](docs/nine-map-adjust.md)** The 50 m comparison needs 4.24 litres even with ideal packing. Across 730 poses the upper bound for one box aligned with the mapped region is 3.77 litres on the short drawing. The [interactive map](http://127.0.0.1:8765/#chest-space) shows how the open space breaks up as we add [more movements](docs/nine-pose-holdout.md). Three [hand conflicts also survive the wall check](docs/nine-wall-range.md).

Next, compare separate storage volumes and check how much of that [assumed inventory](docs/nine-inventory-span.md) drives the problem. The [range across completed simulations](docs/nine-inventory-runs.md) is about 1.38 m. That range measures change during and between trips. Required reserve and usable packing space are still unknown. All comparisons keep the drive and power on the wearer.

## Earlier reach comparison

**[The closest storage layout still catches the hand.](docs/nine-location-link.md)** In the [viewer](http://127.0.0.1:8765/#turn-view), switch between Reach and Standing to see the difference. The chest volume overlaps hands or forearms in two or three of 51 samples per drawing. The [same crossings recur on adjacent frames](docs/nine-hand-review.md). Some of those free-space turns would cross the wall if the hip stayed at its initial position. Check the moving geometry before treating them as part of the climb.

[Storage size uncertainty](docs/nine-packspace.md) · [Five original locations](docs/nine-place.md) · [Height and motion comparisons](docs/nine-elevation.md) · [Standing balance](docs/nine-raised-balance.md)

## Earlier storage comparison

**[The first storage layout failed even while standing.](docs/nine-reserve.md)** We counted the weight of the line but had left out the space to store it. Reserving [about 4.2 litres](docs/nine-volume.md) in two side blocks crossed the arms on all three drawings. [Open the model](http://127.0.0.1:8765/#turn-view) and hide the red blocks to compare. The side blocks remain in the viewer as a comparison.

[The same drawings without storage](docs/nine-profile-link.md) cleared all 51 poses. The tall model completed the return at [90 kg](docs/nine-mid.md) with its feet briefly off the floor for 43–44 ms. A [separate chest change](docs/nine-chest-turn.md) recovered one more survey drawing. A [smaller inventory](docs/nine-line-cost.md) could save $65, but the remaining costs and storage layout are unresolved.

## Previous decision

**[Of the two endpoint weights, the tall model completed the return only at 60 kg.](docs/nine-tall.md)** With 30.51 kg of equipment, the 120 kg case reached the floor. At 22 seconds it could no longer predict a resting pose with wall support. Both time steps agreed. The [short model](docs/nine-row-motion.md) finished at both weights. A [separate replay](docs/nine-tall-flat.md) finished with the feet flat and no wall pressure in the final second. [Compare all ten runs](docs/nine-return-matrix.md).

**[Explore the revised model](http://127.0.0.1:8765/#turn-view)** in three poses. The [right hip curve](docs/nine-turn-joint.md) retained its five-drawing gain across all 51 poses and the 60–120 kg wearer range. Adding the opposite curve gained nothing. Of 128 drawings, 108 cleared the combined checks, 12 had harness conflicts and eight more missed a standing check. [How the model was drawn](docs/nine-turn-view.md)

The lower-cost drive estimate still lacks [loaded electrical measurements at low speed](docs/nine-low-speed.md) and a [verified cooling solution](docs/nine-thermal.md). Its price cannot yet be paired with the motion results.

## Earlier comparisons

**[Checking every 5 ms](docs/nine-sample.md)** missed the first touch in every replay but still shortened the time the feet spent off the floor. A [20 ms delay](docs/nine-delay.md) lost most of the benefit at 60 kg. Neither test establishes a real measurement.

[Drive load at low speed](docs/nine-duty.md) · [Room for a matched package](docs/nine-package.md) · [Why the cheaper reuse example needs a different layout](docs/nine-reuse-evidence.md)

**[Slowing after first contact](docs/nine-contact.md)** reduced time off the floor from 33–34 to 1–2.25 ms at 60 kg and from 58.5–59 to 38–38.25 ms at 120 kg. The first interruption remained. In the [separate fit comparison](docs/nine-donning.md), 105 of 128 virtual drawings cleared the static checks across the wearer range with either equipment estimate.

[Remaining costs](docs/nine-cost-room.md) · [Drive evidence](docs/nine-drive-gap.md) · [Effect of drive losses](docs/nine-loss-cross.md)

**[The revised pack cleared the frame during a simulated half-metre climb](docs/nine-row-motion.md)** on a short body model tested at 60 kg and 120 kg, each with 30.51 kg of equipment. The gap dropped from at least 22.67 mm to 14.88 mm. The feet briefly lost contact twice after landing at both weights.

**[112 of 128 virtual bodies passed the three checks](docs/nine-row-choice.md)** with the [new waist and thigh contours](docs/nine-bands-together.md), revised pack, 30.51 kg of equipment and paired survey weights. The checks cover gear clearance, harness clearance and standing balance. The second pack choice saved only one start in the 60 kg comparison. [Powered motion and the priced equipment](docs/nine-system-gaps.md) still differ.

**[Lowering the sides of the chest band](docs/nine-chest-dip.md) cleared all 34 chest and arm crossings.** The number of drawings clear of equipment and harness conflicts rose from 37 to 43 of 64. This comparison checks geometry only.

With the earlier band, [37 of 64 virtual bodies passed three checks together](docs/nine-depth-stance.md) for equipment clearance, harness clearance and standing balance. With 30.51 kg of gear and each body's survey weight, the [individual pack settings](docs/nine-depth-fit.md) cleared all equipment and standing checks. [Harness crossings](docs/nine-depth-lower.md) remained on 27 drawings. Assigning 60 kg to every shape caused seven standing failures. The [heel edge](docs/nine-heel-evidence.md) is still a drawing assumption.

[All 16 nearby return simulations finished](docs/nine-near.md). Feet lost contact twice in every run. The [priced equipment and the simulation](docs/nine-scope.md) still use different drives and batteries.

[The original approach stopped with sliding feet](docs/nine-weighted.md). [Waiting longer](docs/nine-dwell.md) and [changing the heel drawing](docs/nine-heel.md) did not fix that result.

[The short 60 kg model balanced under tension in all six standing cases](docs/nine-stance.md). Two failed the earlier step of standing with no line pull. The result depends on [how the heel is drawn](docs/nine-foot.md).

[The lighter battery estimate restored flat starts in both cases](docs/nine-load.md). The smallest simulated margin was just 2.25 mm. The [battery weight](docs/nine-pack.md) is provisional.

[Power flowed back toward the battery for 4.0 to 4.8 seconds in each simulated return](docs/nine-power.md). We cannot transfer that result to the priced drive and battery. The old controller allowance includes cooling, so no weight saving has been credited.

[The seller's 12 kg figure is shipping weight](docs/nine-weights.md). The parts descriptions suggest an 8.46 to 8.56 kg brake pair. With the original battery allowance that puts the partial rig about 0.9 kg over the 30 kg assumption with a reference harness. The catalogue comparison still leaves 0.58 kg. Neither mass is verified.

[The simulation and the partial budget use different drives and batteries](docs/nine-ledger.md). The $2,485.34 subtotal leaves $514.66 for every unpriced item at the stretch figure.

[Three simulated bodies rose about half a metre and returned nearly all the starting load to their feet](docs/nine-expand.md). All three temporarily lost contact after landing.

[A drop in line pull separated stops from completed returns only on the short 120 kg model](docs/nine-warning.md). The tall 60 kg model completed a return with a larger drop.

[The short 120 kg model recovered 99.70% of starting foot support without a direct foot reading](docs/nine-observe.md). Small line length errors still matter.

[The revised frame still fails the simulated return with a 2 mm foot reading error](docs/nine-revised.md).

[Keeping both hands in place across all reaches left up to 20 blocked positions out of 46,311](docs/nine-both.md).

[The earlier selective test reduced the worst count from 786 to 31](docs/nine-levels.md).

[Giving the supports a simulated 10 mm radius raised the worst count at quarter support from six to 24](docs/nine-radii.md).

[Changing both paths reduced the worst count from 130 to six with zero thickness](docs/nine-spans.md).

[The previous comparison reduced the worst count from 403 to 130](docs/nine-bends.md).

[The earlier lower supports blocked the same 391 positions across all nine layouts](docs/nine-grip.md) on the second climb when using the wrist midpoint and recorded hand direction.

[Moving the elbows alone left most conflicts in place](docs/nine-elbow.md). This result depends on how the wrist is drawn.

[A 2 mm error in the simulated foot reading stopped one return](docs/nine-bias.md). The opposite error left the short 120 kg model with 87% of its starting foot support. Keep the ideal estimate for comparison only.

[Knowing the exact foot position restored almost all of the starting foot support in the simulation](docs/nine-recovery.md).

[The earlier estimate left most of the weight on the lines](docs/nine-floor.md). The feet regained only about a third of their starting support.

[The earlier simulated return ended within 6 mm of the starting height](docs/nine-trip.md). Its floor exerted no force. Arm clearance remains unresolved.

[Both layouts completed a half-metre virtual ascent on two body models](docs/nine-rise.md). They rose 4.3 to 5.8 cm past the target before settling.

[Both wider frame layouts held still for four seconds in the simulation](docs/nine-hold.md).

[Moving the upper supports helped one climb and hurt the other](docs/nine-branch.md). None of nine layouts cleared both recordings across all body and mass cases.

[Earlier width comparison](docs/nine-ends.md)

[Wider line spacing cleared four held poses](docs/nine-spacing.md). The lower supports still crossed recorded arms.

[The revised rear supports cleared the equipment and the model balanced through all nine baseline transfers](docs/nine-detour.md). The earlier check used lines of zero thickness.

[The old rear supports crossed equipment in both layouts](docs/nine-pull.md). Changing where the lines pull restored static balance with the equipment behind the torso.

[Moving one brake down leaves too little space beside the battery](docs/nine-divide.md). The short virtual body allowed at most 38 mm where the remaining brake needs 75 mm.

[The two brakes alone cleared the recorded movements on the short shape, then failed a left-right reflection test](docs/nine-pair.md). No fixed pair in the same front space could clear both.

[The 16 and 20 Nm simulations both crossed the model's 150 mm drop limit](docs/small-stop.md). The 16 Nm run later failed its energy check and aborted. The 32 Nm comparison remains the reference.

[The smaller priced brake example saves $200.41 but halves the operating rating](docs/small-brake.md). The subtotal including prior spending is $2,284.93 before a harness and other omissions.

[Lowering the brake pair helped balance but still obstructed movement](docs/nine-pelvis.md). The short 60 kg case ruled out placing both shapes side by side near the pelvis within the tested limits.

[The battery and two brakes cannot share the current front space](docs/nine-stagger.md). On the short virtual body, all eight checks ruled out a fixed setting, even with no gaps. The brake pair alone remains unresolved.

[Stacking the front boxes still obstructed the arms](docs/nine-column.md). Even ignoring the battery, the short virtual body left less than 104 mm between possible brake centres along the midline. The two round shapes require 150 mm.

[The side-by-side layout](docs/nine-replay.md) had crossings in 2,807 of 102,830 drawings. Even the smaller shapes inside the round brake outlines had 846 affected drawings.

[One arrangement out of 324](docs/nine-groups.md) balanced in nine static cases with the remaining upper mass centred and cleared 221 reference drawings. Moving that mass back reduced the count to five.

[Both earlier rear layouts failed balance](docs/nine-balance.md) when the feet stopped carrying weight.

[Both layouts cleared the recorded motion screen](docs/nine-regression.md) after a 10 mm rear shift. The 292 prior crossings disappeared and none appeared in the 102,538 other drawings. The replay checks geometry separately from balance.

[Replaying the earlier conflicts](docs/nine-recheck.md) recovered the original box and surface results for all 292 affected drawings.

[Comparing height and depth](docs/nine-shift.md) on five problem moments left 13 drawings with crossings after a 10 mm upward shift and zero after the same shift back. Open “What difference did 10 mm make?” on the overview for the comparison.

[The second recording](docs/nine-second.md) showed the bottom right box crossing the waist belt in all 127 affected drawings under the earlier adjustment.

[The first recording](docs/nine-clip.md) revealed nine crossings missed by the earlier sampling. Both layouts showed them at five instants under both waist estimates.

[The earlier sample](docs/nine-motion.md) covered 662 instants across both recordings.

[The original nine-box comparison](docs/nine-boxes.md) found one belt crossing after a single adjustment on each virtual body. The frame, rollers and line still need space.

[The equipment comparison](docs/box-audit.md) found that neither new brake box fits an old slot in the six axis-aligned orientations.

[Lower thigh bands cut the number of turn samples with issues on both meshes from 90 to 47](docs/band-turn.md). One sample gained a hip crossing. Keep both settings for comparison.

[The chest comparison](docs/chest-turn.md) found the original 45 band crossings with the pelvis. Both studies count mannequin thigh overlap separately.

**[A shared chest edge cleared crossings in 256 virtual entries](docs/chest-entry.md).** The largest local change fell in millimetres in 254 replays but rose as a percentage in all 256. The comparison above adds a raised step and turn.

**[All 64 upright drawings reached chest height with separate width and length settings](docs/panel-chest.md).** The farthest tip was still 5.80 drawing mm from the band. The motion comparison above tests a shared edge.

**[Choosing upright missed the better moving setting on 18 of 64 survey drawings](docs/panel-pilot.md).** Separate width and length gave the lowest average error. Choosing upright had a slightly lower worst error. The comparison above checks the chest band.

**[The same panel choices helped at 60 and 120 kg](docs/panel-range.md).** With 30 kg of gear, separate width and length settings reduced moving edge errors on 11 of 13 drawings. The broad-chest drawing favoured one scale. The pilot above tests this on individual sets of measurements.

**[Matching the waist kept the motion improvement on 11 of 13 drawings](docs/panel-waist.md).** The worst upright error with separate settings rose from 5.06% to 10.11%. The broad-chest drawing still did better in motion with one scale. The comparison above checks both wearer masses and two sole shapes.

**[Only the reference drawing lined up exactly at both ends](docs/panel-ends.md).** Separate width and length settings reduced the largest endpoint miss from 12.92 to 3.38 drawing mm across 13 builds. The broad-chest case got worse. The comparison above holds the shared waist points fixed.

**[Separate width and length settings helped 11 of 13 drawings](docs/panel-proportions.md)** when chosen upright. With the original mass split the worst motion error fell from 27.17% to 18.78%. One drawing tied and the broad-chest drawing got worse. The alignment comparison above tests the resized panels.

**[The tilted setting improved motion but made upright agreement worse](docs/stance-scale.md)** on all 13 drawings. With the original weight split, the largest panel error in motion fell from 27.17% to 21.40%. Upright it rose from 11.58% to 20.41%. The panel proportions comparison keeps both settings as controls.

**[The virtual wearer already leans about 13° at lift-off](docs/entry-panels.md).** On all 13 drawings, the gap between upright and the simulated start mattered more to fixed upper-panel lengths than the next three seconds of motion. The simulated motion begins after that initial change in pose.

**[Both moving models left the floor from the front edge](docs/split-motion.md).** A change of contact seen in static balance disappeared in motion. Moving 1.03 kg lower changed the first unloaded sample by at most one time step. The upper-panel comparison uses these same motion traces.

**[The lighter catalogue example leaves 1.42 kg for missing equipment](docs/layout-split.md)** after one reference harness within the 30 kg assumption. The seller weight would put it 3.58 kg over. In 36 static comparisons, moving weight lower changed foot contact for the shorter drawing at 120 kg just before unloading. The moving comparison above tests that pair.

**[Two cheaper brake listings both add weight](docs/brake-options.md).** The lower listing would bring the regular-rope subtotal to $2,140.63 before a custom harness. The partial gear would already exceed the simulated allowance above the waist by 1.37 kg. The listing conflicts on size and weight.

**[The custom harness and all remaining work share $514.66](docs/harness-room.md)** before the approximate $3,000 stretch figure in the regular rope and smaller service brake example. That example already includes $2,069.05 in listed new costs and $416.29 spent. Without any harness, partial gear weighs 26.86 or 31.86 kg depending on the brake weight source. Try the [budget comparison](http://127.0.0.1:8765/#budget).

**[Prefer a total of $2,000 or less](docs/fit-budget.md).** Every increase needs a clear benefit. About $3,000 is a stretch, including $416.29 already spent. [Three TECHNIC sizes](docs/technic-budget.md) cost $115.01 less than two EXPERT sizes and reduce height exclusions from 403 to 11 of 5,428. With regular rope pricing and the holding example, that brings the subtotal to $2,437.26. [Replacing the holding pair with a service brake example](docs/stop-room.md) raises that to **$3,010.31** before shipping and unfinished work. The two published weights give 28.58 or 33.58 kg of partial gear. Actual fit and stopping remain open.

We paused landing refinements. A [setting based on wearer mass](docs/mass-trip.md) reduced initial landing impulse at 120 kg and increased it at 60 kg compared with one shared setting. All eight simulations finished. The models still pressed against the wall.

**[The revised simulation passed its energy check up to the traction limit](docs/free-motion.md).** Both simulations ended before we could tell whether the feet regained stable support. With a 120 kg wearer, 30 kg of simulated gear and 5.13 mm underfoot, the [original runs](docs/late-floor.md) and [revised line calculation](docs/contact-work.md) exceeded the error limit. Using average velocity before touchdown reduced both errors below it. Further landing calculations are paused until the model can address motion at low tension.

At the [near pause one second earlier](docs/floor-ramp.md), the faster response kept the feet above the floor for three seconds. Clearance narrowed from 10.05 to 1.25 mm. Peak pull per line rose from 743 to 881 N over the 138 ms both simulations covered. Starting speed and clearance changed together.

In a [separate interruption test](docs/lower-stop.md), the 120 kg model stopped after dropping up to 96.1 mm at the lower simulated limit. The original response gave 78.4 mm. Halving the time step changed the lower-limit drop by 0.09 mm. Electrical power remained available. Both original [interruption tests with the floor present](docs/floor-interrupt.md) failed their energy check. Near the floor the model lost line tension before the lower braking limit took effect. [Halving the step](docs/floor-refine.md) roughly halved the errors, but both still exceeded the original bound. [Changing the line force calculation](docs/floor-line.md) reduced the near-floor error further. Both calculations still lost tension 11.25 ms after contact, with about 0.11 mm of line extension left. Landing forces remain unresolved. The [holding pair](docs/stop-cost.md) serves only as a price comparison.

| Major step | Where it stands |
| --- | --- |
| Define the rig | The wearer carries power and drive. [Video review](docs/reference-weight.md) found no confirmed weight for the reference rig. |
| Model the full body | One adjustable base remains the comparison. More sizes showed little benefit on the current drawings. Fit under load is unknown. |
| Simulate supported travel | [Half-metre climbs](docs/continuous-climb.md) finished at 60, 90 and 120 kg with 30 kg of assumed gear. Changing foot geometry at 60 and 120 kg altered rise by less than 0.8 mm with individually prepared starts. |
| Connect standing and climbing | The [climb](docs/continuous-climb.md) starts with taut lines. The [two-reading return](docs/stance-return.md) recovered nearly all foot support across three foot geometries at 60 and 120 kg and the middle drawing at 90 kg. Returning to the original stance, starting from slack and recovery remain open. |
| Select hardware | Open. [Earlier examples](docs/line-inventory.md) reach 24.7–25.5 kg. The [robot joint comparison](docs/joint-cost.md) exceeds 20.79 kg before missing parts. The complete weight and cost are unknown. No human use has been approved. |

<details>
<summary>Earlier decisions, tests and limitations</summary>

**[One adjustable base was the control](docs/panel-spans.md)** for the comparison with two groups by back waist length. On the same panel measure a third group reduced the widest remaining range by 3.5 percentage points. The [separate stock comparison](docs/size-choice.md) puts three example harnesses over the historical budget before missing costs. No custom size has a price or demonstrated fit.

**[Body measurements alone](docs/size-spans.md)** favour three virtual groups. Three groups cut the widest remaining measurement range to 73.6% of its original span. The best two groups require 86.8%. The advantage depends on measurement precision. Actual fit, adjustment travel and cost remain open.

**[Moving 1.01 kg lower](docs/lower-ascent.md)** kept the total at 30 kg. The revised model held and completed the straight climb at 60, 90 and 120 kg. Peak rise changed by less than 0.012 mm at the same speed. All three cases still share one body geometry. The [upper body balance check](docs/torso-hold.md) changed the simulated centre of mass and preserved contact in all 12 new holds.

**[Two partial estimates exceed 25 kg](docs/line-inventory.md)** when we count all 50 m of line in the simulation. The previous estimate counted 40 m. The revised split allows 7.01 kg below for the harness, rollers and line.

**[A slower climb reduced overshoot](docs/slower-climb.md)** in all six cases. The smallest gap below the simulation height limit increased from 0.78 to 15.19 mm. Every run finished within 11.74 seconds.

**[One fixed frame completed all six straight climbs](docs/fixed-ascent.md)** at 60, 90 and 120 kg with 25 or 30 kg of gear. The lightest case peaked only 0.78 mm below the simulation limit. [Replaying 13 drawings](docs/frame-fit.md) found a minimum 25.2 mm arm gap to the support centrelines when aligned at the model joint. The earlier waist alignment produced crossings. The drawings follow the original speed only.

**[One fixed frame](docs/fixed-entry.md)** held for all six virtual starts when the model [recalculated its starting distance and line lengths](docs/entry-distance.md). Fit and adjustment for different body shapes remain open.

In the [original starting pose](docs/contact-entry.md), with four wall points in place from the beginning, all six virtual cases eventually held. Only one maintained the required contact throughout. The [90 kg prediction](docs/midpoint.md) and the fixed frame both worked when starting already balanced.

**[One adjustment for both rows](docs/shared-depth.md)** kept all four wall points loaded in 12 of 12 simulated holds after [softening the contacts](docs/soft-contact.md). The fixed average held in eight. Each setting used prior knowledge of the balanced position. Next we will check a prediction for 90 kg.

**[Starting position matters](docs/start-shift.md)**. Shifting the already balanced 60 kg model 2 mm away from the wall immediately unloaded both upper points with all three gear loads. The 120 kg model held at that shift. Next we will test how much this depends on the assumed contact stiffness.

**[Where the feet end up](docs/sole-return.md)** depends on the floor and the leg position. In the original 30 kg simulation all 13 standing drawings cleared the ground with the waist at the joint. At the starting sole height, the feet crossed a hypothetical floor by 7 to 14 mm on return. Holding a left step kept them clear. In [20 follow-up simulations](docs/floor-response.md), all eight standing returns with a reacting floor stopped on unexpected ground support. Landing remains open.

**[Reducing gear to 25 kg](docs/light-gear.md)** cut peak line torque at 120 kg from 22.05 to 21.30 Nm in the simulation. The [compact drive comparison](docs/geared-screen.md) gives 23.9 to 24.7 kg and $1,339 to $1,355 including past spending, both incomplete. The listings disagree about torque and braking. Both weight splits kept the original simulated drives. No hardware has been selected. A [speed and torque comparison](docs/drive-window.md) found enough spare speed on paper to trade for torque. The two rated examples leave just 291 to 371 g at 25 kg for all missing parts, including that extra transmission. Every ascent also included loaded payout.

[Separate brakes and gearboxes](docs/basket-limits.md) weigh more. Counting the same example harness, rope and drive puts the partial estimate at 32.11 to 32.31 kg and $2,411.31 including $416.29 spent. The [budget view](http://127.0.0.1:8765/#budget) shows what is left for replacements and unfinished work as you change the harness stock. No purchase proposed.

**[Making both sides move together](docs/equal-motion.md)** cut peak tilt by about 90% in the simulated sideways disturbance. The load became less even. This still uses two motors. Even subtracting one gearbox from the cheapest partial estimate leaves $2,171.32 including past spending. The [one-motor simulation](docs/single-motor.md) used about 24% more battery energy at 60 kg and 44% more at 120 kg for the same half metre. Keep two motors as the baseline.

**[The simulated return still used battery energy](docs/return-energy.md)** even though the battery gained charge while the target moved down. Settling alone used more than that gain. The return from release through the final hold consumed 68 J at 60 kg and 120 J at 120 kg. The model kept its electronics powered during the separate interruption tests. A [near-full battery comparison](docs/charge-replay.md) found that both recorded trips returned more power than the virtual pack could accept when starting at 96.5% charge.

[The earlier simulation completed a climb and return](docs/return-trip.md) at 60 and 120 kg with 30 kg of assumed gear. [Interrupting both drives during descent](docs/descent-loss.md) produced drops of about 4.5 and 7.8 cm with immediate detection. One coarse run failed an energy check. The model leaves ground contact disabled. Physical fit remains open. The [old harness dimensions](docs/waist-datum.md) disagree with all 13 drawings. [Compare both body positions](http://127.0.0.1:8765/#overview) to see how that changes [arm clearance](docs/guided-fit.md).

### Earlier fit comparisons

**[The shoulder path was sensitive to the model](docs/shoulder-travel.md)**. It went from zero crossings to almost every matched drawing when the training data changed. The waist path avoided the raised hands in all five models.

**[The hand position changes the route decision](docs/reach-paths.md)**. The drawn left hand crossed the shoulder line in about half the matched raised-elbow scenes. Moving the hands to the recorded wrists removed the crossings but disconnected the arms.

**[A line behind the shoulder crossed the hand](docs/torso-routes.md)** in the middle drawing with raised elbows. All 13 body drawings showed an arm or hand crossing in that pose. The marker replay rarely flagged the same route, but it omitted most of that movement.

**[The support still crowds the arms](docs/line-clearance.md)** in the virtual replay. Raising the lines by 30 cm removed most close approaches. Adding straight supports to the original waist points erased the gain. Most of the recorded motion did not fit the virtual wall.

**[Higher pull points delayed the tilt fault](docs/raised-response.md)** by 0.27–1.20 seconds. All eight straight climbs finished, but all 16 sideways tests still failed.

[Sharing one command](docs/common-command.md) delayed the tilt fault under a sustained disturbance. Both versions use two simulated drives.

**[Could one central pull replace two?](docs/central-pull.md)** A central pull closely matched the total force in the equal-tension turn comparison, but missed a turning effect. Keep two points in the virtual model. The motor count is open.

**[Can both sides move together?](docs/turn-travel.md)** In 16 matched windows from recorded turns, equal movement missed the virtual distances by a median peak of 43.1 mm per side. Even fitting the ratio and starting offset separately in each window left 22.3 mm.

**[Why revisit the drive?](docs/drive-prices.md)** The three component pairs, rope and prior spending total $2,091.32 before a harness, already over the old $2,000 comparison. The two sides moved almost identically in nine archived straight climbs. [Compare harness costs](http://127.0.0.1:8765/#budget).

We paused the [layout search](docs/system-screen.md). With one example full-body harness, 40 m of rope and the earlier frame and roller estimates, separate parts reach 31.93–32.27 kg before all functions are covered. A compact commercial pair weighs 8.91 kg with example batteries but lists for $5,000 before batteries. Neither is a complete rig.

### What the models showed

**[Compare the body shapes](http://127.0.0.1:8765/#carried).** The [30 kg static test](docs/light-balance.md) kept 24 kg above and reduced the lower allowance from 16 to 6 kg. The short 60 kg model balanced at eight of nine settings with the heavier gearbox estimate, up from two. Only one of 13 drawings cleared the boxes in all 17 poses. The [sliding adjustment study](docs/shift-study.md) found that moving all the boxes as one unit cannot solve the other 12 shapes. The [two new layouts](docs/slide-ranges.md) covered all 13 shapes at rest, but hands and arms crossed the boxes in the movement replay. Any future layout must account for those movements.

The [JLaser footage](docs/reference-weight.md) gives no verified equipment weight. Our old winding estimate was 62.1 kg. Both 30 and 40 kg are simulation allowances. The [drive comparison](docs/drive-comparison.md) still leaves some parts unaccounted for.

The [revised layout](docs/packed-study.md) balances at rest in the short model. In the [startup study](docs/loaded-study.md), one wall contact lost all load before the model settled. We have no successful climb with this layout.

### Earlier studies

**[Compare equipment settings](docs/adjust-study.md).** The earlier short layout needed a vertical shift outside the climb model's adjustment range under the same weight assumption. Each of the three shapes needed a separate clearance check.

**[Can the gear tuck in beside the arms?](docs/side-study.md)** Allowing space beside the body still leaves a shared layout too far back for the short 60 kg model with the four front boxes fixed. The lightest case misses by less than a tenth of a millimetre in the calculation. That prompted the [comparison across shapes](docs/adjust-study.md).

**[Compare the rear layouts](http://127.0.0.1:8765/#carried).** One of 12 cases balanced at rest on the short 60 kg model. The [rear study](docs/rear-study.md) found that even this result depends on unassigned weight extending beyond the existing front boxes. We have no complete layout or evidence of safe use.

**[Compare the front layouts](docs/front-share.md).** Two arrangements cleared the recorded movement. The [four smaller boxes](docs/front-share.md) cannot recover the remaining balance gap alone with a shared layout.

**[Earlier layout comparison](docs/cargo.md).** A layout that cleared the body in 23,730 drawings put the load too far behind the waist to balance. The [three-shape study](docs/cargo.md) explains why we tested splitting the equipment.

**[Compare seven simulated wearer weights](docs/approach-range.md).** With 40 kg of virtual gear, the [slower climb](docs/approach-study.md) passed all 21 conditions at both time steps. The 60 kg model peaked at 56.67 cm against a 57.5 cm limit. Those runs assumed a centred load.

**Why did we test a slower climb?** With 40 kg of virtual equipment, the 60 kg model rose too high in all six conditions even though it finished close to the target. The 120 kg model passed the motion checks. Both kept the two contacts loaded. The [endpoint trials](docs/traction-motion.md) use hypothetical weight distributions. Fitting the equipment onto the full-body model remains unresolved.

**How much would the equipment weigh?** The climb simulation borrowed the weight of an older winding design. Its four calipers and their price belong to that older design. We [checked two gearbox families for the traction drive](docs/traction-ledger.md). If we keep the older allowances for the frame, interfaces and limiters, the partial estimates reach 38.0 to 38.2 kg or 41.8 kg before line handling and other missing parts. The actual mass and full cost are unknown. The [interface audit](docs/traction-support.md) found 7.983 kg of historical disconnect estimates and 1.5 kg of separate support allowances.

**What failed on the older design?** The [balance study](docs/weight-study.md) varied each of nine weight estimates by up to 25%. All 19 layouts still failed on the short model at 60 kg when just one estimate changed. Some combined changes remain unresolved. The four calipers and two gear units make up nearly 19 kg of the upper load. At the comparison price, the calipers alone exceed the old $2,000 benchmark.

**What happened with smaller boxes?** We [checked the moving surfaces](docs/pair-clearance.md) over 7,910 complete frames. The smaller limiter and gear pairs still got in the way. A 10% smaller battery box cleared the model alone but left too little space for the other equipment. None of 18 individual size changes restored balance for the short model at 60 kg.

**[Compare equipment sizes](http://127.0.0.1:8765/#packsize).** The original blocks on the back hold 5.7 litres together. The [earlier drive and power estimates](docs/block-volume.md) occupy about 34.5 litres as rectangular shapes. The larger boxes exposed thigh and arm crossings that the original viewer missed. Raising the deep boxes reduced overlaps from 608 to 18 in the [full replay](docs/pack-frames.md). The remaining crossings involve the left shoulder strip when the blocks turn with the back panels. The [expanded pose comparison](docs/pack-rise.md) found that individually adjusting height still left conflicts. Moving the raised boxes a little farther back removed the detected overlaps in the tested drawings. The [movement study](docs/pack-tilt.md) found that a two-degree tilt brings back overlaps on 438 survey models under one hip estimate. The connecting structure is missing from the model. If the rear group moves entirely with the upper segment, the current inventory cannot reproduce the 45% or 50% lower equipment shares from the climb comparison. The [mass comparison](docs/pack-offset.md) estimates how much the combined centre moves. The actual installed size remains unknown.

**[Compare belt shapes](http://127.0.0.1:8765/#beltfront).** Lowering the top of the belt in front cleared seven virtual drawings with crossings across three poses. Both shapes left [forearm crossings](docs/belt-front.md) in 29 drawings from two climbs. Both belt shapes used the original small equipment blocks.

**[Compare chest joins](http://127.0.0.1:8765/#chestjoin).** Ending the upper panels at the chest band's lower edge cleared panel crossings there in two sampled climbs. Local length errors rose. In a right step, [the same three models](docs/chest-rim.md) showed belt crossings across six panel layouts. The original drawing stays in the viewer.

**[Compare moving panels](http://127.0.0.1:8765/#sharing).** Sharing some length between front and opposite back panels improved both upper-panel errors in 86,848 drawings of typical poses. A [recorded turn](docs/panel-share.md) exposed losses on 1,783 of 5,428 models. [Limiting the change](docs/panel-opposition.md) avoided those increases, often by keeping the original targets. Moving the panels themselves introduced folds and belt crossings.

**[Compare size settings](http://127.0.0.1:8765/#sizes).** Two extra reference sizes improved both [standing checks](docs/path-menu.md) on 1,009 of 5,428 builds. Of these, 596 kept both gains in each climb. Reducing the change raised that count to 900. [See the paired results](docs/path-clips.md).

**[Compare thigh bands](http://127.0.0.1:8765/#legs).** A [standing adjustment](docs/hip-origin.md) cleared 223 of 956 builds with a harness issue across two poses. A [recorded turn](docs/turn-check.md) exposed new hip panel crossings on models already flagged. The [wider replay](docs/step-replay.md) found a new hip panel fold with the smaller shift. Both positions remain experimental.

**[Compare head movement](http://127.0.0.1:8765/#tracking).** Letting the head shift as it turns improved marker predictions. Neither shorter shoulder curve consistently cleared a moving head conflict across 24 model variants, and both added arm crossings. [See the paired comparison](docs/head-motion.md).

**[Tilt the model’s head](http://127.0.0.1:8765/#choice).** We paused the shoulder change because the head already intersects the torso on 12 of the 14 models that switched settings. Two other ways of positioning the head increased overlap across the survey. The [motion and height checks](docs/choice-motion.md) explain why we tested head shape.

**[Compare shoulder curves](http://127.0.0.1:8765/#shoulders).** Choosing a shorter curve on 14 of 5,428 virtual builds reduced head or neck crossings, but brought back arm and thumb contacts in some poses. The full-body viewer retains the longer curve as a reference for the [standing choices](docs/shoulder-front.md).

**[Check the 60–120 kg range](http://127.0.0.1:8765/#range).** The current drawing flagged 956 of 5,428 builds standing or raising the right knee, compared with 943 for Lower bands. The inward shoulder curve introduced head and neck crossings that the 13 examples missed. [See the paired results](docs/current-survey.md).

**[Compare the two belt edges](http://127.0.0.1:8765/#belt).** The curve cleared all 76 sampled belt-to-thigh crossings with the hip panels fixed. In 94,224 additional drawings it reduced 903 crossings to ten. [See the four remaining timestamps](docs/belt-curve.md).

**[Check the panel fold](docs/panel-exception.md).** The right front panel folded in the same drawing where both front panels crossed the belt. All three grids showed the same exception. The lower edge change left it unchanged.

**[Compare belt widths](http://127.0.0.1:8765/#width).** Keep the full-width rim as a reference. Lowering the top edge by a quarter of the belt width cleared 12 flagged drawings. A finer model exposed three new back crossings. [See both resolutions](docs/waist-width.md).

**[Compare the two belts](http://127.0.0.1:8765/#rims).** Ending the panels at the belt edges cleared panel-to-belt crossings in all 8,606 recorded-pose drawings. The largest percentage change in a panel edge rose, and 588 drawings still failed another harness check. Keep the [new geometry](docs/waist-rims.md) as a comparison. The [earlier close-up](http://127.0.0.1:8765/#joins) shows how the original belt drifted away from the panel ends.

**Keep the shoulder markers as the reference for torso movement.** They predicted two other back markers more closely in both clips. The [chest comparison](docs/torso-markers.md) did better at the front and exposed 46 additional drawings with a crossing or fold. [Compare recordings](http://127.0.0.1:8765/#torso).

**Separate panel movement from the way the model draws it.** [Compare the back panel](http://127.0.0.1:8765/#panels). Moving the interior points cut the worst edge change from 100.54% to 57.51% with the same endpoints. The [recorded pose comparison](docs/panel-motion.md) still has 591 harness issues.

**Check how the chest and waist move relative to each other.** [See the front panel change length](http://127.0.0.1:8765/#sizing). Nine linked sizes improved the standing comparison on nine of 13 builds versus separate upper and lower choices. During motion, all four tested approaches missed larger changes in the recordings. [Read the results](docs/band-settings.md).

The [110 kg simulation](docs/carried-middle.md) fell below the contact minimum in one of nine cases. Six pairs of different body and gear assumptions gave identical starting models. Balance alone cannot tell us where the gear belongs.

**Keep both directions in the balance check.** With a 120 kg simulated person and the same equipment estimate, reversing the disturbance changed the smaller contact’s minimum share of wall force from 8.60% to 32.34%. The forward case still misses the 10% criterion. [Compare 60, 110 and 120 kg](http://127.0.0.1:8765/#carried) or [read the checks](docs/carried-reverse.md).

**Use [Lower bands](docs/combined.md) as the virtual reference.** Lower chest sides and resized thigh bands together reduced harness issues from 1,389 to 591 in 8,606 sampled drawings. The dashboard opens on this version. Choose **See original** to compare the same pose. The [chest study](docs/chest-edges.md) and [thigh study](docs/leg-gap.md) explain the separate changes.

**Check the mannequin before changing the shoulder strip.** In the [hand comparison](docs/hand-replay.md), turning the drawn hand left the bent-elbow crossing in place. Aiming the forearm at the wrist-bar midpoint cleared it in all 858 drawings of that movement. Other harness issues remained in 264. Across all 102,830 paired drawings the midpoint cleared 1,130 harness issues and introduced seven, so it remains an optional comparison. Open **Why does the hand cross the shoulder?** in the dashboard and select **View midpoint** to inspect it.

**Resolve waist movement before choosing a layout.** In the [right-step study](docs/fixed-motion.md#where-the-drawings-break-down), shifting the drawn waist by a quarter of its height made it cross the body on 5,428 of 5,428 builds along the pelvis axis and 783 along the torso axis. The equipment stayed clear in both cases. The direction and amount of actual movement are unknown. On the dashboard, open **What if the waist rides up?** and choose **Show a waist overlap** for an example at half a band.

**Use Turn only as the default drawing.** The blocks follow the back panels’ angle without their slide. They kept clear of the harness and body on all 13 builds across [7,910 complete frames](docs/fixed-between.md) from one performer. The [fixed-size comparison](docs/fixed-motion.md) found 2,762 overlaps in 8,606 sampled drawings when the blocks followed the slide too. The [harness chapter](docs/carried-motion.md) prompted a separate check. Raising the waist by half a band along the pelvis axis produced 65 overlaps in 208 grouped drawings even with Turn only. The equipment dimensions and actual movement remain unknown.

**The 120 kg balance result depends on the assumed equipment distribution.** The [original comparison](docs/carried-balance.md) still fails at 8.60% against a 10% minimum contact share. At the same [62.143 kg estimated equipment total](docs/carried-mass.md), two [alternative distributions](docs/carried-split.md) gave 0.40% and 15.76% after rebalancing. Both time steps agreed on which cases fell short. The actual distribution remains unknown. The [reverse comparison](docs/carried-reverse.md) changes the ranking of those same assumptions.

**How the original shoulder layout was selected.** Counting the bands as well as the connecting panels exposed problems in 6,663 of 8,606 drawings with the earlier extended curve. Shaping the bands around the torso and changing hip movement reduced that to 2,803. Moving the shoulder strips closer reduced it to 1,389. [Arm outlines](docs/rig-arms.md) and thigh shape strongly affect these counts.

**The 60–120 kg goal remains open.** In the [paired survey comparison](docs/combined.md), 943 of 5,428 builds still had a crossing standing or taking a right step, down from [3,338](docs/rig-coverage.md). In the 115–120 kg group, 28 of 58 remained flagged. The [thigh study](docs/thigh-shape.md) separates crossing bands from cases where the mannequin’s own thighs also cross. These counts describe the model. They cannot estimate the number of people who could wear or use a physical design.

**Adjustment at standing is only one check.** Changing the continuous panels to match each build at standing reduced the worst error in movement, but the [individual references](docs/rig-adjust.md) made 128 of 208 moving cases worse.

**[What public harness research gives us](docs/harness-research.md).** We checked climbing, industrial, rescue, bungee and parachute sources. Published models let us test size selection. [Downloadable models](docs/harness-design-sources.md) provided no verified match between an editable full-body design and physical tests of that version.

Try the [measurement comparison](http://127.0.0.1:8765/#fit). On 5,428 survey records a mass-only rule and a [published two-input chart](docs/harness-chart.md) disagreed on 89–104 labels. Even within the same middle size the central 80% of thigh measurements spanned 11.1 cm in one group and 11.7 cm in the other. A small label difference can hide substantial variation in build.

**Keep independent waist, back and thigh dimensions.** Even the best [height lookup](docs/body-sizes.md) reproduced only 889 of 5,428 three-label combinations. The [commercial comparisons](docs/full-body-catalogue.md) remain benchmarks. None is selected.

**Keep the chest and thighs moving separately in the model.** A drawing that followed only part of each bend scored well but cut through its own body regions in 34 of 49 checks. The revised separate bands avoided those crossings. [Opposite-leg overlap](docs/body-motion.md) and [uncertain body shape](docs/body-sections.md) remain open.

**Sideways motion matters.** In [two recorded climbs](docs/body-lateral.md), each knee helped predict the corresponding thigh marker. In the drawing, the bands touched or crossed in 186 of 714 outward samples and 459 of 714 inward samples. [Upper and lower body movement](docs/body-regions.md) differed enough across recordings that we kept four separate regions.

**Independent assessment remains open.** Actual mass worn, whole-system protection, recovery and site requirements remain unresolved. No purchase is proposed.

The [vest viewer](http://127.0.0.1:8765/#vest) is an optional [torso study](docs/fit-shell.md). Its [mannequin](docs/fit-perimeter.md) understated waist circumference by about 50 mm at the median. This work is parked.

### Earlier motion model results

**The mass split changes the result.** After changing the lower share of simulated person mass from 50% to 55% and rebalancing, [all nine new climbs](docs/body-balance.md) finished. At 120 kg the less loaded contact fell to 4.23% of the total reaction, below the model's 10% check. The new split is hypothetical.

Both [unchanged starting poses](docs/body-start.md) failed with the altered mass distribution. After reproducing the new starting poses, [all four contact swaps](docs/body-registration.md) failed before motion. The simulations depend on preparation.

**The prepared climbs worked. Changing balance exposed a limit.** With the lines already attached, [all seven masses from 60 to 120 kg](docs/span-motion.md) climbed half a metre and settled within 5 mm of the target. With [a turning moment during the climb](docs/span-disturbance.md), the 110 and 120 kg models lost pressure at the lower point and tilted in one direction. [Two finer time steps](docs/span-refine.md) agreed on both failures and both successful controls. The combined check failed because of [one status label at 4.00 s](docs/phase-boundary.md).

Each mass used a separately calibrated position and angle. The simulation adds 66.743 kg of equipment. Real fit, cost and performance remain open.

**[Open project overview](http://127.0.0.1:8765/)** · [Supported motion](docs/contact-first-decision-2026-10-23.md) · [72 paired scenes in 3D](http://127.0.0.1:8765/#evidence) · [Fit research](http://127.0.0.1:8765/#fit)

| Question | Latest evidence |
| --- | --- |
| Could redistributing pressure keep the same motion? | [At 120 kg](docs/span-bounds.md) even the entire wall force at the upper point fell short in 49 saved frames. |
| Would shifting both points work? | [Only in an ideal calculation](docs/span-offset.md) with independently chosen forces. A shift with unchanged forces breaks the original balance. |
| Where do the arms go? | [Two postures of one mannequin](docs/articulated-overlay.md) gave opposite answers in all 3,697 frames. [Survey arm lengths](docs/arm-reach.md) alone cannot settle real fit. [Compare both poses](http://127.0.0.1:8765/#fit). |
| Does knowing the weight tell us how to balance the load? | [Changing the turning moment at the same mass](docs/span-sensitivity.md) broke the initial balance. Readjusting recovered 12 of 14 changed starts. |
| Can the drive or power stay at the site? | No. The [earlier site comparison](docs/site-boundary.md) is historical. Both travel with the wearer. |
| Can everyone start on the same settings? | [One unchanged setting](docs/contact-start.md) failed to reproduce six starting poses. [Shifting and tilting a pair with the same spacing](docs/contact-span.md) recovered all seven known starting balances. |
| What keeps the load upright? | The simulation moves the point where the wall pushes back. [Freezing its height relative to the centre of mass](docs/contact-passive.md) triggered the tilt limit in every comparison. [Two finer runs](docs/contact-refine.md) confirmed the 120 kg tilt failure after the coarse run failed a numerical check. |
| How far does it climb? | In the [seven archived simulations](docs/motion-replay.md) two lines already attached above the load lift it about half a metre with ideal wall support. The model includes 66.743 kg of equipment. |
| What clears the virtual box? | [21,600 virtual segments](docs/box-clearance.md) cleared the nominal ballast enclosure. Real attachment surfaces, component thickness and body geometry are missing. |
| What changed the balance result? | [Relative motion on an ideal sliding plane](docs/contact-relative.md) allowed all 1,728 off-centre cases to balance at unchanged lengths. [Reversing the contact](docs/contact-face.md) also worked on a virtual ballast box. |
| Does the virtual layout tolerate a sideways mass shift? | [0 of 1,728 off-centre cases](docs/contact-lateral.md) balanced at fixed geometry. [Rotating both bodies together](docs/contact-rotation.md) cannot resolve this with the original lengths. |
| Can we trust the space around the wall points? | The closest hypothetical side path gap fell from [9.8 mm centred](docs/contact-clearance.md) to [5.6 mm off centre](docs/relative-clearance.md). [5,427 of 5,428 survey records](docs/body-envelope.md) exceed the ballast box in width or depth. Physical clearance remains open. |
| Is the 40 kg example a real package? | [107 archived entries](docs/mass-bridge.md) total 66.743 kg. [Setting aside earlier-stage entries](docs/climb-scope.md) leaves 62.143 kg in estimates. Actual wearable mass and site costs are unknown. |
| Can the old fixture simply get lighter? | [432 static checks](docs/contact-mass.md) exposed a problem with the original layout. [A separate virtual layout for each equipment mass](docs/contact-centre.md) recovered all 54 cases per mass. Physical clearance remains unknown. |
| Can the same rig fit different people? | [Two manufacturers’ charts checked against 5,428 profiles](docs/fit-coverage.md). Each single size excluded some heights. Adjustment at donning remains unverified. |
| Which simulations still count? | [Seven sampled masses completed the pad-assisted model](docs/evidence-review.md). [Two finer timestep comparisons](docs/contact-convergence.md) agree for one 120 kg power-loss case. The coarse comparison still fails. |
| What will it cost? | [Four merchandise comparisons](docs/cost-options.md). No purchase proposed. Full project cost remains unknown. |
| Do we need a sizing exercise? | No action needed. The optional [label trial](docs/adjustment-trial.md) is parked. [Three shortcuts](docs/adjustment-shortcuts.md) matched 27.7% of held-out survey targets. |

</details>

[Current work and owners](project/board.json) · [Board changes](https://github.com/nikakogho/ODM/commits/main/project/board.json) · [Project history](https://github.com/nikakogho/ODM/commits/main/)

## Open the local dashboard

Clone the repository. With Python 3.10+ installed, double-click [Open ODM.cmd](Open%20ODM.cmd) on Windows or run `python desk/server.py --open`. The dashboard needs no extra packages. Keep the server running while using [the local app](http://127.0.0.1:8765/). Press Ctrl+C to stop it.

## Where work lives

- **Overview** shows the current question, open work, latest changes and decisions needing you. **Work** lets you filter by owner or status and open a task to update it. History records changes. **Team** links responsibilities to assignments.
- **Fit** compares sizing options. **Evidence** compares wall support during motion and shows the 3D clearance studies. **Budget** separates the documented order from unknown future costs.
- The lead maintains [board.json](project/board.json) and the [budget ledger](project/budget.json). The [fit study](docs/fit-study.md) regenerates [fit.json](project/fit.json). Only task edits write through the UI. The desk runs locally and reads the files when opened or refocused. It does not schedule agents.
- [Who owns what](docs/operating-model.md) · [Engineering review](docs/evidence-review.md) · [Purchases](docs/cost-review.md) · [Historical work](docs/README.md)

## Continuing the project

Read the board before choosing work. Keep one accountable owner per task. For a change in direction, update the focus, brief, date and history together. Record the result and what would reopen it. A closed investigation can have a negative result. Reuse a model only within its documented limits.

Below the project summary on Overview, press **Play** to watch [the two contacts share the wall force](docs/span-replay.md). Drag the view to rotate, or use the left and right arrow keys on the illustration. **Why one fixed point failed** freezes an earlier [90 kg comparison](docs/tilt-replay.md) at the first recorded fault. Open [Evidence](http://127.0.0.1:8765/#evidence) for the three-model comparison.

Run `python -B -m unittest desk.test_server scripts.test_harness_height scripts.test_fit_study scripts.test_motion_replay scripts.test_tilt_replay scripts.test_contact_passive scripts.test_contact_refine scripts.test_contact_inverse scripts.test_contact_rows scripts.test_contact_start scripts.test_contact_span scripts.test_span_motion scripts.test_span_replay scripts.test_span_sensitivity scripts.test_span_disturbance scripts.test_span_bounds scripts.test_span_proxy` and `node --test desk/test_body_map.js desk/test_climb.js desk/test_trial.js` for offline desk and comparison checks. The [engineering review](docs/evidence-review.md) lists separate simulation checks.

Dashboard edits save locally. Commit and push reviewed updates to publish progress. Keep private information out of tasks, including their history. Keep scratch runs under `tmp/` and retain the evidence needed to reproduce decisions.

One historical audit input uses Git LFS. Run `git lfs pull` for that input if needed. The desk works without it. Downloaded supplier manuals and page images stay local. Their source notes remain in the archive. The [commit index](docs/history-map.tsv) maps original IDs in older reports to the corresponding public commits.
