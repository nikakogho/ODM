# Integration Gate I1 — continuous deployment-to-retraction handoff

## Decision awaiting approval

The I1 development model passes all 12 declared checks. It now joins the
approved deployment and retraction work on one continuous state boundary:

- A2 uses the same 100 kN/m reduced tether stiffness as Stage 5;
- A3 continues the A2 body-recoil state instead of discarding it;
- exact paid length, endpoint chord, free slack, stopped output, receiver state,
  battery state and temperatures initialize I1;
- one A3 side is mirrored to form the two-line symmetric I1 reduction;
- both Stage 5 drive axes remove slack, perform a low-load seat check, lift the
  160 kg design mass and transfer into a mechanical hold.

This is a development simulation, not hardware validation or authorization for
human use.

## The geometry error I1 caught

The earlier toy target was nearly level with the launcher. A taut line to it
would pull almost horizontally and could not reproduce the Stage 6 vertical
lift. I1 rejected that geometry as an integration baseline.

The revised provisional case aims each mirrored side at a receiver near 4.5 m
height from a 1.2 m guide, 8 m horizontally away. The A2 nominal launch angle is
33.5 degrees and its target interval is 4.3–4.7 m. This is a configurable
simulation input, not an aiming recommendation. A2 and A3 were rerun and their
tests still pass.

```text
               left receiver                         right receiver
              (-7.966, +3.300)                      (+7.966, +3.300)
                     ●                                     ●
                      ╲                                   ╱
                       ╲  8.622 m chord each             ╱
                        ╲ 22.50° above horizontal       ╱
                         ╲                             ╱
                          ● 160 kg reduced body point
                          ↑ commanded 0.50 m lift
```

The left side is a mirror of the simulated right-side A3 history. Independent
left/right timing, misses and asymmetric capture remain A4/A5 work.

## Exact A3 → I1 state

Per side:

| State | Saved value |
|---|---:|
| Receiver horizontal / vertical offset | 7.965742 / 3.299560 m |
| Endpoint chord | 8.622073 m |
| Paid-out unstretched line | 8.835770 m |
| Actual free slack | 0.213698 m |
| A3 added payout after impact | 0.216793 m |
| Capstan surface speed | 0 m/s |
| Body recoil position x / y | 0.000709 / 0.000439 m |
| Body recoil velocity x / y | −0.006161 / −0.003925 m/s |
| Receiver qualification | passed in A3's synthetic model |

`Added payout` and `free slack` are not identical: the endpoint moved during
contact and the pre-impact line had a small elastic extension. I1 uses
`paid length − endpoint chord = 0.213698 m`.

The Stage 5 source starts at 65% state of charge and 25 °C because A1–A3 did
not draw from that modeled battery. This unchanged value is explicit.

## What the reduced physics means

Horizontal forces cancel only because the two sides are exact mirrors. For
either side:

```text
d(y) = sqrt(horizontal_offset² + (vertical_offset − y)²)
e    = retrieved_length − inherited_slack + d(y) − d(0)
T    = max(0, k e + c e_dot), limited by capstan traction
vertical force on body = 2 T sin(line_angle)
body acceleration      = (vertical force − m g) / m
```

At 22.50 degrees, static equilibrium requires 2.050 kN per line. The line angle
is recomputed as the body rises.

## Nominal sequence

| Time | Event | Meaning |
|---:|---|---|
| 0.000 s | `HANDOFF_VERIFY` | Exact A3 state loaded |
| 0.100 s | clutch locked | Permitted only because output is stopped |
| 0.200 s | payout brake release | Launch-side catch brake releases |
| 0.250–0.350 s | holding brake release | Drivetrain brake releases gradually |
| 0.350 s | `SLACK_PICKUP` | Both axes retrieve at 0.08 m/s |
| 3.240 s | line contact | Inherited free slack is gone |
| 3.315 s | 300 N seat load | Confirms a connected load path |
| 3.565 s | seat check passed | Ascent becomes eligible |
| 3.738 s | liftoff | Vertical tension components exceed weight |
| 4.785 s | first 0.50 m crossing | Brake is not yet applied |
| 4.785–6.885 s | `POSITION_SETTLE` | Motor control removes motion |
| 6.885 s | `HOLD` | Spring-applied brake takes stationary load |

An earlier I1 draft applied the brake at the first height crossing and produced
a 2.865 kN line spike, above the 2.8 kN soft boundary. The added settle state
reduces the accepted peak to 2.555 kN. This is a sequencing correction, not a
new expensive mechanism.

## Nominal result

| Quantity | Result | Development boundary |
|---|---:|---:|
| Final vertical displacement | 0.4973 m | 0.500 ± 0.005 m |
| Initial static tension per side | 2.050 kN | — |
| Peak tension per side | 2.555 kN | 2.800 kN soft / 3.500 kN maximum |
| Capstan traction capacity per side | 3.688 kN | must exceed required tension |
| Peak phase current per motor | 78.57 A | 100 A |
| Peak shared-pack discharge current | 57.10 A | 90 A |
| Minimum bus voltage | 46.92 V | inside modeled ESC range |
| Peak motor temperature | 28.07 °C | synthetic thermal model |
| Limiter trip | no | 6.5 N·m input setting |
| 22.2 kN anchor requirement | not demonstrated | remains open |

The result uses two owned Flipsky 63100 140KV motors, one drive axis per line,
provisional 16:1 gearboxes, 30 mm traction capstans and the 14S2P screening
battery. Only components listed as bought in `docs/parts.md` are constraints.

## Proof-load correction

A3's 2.594 kN load is a synthetic receiver qualification, not a runtime command
to replay. At 22.50 degrees, a one-side pull contains approximately 2.396 kN
horizontal and 0.993 kN vertical force. An unrestrained 160 kg body would need a
ground-friction coefficient above 4.15 to remain stationary; pulling both sides
to that load would lift it.

I1 therefore uses a 300 N per-side runtime seat check. The 2.594 kN receiver
qualification belongs in a restrained/offline fixture or separately modeled
procedure. Neither demonstrates the 22.2 kN structural requirement.

## Fault cases

| Case | Deterministic result |
|---|---|
| Output moving at handoff | `HANDOFF_OUTPUT_MOVING`; clutch never engages |
| Keeper state absent | `KEEPER_STATE_INVALID`; no retraction |
| Slack manually reset to 0.030 m | `HANDOFF_LENGTH_DISCONTINUITY` |
| Remote heartbeat lost during pickup | `REMOTE_TIMEOUT`; before line contact |
| Keeper opens during seat check | `KEEPER_OPEN_UNDER_LOAD` near 317 N |
| Capstan friction reduced to 0.08 | `TRACTION_CAPACITY_BELOW_STATIC_LOAD` |

The moving-output case confirms that A3's launch-side catch brake remains a
functional requirement. The clutch is never used to arrest launch rpm.

## Verification

- all 12 I1 checks pass;
- halving the 0.25 ms step changes final height by 0.0000034 m, peak tension by
  0.017 N and seat-check time by 0 s;
- all 132 repository tests pass after the compatibility revision;
- runs record scenario, dependency and model hashes.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a2.py --run-id candidate_reduced_tether
python simulation/scripts/run_anchor_a3.py --run-id candidate_engineered_receiver
python simulation/scripts/run_integration_i1.py --run-id candidate_continuous_handoff
python -m unittest discover -s simulation/tests -v
```

## Approval gate and next step

Approve I1 only if these points are clear:

- same-height attachment was rejected; the elevated geometry is provisional;
- one deployment is mirrored, not mistaken for two independent successes;
- paid length, chord and free slack cross without reset;
- the 300 N seat check is not structural proof;
- motor settling precedes holding-brake application;
- no harness, body rotation or human-safety conclusion exists yet.

After approval, A4 adds two-hand arming, launch/capture asymmetry, misfire,
partial launch, accidental rewind request and reset logic. Stage 7 then replaces
the point mass with an articulated 2D body and provisional harness load path.
