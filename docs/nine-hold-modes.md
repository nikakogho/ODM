# How fast can the suspended model oscillate? (#659)

**The slowest cycle takes about three seconds. The fastest takes 38 to 50 milliseconds.** Both involve sideways motion absent from the earlier planar returns. The two existing time steps give at least 75 samples per fastest cycle around this virtual hold. That makes a small three-dimensional disturbance a useful next test.

| Drawing and wearer | Slowest mode, Hz | Fastest mode, Hz | Steps per fastest cycle at 0.50 ms | At 0.25 ms |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.320 | 26.403 | 75.7 | 151.5 |
| Tall 120 kg | 0.324 | 20.125 | 99.4 | 198.8 |

All 12 [static roots](nine-flex-hold.md) have nine positive squared frequencies. The table rounds identically with the electronics centred, offset to the right or reflected to the left. The centred model separates into four modes in the original plane and five involving sideways translation, yaw or roll. The latter are modes 1, 3, 4, 6 and 9 in increasing frequency order. Under bias those groups can mix, but each mode still has a squared overlap above 0.9999 with its centred counterpart, using the centred mass matrix to measure overlap.

## What sets these numbers

The model carries 28.16 kg with the original 881 cells per side. At each root the [velocity map](nine-flex-tangent.md) gives the attachment midpoint velocity, lower angular velocity and relative upper angular velocity. We compute the joint velocity once. Each segment then has its own centre velocity and rotation in its local axes. Their combined kinetic energy gives the nine-coordinate mass matrix M. Every matrix is positive definite and rank nine at a relative cutoff of 1e-10. Its condition number is 81 to 83 using metres and radians.

We pair M with the symmetric part of the finest [restoring derivative](../project/nine-flex-tangent.json) K. In K v = λ M v, λ is squared angular frequency. We divide its positive square root by 2π to obtain cycles per second. Changing the derivative spacing across all three recorded steps changes these frequencies by less than 0.000001 Hz. The [independent checks](../scripts/test_nine_hold_modes.py) recover kinetic energy from position and orientation differences and solve for the frequencies separately.

The primary comparison uses both segments' diagonal inertias from the [motion archive](nine-region-motion.md). We shift the upper centre for the assumed offset while holding its inertia about that centre fixed. Replacing the lower diagonal with either [reconstructed lower tensor](nine-region-tensor.md) changes each frequency by less than 0.45%. Neither tensor measures the actual equipment. The upper products of inertia and the effect of contents moving during a trip remain unknown.

## What this leaves open

The equations hold each line payout fixed, both lines taut, all four wall points active and the joint inside its soft limits. There is no floor, damping, control response or powered movement in this calculation. The available steps per cycle describe sampling only. They cannot settle integration accuracy, a change of contact, landing peaks or stability during a return. A useful follow-up would compare an actual small disturbance on both time grids with the predicted cycles, recording contact loss and growth or decay. No physical use follows from this model.

[Results and mode vectors](../project/nine-hold-modes.json) | [Calculation](../scripts/nine_hold_modes.py)

To rerun with the archived inputs use a fresh output path.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hold_modes --output tmp/hold-modes-check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_hold_modes
```
