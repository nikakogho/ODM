# Does sideways motion fade after a small disturbance? (#660)

**Yes, slowly.** After 12 seconds of free motion the short model still had 61% of the added energy and the tall model had 27%. Both models continued to sway. All 12 runs kept both lines taut and all four wall points loaded.

We started from [the suspended equilibria](nine-flex-hold.md) and gave both segments the same initial sideways velocity of 10 mm/s. The table gives the peak displacement of the midpoint between the two line attachments relative to its starting position, in four consecutive windows. The two time steps and three balance controls agree at the precision shown.

| Drawing and wearer | 0–3 s | 3–6 s | 6–9 s | 9–12 s | Added energy | Fraction left at 12 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 5.01 mm | 4.70 mm | 4.40 mm | 4.12 mm | 4.41 mJ | 61.1% |
| Tall 120 kg | 4.73 mm | 3.97 mm | 3.34 mm | 2.80 mm | 7.41 mJ | 27.0% |

The first two large peaks on the same side were about 3.11 s apart on the short drawing and 3.02 s apart on the tall drawing. The [slowest undamped modes](nine-hold-modes.md) predicted periods of 3.13 and 3.08 s. This release combines several modes.

## What dissipated the energy?

More than 99% of the recorded losses came from the joint damping assumption. The line and wall terms together dissipated under 0.24% of the initial disturbance energy. The virtual joint damping is 60, 60 and 90 N m s/rad in the lower body's local axes. The wall damps motion only into a compressed point at 500 N s/m per point. The line damping calculated at the fixed lengths is about 393 and 376 N s/m per line respectively. The original air drag is zero. These values are model inputs. The decay rate depends on them.

## Matched checks

- Both time grids, 0.25 and 0.50 ms, use the 28.16 kg equipment model and original region of 881 cells per side. We use the [reconstructed lower tensor](nine-region-tensor.md) based on the 10 m inventory and keep the upper diagonal inertia about its shifted centre.
- The centred and positive 65.8 kg mm controls start moving right. The negative control reflects both the equipment offset and the imposed velocity. Corresponding trajectories reflect one another. A reflected pair alone cannot establish a response to other disturbance directions.
- We integrate the nonlinear Newton–Euler equations in common joint coordinates. Both rotations use quaternions. Fourth-order Runge–Kutta advances positions and rates, normalizes rotations after each step and integrates the four loss terms using the same stage weights.
- We check line force, normal reaction, wall cap, centre of wall pressure and joint limits at every step and intermediate stage. The smallest line pull exceeded 435 N. The weakest point stayed above 27 N. A regime change stops the comparison. The [archive](../project/nine-hold-decay.json) retains stepwise extrema and a 50 ms trace.
- The largest energy accounting error was less than 3e-9 of the disturbance energy. The two grids agreed within 0.00001 mm at the shared trace times. The [independent tests](../scripts/test_nine_hold_decay.py) reconstruct the internal reaction force and acceleration and compare the energy derivative with the loss terms.

The clock here starts at release. The simulation keeps the anchor positions and both paid lengths fixed throughout. It contains no floor, drive response or changing inventory. A declining response to this one disturbance cannot establish stability under other disturbances, through descent or on contact with the floor. This result gives no human-use assessment.

[Integrator](../scripts/nine_hold_decay.py) | [Joint and damping laws](../scripts/nine_hold_decay_laws.py)

Use a fresh path in the contact environment. The integrator uses Numba and two shared-memory workers.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hold_decay --output tmp/decay660/repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_hold_decay
```
