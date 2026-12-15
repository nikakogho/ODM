# Does the hand clear the supports at the suspended hold?

**The answer changes with the wrist reconstruction.** At frame 3708 of clip 01_04 the original arm drawing clears the [short 60 kg hold](nine-flex-hold.md). Using the midpoint of both wrist markers puts the left hand through the wall and inside the upper support envelope. This is one conditional virtual comparison. It leaves the [99 survey passes](nine-support-gap.md) unchanged and arm clearance unverified.

## When the arms move with the torso

Each range covers both archived time steps, three upper equipment offsets and 64- and 128-point meshes. Positive gaps mean space to the wall. All six poses use the original larger storage region and 28.16 kg of equipment.

| Hand drawing | Nearest wall gap, mm | Overlap within 10 mm of a support |
| --- | ---: | --- |
| Original | 1.81 to 1.93 | None |
| Turn hand toward marker | 3.54 to 3.66 | None |
| Wrist midpoint | −11.33 to −11.17 | Left hand, upper span |
| Wrist midpoint and turn | −5.25 to −5.11 | None |

The midpoint hand was 0.32–1.14 mm from the fixed span centreline. It also intersected the alternative span projected to the wall. The wall crossing already excludes this pose, so moving just the support cannot recover it. No reconstruction contacted the virtual lines at their 5.5 mm radius.

## When the hands stay in place

The [earlier fixed-hand check](nine-both.md) changed support while the feet stayed near the floor. Here the body joint is **506 mm higher** than at the earlier quarter-support stance. Keeping those same world targets would put the two wrists 87–97 mm beyond the model's reach with the original wrist and 120–142 mm beyond it with the midpoint wrist. All cases stop at reach. There is no valid fixed-hand collision result for the lifted pose.

The recorded frame has no known timing relative to the simulated 12-second hold. Neither the grip nor the marker interpretation is established. The next informative test would transfer the persistent lower-span conflict at frame 444 once an equivalent tall 60 kg hold exists. The tall 120 kg case does not reproduce that pairing.

## How the transfer was checked

- The [earlier reconstruction](nine-radii.md) used a 30 kg equipment assumption. At 64 points we recovered the quarter-support midpoint distances of 2.836 and 3.164 mm for the fixed and projected spans, and 9.014 and 2.973 mm at full support with hands held fixed. The full-support torso-following control also recovered its 7.536 mm wall crossing.
- We transformed the [16 rigid segments](nine-frame-store.md) from joint-relative drawing coordinates into the lower body. We verified both eyes, all four unprojected tips, line lengths, upper mass centre and wall compressions at each solved hold. Both fixed anchors agreed across all eight world frames within 0.000001 mm. This tests numerical registration only.
- The arms use the solved upper rotation. The projected alternative moves the tip to the wall and redraws the branch only for comparison. Neither hand arrangement feeds forces or a changed mass distribution back into the solver. No motion sequence, adjustment or physical fit was tested.

[Results](../project/nine-span-transfer.json) · [Registration](../scripts/nine_span_transfer.py) · [Mesh replay](../scripts/nine_span_transfer.js) · [Public tests](../scripts/test_nine_span_transfer.py)

The public tests require no private data. Regeneration uses the private [matched recording](nine-spans.md) with a fresh output path.

```powershell
python -B -m unittest scripts.test_nine_span_transfer
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_span_transfer --folder tmp/split469 --output tmp/span-repeat.json
```
