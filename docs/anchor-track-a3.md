# Anchor Track A3 — Contact, positive capture and proof state

## Decision awaiting approval

> **I1 compatibility revision:** A3 remains an approved development stage, but
> its executable input is now the elevated A2 result. The handoff contains
> 8.835770 m paid line, an 8.622073 m endpoint chord, 0.213698 m actual free
> slack, zero output speed and continued recoil coordinates. The output-brake
> event absorbs 9.919 J and adds 0.216793 m of payout. These values supersede
> older same-height baseline numbers below. See `docs/integration-gate-i1.md`.

Track A3 passes all 12 development checks. It takes the exact nominal A2 impact
and payout state and applies it to one explicit attachment concept: a synthetic
engineered steel receiver with a compliant backstop, funnel, positive keeper
and prescribed receiver proof load.

This does not establish that an arbitrary wall can be captured. The flat-wall
case rebounds and is correctly reported as a failure.

The nominal result reaches `READY_FOR_I1_HANDOFF`, which means only that the
simulation state is complete enough to begin the first coupled deployment and
rewinding model. The real-hardware and human-use gates remain closed.

## What is being modeled

```text
incoming attachment head                         engineered receiver

      tether ---- [ 0.45 kg head ]  --->    | throat | compliant pocket |
                                             |        |                  |
                                             | keeper closes behind head|

normal coordinate:      into receiver
tangential coordinate:  vertical offset inside throat
orientation coordinate: head angle relative to receiver
```

The local impact state comes directly from A2:

| Handoff input | Value |
|---|---:|
| Normal speed | 12.3838 m/s |
| Tangential speed | −2.8959 m/s |
| Impact height / receiver centre | 1.19344 / 1.200 m |
| Head orientation / angular speed | 0° / 0 rad/s |
| Deployed tether | 7.96306 m |
| Payout speed | 12.3794 m/s |
| Output speed | 3,940.5 rpm |
| Tether tension | 2.433 N |

No position, velocity, payout or tension is reset at the A2/A3 boundary.

## Synthetic receiver inputs

All values are editable in
`simulation/scenarios/anchor_a3_contact_capture.json`.

| Input | Baseline |
|---|---:|
| Pocket / keeper depth | 50 / 15 mm |
| Throat half-height | 50 mm |
| Maximum entry orientation | ±20° |
| Replaceable bumper law | 80 kN/m; 120 N·s/m |
| Funnel law | 20 kN/m; 40 N·s/m |
| Funnel friction coefficient | 0.35 |
| Keeper closing delay | 2.0 ms |
| Keeper law | 200 kN/m; 180 N·s/m |
| Synthetic keeper capacity | 4.0 kN |
| Synthetic receiver impact boundary | 6.0 kN |
| A3 prescribed proof load | 2.594 kN |
| Stage 4B structural-anchor requirement | 22.2 kN, not demonstrated here |

These are Grade-D development values, not dimensions or ratings ready to send
to a fabricator. A real drawing would also need material, section thickness,
heat treatment, keeper pin and spring geometry, welds/fasteners, wall interface,
fatigue, corrosion, tolerances and independent proof data.

## Contact and keeper equations

Let `q` be head penetration into the receiver, `z` the vertical offset and
`theta` the head orientation.

The compressive normal contact force is:

```text
F_normal = max(0, k_normal q + c_normal q_dot)
```

The funnel requests a centering force, limited by the available contact
friction:

```text
F_requested = -k_t z - c_t z_dot
|F_tangential| <= friction_coefficient × F_normal
```

The keeper can close only after the head crosses its depth and only when the
initial vertical offset and orientation are inside the declared capture window.
When the rebounding head bears on the closed keeper:

```text
keeper extension = max(0, keeper_depth - q)
F_keeper = max(0, k_keeper extension - c_keeper q_dot)
```

Exceeding the receiver impact boundary or keeper capacity changes the state to
failure. It never silently clips the force and declares success.

The normal impulse ledger integrates contact, keeper and proof forces. Across
all cases, the change in projectile normal momentum agrees with that integrated
impulse within `3.1×10⁻¹⁴ kg·m/s`.

## Nominal event sequence

| Time after first contact | Event |
|---:|---|
| 0.00000 s | A2 impact and payout state received |
| 0.00162 s | Head crosses keeper depth |
| 0.00362 s | Positive keeper closes |
| 0.00363 s | Rebounding head loads keeper |
| 0.03825 s | Post-flight output rotation stops |
| 0.15819 s | Prescribed 2.594 kN proof hold completes |

The nominal impact has 34.51 J of normal kinetic energy. Peak normal contact is
1.924 kN. Under proof, bumper preload and proof force combine to produce a
2.734 kN keeper peak, below the synthetic 4.0 kN keeper boundary.

Passing this development case does not demonstrate the separate 22.2 kN
structural-anchor requirement inherited from Stage 4B.

## The important architecture correction: output rotation continues

At contact, the projectile stops but the open clutch output is still rotating at
approximately 3,940 rpm. Without a separate output-side stopping action, the
simulated mechanism is still at 2,072 rpm after 0.4 s and has discharged 3.739 m
of additional slack. It cannot be handed to rewinding as a stationary system.

The corrected nominal case applies an abstract 80 N equivalent output brake
5 ms after keeper closure:

- output stops at 0.03825 s;
- brake absorbs 14.47 J;
- 0.287 m of additional slack is still created;
- the stopped handoff contains 8.2499 m deployed tether and zero payout speed.

This is a functional requirement, not a selected component. A real solution
could be a properly rated output-disc/band brake or a different payout
architecture, but it must accept roughly the simulated speed and energy without
engaging the locked motor/gearbox clutch at thousands of rpm. Exact actuation,
wear, thermal capacity, timing and failure states belong in Integration Gate I1.

## Failure cases

| Case | Result | Why it fails |
|---|---|---|
| Flat wall, no receiver | `BOUNCED_OR_RELEASED` | Contact is not capture |
| 30 ms keeper delay | `BOUNCED_OR_RELEASED` | Head exits before keeper closes |
| 80 mm vertical offset | `BOUNCED_OR_RELEASED` | Outside the 50 mm half-throat |
| 35° head orientation | `BOUNCED_OR_RELEASED` | Outside the ±20° entry window |
| 1.8 kN weak keeper | `KEEPER_CAPACITY_EXCEEDED_RELEASED` | Prescribed proof exceeds the keeper model |
| 40 m/s normal impact | `RECEIVER_IMPACT_OVERLOAD` | Contact exceeds the 6 kN development boundary |
| No output brake | `CAPTURED_OUTPUT_STILL_MOVING` | Capture alone is not a valid rewind handoff |
| No proof load | `CAPTURED_UNPROVEN` | Keeper state alone is not proof |

## Verification

- Nominal event ordering is deterministic.
- No flat-wall or bad-geometry case becomes capture.
- Weak-keeper and receiver-overload cases remain failures.
- Normal impulse/momentum closes for every case.
- Halving the step changes peak contact by 2.00 N, peak keeper force by
  0.0042 N and added slack by 0.000031 m.
- All 119 repository tests pass.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a3.py --run-id candidate_engineered_receiver
python -m unittest discover -s simulation/tests -v
```

Complete histories, event logs, hashes and handoff states are under
`simulation/results/anchor_a3/candidate_engineered_receiver/`.

## Cheap and feasible interpretation

A known receiver with a replaceable bumper and a mechanically positive keeper
is simpler to model, manufacture and verify than claiming that one attachment
head works on arbitrary walls. The pocket, keeper and bumper are conventional
machined/laser-cut steel and elastomer component classes, but the current
simulation does not supply fabrication dimensions or certify them.

The output-side brake is the only new mechanism demanded by this stage. Before
buying it, I1 should screen brake torque, speed, 14.5 J event energy, cycle rate,
release/engage timing, mass, price and a detected state. If no inexpensive brake
meets those conditions, the payout path must be changed rather than hiding the
continued rotation.

## Approval gate and next step

Approve A3 only if these distinctions are clear:

- engineered receiver versus arbitrary wall;
- contact versus keeper closure versus proof;
- captured projectile versus stopped payout hardware;
- 2.594 kN development proof versus the still-undemonstrated 22.2 kN structural
  requirement.

After approval, Integration Gate I1 becomes mandatory. It will replace the
abstract A3 proof force with the actual Stage 4/5 clutch, brake, capstan,
controller and line state. It must start from the saved 8.2499 m deployed line,
0.287 m impact-created slack, stopped output and proved receiver state—without a
manual reset.
