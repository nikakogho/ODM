# Can the two prepared starts share the same contact points?

**Neither swap works at either mass.** All four starts reproduce their own contact forces and moments. All four swaps miss the equilibrium checks before motion begins. The [earlier change in tilt outcome](body-balance.md) remains a comparison of two separately prepared simulations.

Each cell gives the total simulated wall force minus the target for that row’s starting pose. The percentages identify the share of modelled person mass assigned to the lower segment.

| Simulated mass | Prepared pose | Points from 50% start | Points from 55% start |
| --- | --- | ---: | ---: |
| 110 kg | 50% | Pass, ≈ 0 N | −192.85 N |
| 110 kg | 55% | +392.39 N | Pass, ≈ 0 N |
| 120 kg | 50% | Pass, ≈ 0 N | −206.51 N |
| 120 kg | 55% | +337.58 N | Pass, ≈ 0 N |

On the 50% poses, transferring the 55% contact points leaves both unloaded. In the reverse direction both stay loaded but their combined force is too high. Every matching pair meets the existing 10% minimum share and the largest absolute force or moment discrepancy is below 10⁻¹⁰ in SI units. The [existing limit](../work/contact-rows-v1/protocol.json) is 10⁻⁷.

## What the comparison isolates

The [previous check](body-start.md) changed mass distribution while keeping the old pose. This test holds each separately settled pose and mass distribution fixed and swaps only the pair of contact points. Each stored registration was converted once to lower-body coordinates at its own starting pose. The swapped points keep those coordinates. No new registration was fitted.

The [script](../scripts/body_registration.py) read the original 50% starting frames and reran only equilibrium preparation for 55%. Both new initialization reports matched the archived SHA-256 digests for their mass before use. Those digests cover the initialization reports. The full changed poses were absent from the earlier records. Reapplying the recorded settings independently reproduced their saved contact shares and residuals. No new climb was integrated. The result describes these virtual starts only and cannot predict a swapped trajectory.

The [data](../project/body-registration.json) preserve the four starting states and all eight comparisons. Run `python -B -m unittest scripts.test_body_registration` for offline checks, including an independent calculation of forces and pitch moments. Reproducing the equilibrium reports requires both local 0.25 ms controls in `tmp/span-motion-v1` and a fresh output path with `python -B -m scripts.body_registration --output tmp/body-registration-repeat.json`.
