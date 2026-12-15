# Does the smaller storage shape change the 3D descent? (#678)

**The change in the model was small.** Reducing storage from 881 to 725 cells per side moved both feet about 0.002 mm higher at a shared point near the floor. The smaller layout reached the conservative stopping point 0.5 ms later in all four nominal comparisons. This does not measure a difference in landing time. Every simulation stopped above the floor.

The estimated rightward equipment bias had a larger effect on the difference between feet. The right sole was already lower at the start of descent. The difference shrank as the model approached the floor. Reflecting the equipment bias made the left sole lower instead. Both feet stayed level with the equipment centred.

| Drawing and wearer | Initial sole height difference, mm | Maximum difference, mm | Difference near floor, mm | Additional right wall force near floor, N | Additional right line pull near floor, N |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.0224 | 0.0224 | 0.0188 | 0.245 | 1.639 |
| Tall 120 kg | 0.0212 | 0.0212 | 0.0175 | 0.319 | 2.088 |

The table describes the nominal 65.8 kg mm first moment. The near-floor columns compare left and right at the last tick shared by all seven variants of each drawing and time step. Both layouts agree at the precision shown. The wall value sums the two normal reactions on each side. Surface area and local pressure are unknown.

## Same observation time for both shapes

The table below uses those same shared ticks. Each value is the nominal right sole's clearance in micrometres. The change from trimming appears on both feet. Replacing the upper body's assumed yz inertia term with zero changed the right clearance by less than 0.001 micrometre at these readings. These are numerical differences under a rigid drawing assumption. They are far too small to infer which foot would touch first on a person.

| Drawing | Step, ms | Shared time, s | Original clearance, µm | Smaller clearance, µm |
| --- | ---: | ---: | ---: | ---: |
| Short | 0.25 | 21.38450 | 1.663 | 3.319 |
| Short | 0.50 | 21.38400 | 3.322 | 4.978 |
| Tall | 0.25 | 21.37175 | 2.011 | 3.872 |
| Tall | 0.50 | 21.37150 | 3.070 | 4.931 |

## Where each run starts

We reused the [original descent inputs](nine-descent-replay.md). The measured model pose at 12 seconds supplies the centred 881-cell reference. We add the difference between each [static solution](nine-trim-hold-3d.md) and the centred reference solution. The nine coordinates are the two line attachments' midpoint, lower pitch, yaw and roll, and the upper segment's rotation vector relative to the lower segment. We retain the recorded lower centre velocity and both world angular velocities and recompute the shared joint velocity using the changed lever arm. The smaller layout and the biased starts have no simulated ascent in this comparison.

All 28 trials carry the same 28.16 kg equipment allowance. Each uses its matching [lower](nine-region-tensor.md) and [upper](nine-upper-tensor.md) inertia tensors. The stored contents remain frozen at the earlier inventory split. Both sides follow the same recorded payout and rate at every tick. The motor controller cannot adapt to a changed load in this replay.

We compared centred, nominal and reflected first moments on both layouts, drawings and step sizes. The smaller layout also has a nominal run with the upper yz term set to zero. The centred 881-cell case reproduces the previous descent's line pull, wall load and gaps at all shared archived sample times within 1e-6 N or mm.

## Stopping before floor contact

The [sole model](nine-spatial-sole.md) uses six rigid elliptical rings per foot. For the candidate semi-implicit step, let v be the new vertical velocity of the lower mass centre and ω its new angular velocity. We bound the possible drop of any sole point by Δt × (max(0, −v) + |ω| R), where R bounds the distance of every ring from that mass centre. We stop when either current gap is no more than twice this bound. No trial advances into the first recorded floor reaction. Two fine-step centred runs reached the last allowed tick before the gap rule fired. The other 26 stopped on the gap rule.

All line pulls stayed above 432 N and each of the four wall reactions exceeded 24 N on the sampled steps. No load limit or joint limit stopped a run. These simulations do not address floor impulses, changing contact during landing, active balancing, fit under load or human use.

[Results](../project/nine-trim-descent.json) | [Initial state](../scripts/nine_trim_descent_input.py) | [Step and stopping rule](../scripts/nine_trim_descent_kernel.py) | [Independent tests](../scripts/test_nine_trim_descent.py)

Use the matching [recordings](../project/nine-descent-input.json) with Node and the contact environment. Use fresh paths for the results. The calculation runs up to three single-threaded workers.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
$env:NUMBA_CACHE_DIR='tmp/trim678/cache'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trim_descent --folder tmp/descent670 --work tmp/trim678/repeat --output tmp/trim678/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_trim_descent
```
