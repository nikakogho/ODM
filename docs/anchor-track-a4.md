# Anchor Track A4 — dual hand commands, interlocks and deployment faults

## Decision awaiting approval

The A4 development model passes all 12 declared checks. It places two
independent launch channels around the approved A2/A3 deployment timing and
allows the approved I1 rewinding physics to start only after both channels have
produced a qualified, stationary, length-continuous handoff.

The most important result is negative: a launch command, an early rewind
command, one successful side, or one apparently closed capture switch is never
enough to start a winch motor. Before the valid rewind event the simulated phase
current is exactly 0 A in every case.

This remains a development simulation. It does not validate a real radio,
launcher, receiver, sensor, wall, recovery procedure or human use.

## What A4 adds

There are three distinct layers:

```text
hand commands                  channel supervisors                rewinding

master enable ───────┐         left: safe → arm → launch ───┐
left trigger ────────┼───────>                              ├──> both valid?
right trigger ───────┤         right: safe → arm → launch ──┘       │
rewind command ──────┘                                             └──> I1
heartbeat ─────────────────> common fault and permission checks
```

The left and right launch channels can succeed or fail independently. The
rewind supervisor is a third authority: it observes both channel results, but
cannot make a failed channel valid.

The approved A2 flight duration and A3 capture/output-stop duration are replayed
as deterministic events in A4. Once rewinding is authorized, A4 runs the actual
approved I1 dynamic model and imports its height, tension, current and battery
state. A4 therefore tests sequencing and handoff logic; it is not a second copy
of the A1–A3 mechanical equations.

## Explicit state sequence

Each side uses this state path for a successful shot:

```text
SAFE
  └─ master conditions held 0.500 s → ARMED
       └─ local trigger held 0.100 s → TRIGGER_VALIDATING
            └─ authorization + 0.050 s actuator delay → FREE_FLIGHT
                 └─ target contact → CAPTURE_PROCESSING
                      └─ keeper/capture valid + output stopped
                           → READY_FOR_RETRACTION
```

A failed launched shot goes through `OUTPUT_BRAKING` and then
`RECOVERY_REQUIRED`. A misfire with no detected muzzle exit becomes
`MISFIRE_LATCHED`. Neither state is cleared by another radio command.

The shared path is:

```text
both READY_FOR_RETRACTION
  + both qualified
  + both outputs stopped
  + both paid lengths equal the A3 handoff lengths
  + heartbeat valid
  + master enable present
  + rewind command held 0.200 s
      → run I1 without resetting cable or body state
```

## Interlocks represented

The input file records the intended functional conditions explicitly:

| Action | Required conditions |
|---|---|
| Arm | master enable; live heartbeat; both triggers released; both launchers loaded; both lines staged; both drive clutches open; both drive brakes applied |
| Launch one side | that channel armed; deliberate trigger hold; output catch brake released; drive clutch open; drive brake applied; line staged |
| Rewind | both receivers qualified; both outputs stopped; continuous paid lengths; both keeper states valid; live heartbeat; deliberate rewind hold |
| Reset failed side | master removed; trigger released; output stopped; physical inspection acknowledged; projectile reloaded; line restowed and length verified |

In this stage the scenario asserts most of the physical conditions rather than
simulating individual switches. A5 must turn them into explicit sensor states,
disagreement logic and 3D mechanism state. A single software boolean is not
credited as proof of a physical condition.

The owned VX1 can remain a human command source in a later hardware study, but
A4 does not select it as the only safety authority. The cheap, buildable
interpretation is a small supervisory controller receiving separate left,
right, enable and rewind intents, plus simple independent state sensing at each
launcher/output. No final electronics purchase is selected here.

## Nominal event sequence

| Absolute time | Event | Interpretation |
|---:|---|---|
| 0.000 s | master arm requested | both triggers initially released |
| 0.500 s | system armed | stable-arm interval completed |
| 0.800–0.900 s | left trigger validation | local deliberate hold |
| 0.950 s | left muzzle exit | left flight begins |
| 1.100–1.200 s | right trigger validation | independent right command |
| 1.250 s | right muzzle exit | right flight begins |
| 1.595 s | left target contact | A2 timing reached |
| 1.750 s | left qualified and stopped | A3 event duration completed |
| 1.895 s | right target contact | right side follows 0.300 s later |
| 2.050 s | right qualified and stopped | both sides now eligible |
| 2.200–2.400 s | rewind validation | deliberate hold and recheck |
| 2.400 s | I1 starts | exact two-side A3 handoff loaded |
| 5.640 s | slack removed | inherited 0.213698 m free slack is gone |
| 6.138 s | payload liftoff | I1 vertical dynamics |
| 9.285 s | mechanical hold | final height 0.4973 m |

The 0.300 s separation between left and right triggers is a test input, not a
required operating technique.

## Fault results

| Case | Result | Why rewinding is or is not permitted |
|---|---|---|
| Trigger already held while arming | `ARM_BLOCKED` | release-before-arm condition fails |
| Left misfire; physical reset; retry succeeds | `I1_HOLD` after second left attempt | reset removes master enable and confirms physical restow; the already-qualified right side remains qualified |
| Partial left launch | `RECOVERY_REQUIRED` | software reset is refused without physical recovery |
| Left tether snag | `RECOVERY_REQUIRED` | stopped output does not imply a qualified receiver |
| Premature left contact | `RECOVERY_REQUIRED` | unexpected contact is treated as failed deployment |
| Left contact without capture | `RECOVERY_REQUIRED` | contact is not keeper qualification |
| Rewind requested during flight | first request denied; later valid request reaches `I1_HOLD` | permission is evaluated from physical state, not from command arrival alone |
| Left capture switch stuck true | `RECOVERY_REQUIRED` | sensor disagreement is not accepted as capture |
| Heartbeat lost during arming | `FAULT_LATCHED` | neither channel reaches physical launch |

The misfire-retry case starts I1 at 5.300 s. It demonstrates a useful rule: a
reset is scoped to the failed left channel and does not erase valid evidence
from the right channel. A launched partial shot is different; it needs an
explicit recovery procedure before another attempt can be represented.

## Numerical results

For both the nominal and the successful retry case, the inherited I1 result is:

| Quantity | Result | Development boundary |
|---|---:|---:|
| Final vertical displacement | 0.4973 m | 0.500 ± 0.005 m |
| Peak tension per side | 2.555 kN | 2.800 kN soft / 3.500 kN maximum |
| Peak phase current per motor | 78.57 A | 100 A |
| Peak shared-pack current | 57.09 A | 90 A |
| Drive current before valid rewind | 0.00 A | must be 0 A |

These values are unchanged from I1 because A4 changes permissions and timing,
not the accepted retraction mechanics. Halving the 5 ms controller step changes
rewind start, final height and peak tension by exactly zero at the recorded
precision.

## What the model deliberately does not claim

- The hand-controller protocol, enclosure, ergonomics and electrical schematic
  are not modeled.
- Independent left/right continuous A1–A3 mechanics are represented by approved
  event durations and outcome classes, not two simultaneous projectile solves.
- Human reaction-time distributions, accidental-command probability,
  interference and cybersecurity are not modeled.
- Launcher pose, body rotation, recoil moments, harness routing and off-axis
  attachment are absent.
- A failed line is not assumed safe to approach; A4 only requires a physical
  recovery acknowledgement.
- All controller timings and sensors are Grade-D provisional values.
- The synthetic receiver qualification remains separate from the unresolved
  22.2 kN structural-anchor requirement.

## Verification

- all 12 A4 acceptance checks pass;
- all 10 named normal/fault cases have deterministic event histories;
- all 146 repository tests pass;
- 2.5 ms and 5 ms controller runs agree on the accepted outputs;
- each run records scenario, A2, A3, I1 and model hashes.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a4.py --run-id candidate_dual_command_interlocks
python -m unittest discover -s simulation/tests -v
```

Results are under
`simulation/results/anchor_a4/candidate_dual_command_interlocks/`.

## Approval gate and next step

Approve A4 only if these distinctions are clear:

- a hand command is a request, not direct authority to energize an actuator;
- left capture and right capture are independent facts;
- contact, capture, stopped output and length continuity are separate facts;
- a recoverable misfire reset is not the same as recovery from a launched or
  snagged projectile;
- launch and rewind remain mutually exclusive;
- A4 verifies sequencing but not a real remote or physical sensor design.

After approval, Stage 7 returns to the retraction track and replaces the 2D
point mass with an articulated 2D body plus provisional harness attachment and
load path. That is the next necessary step toward the final 3D model: it lets us
see body pitch, strap loading and left/right imbalance before A5 adds the full
3D launcher and projectile geometry.
