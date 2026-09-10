# Runtime contracts and failed capture refinement

## Negative result that changes the next step

The 32-cell air-on capture-arrest run
`work/r17-air-capture-32-v1/failure.json` fails the unchanged half-diameter
contact domain at **0.271690804 s**, after capture at **0.239907488 s**.
Deployed length was about 3.377 m at the last saved frame, although the
receiver plane is only 3 m from the carrier's initial origin. Post-capture
drum arrest does not yet provide a mesh-robust transfer. The earlier coarse
short results cannot qualify it.

The 16-cell, 8 s air-on attempt hit the existing ten-minute computation cap;
its partial state and frames are retained in
`work/r17-air-capture-long-v2/failure.json`. It has no completion/pass claim.
The original midpoint-air attempt was separately aborted for a demonstrated
zero-drag alternating-node mode. These are three different failure reasons.

The timed-out run reached 6.309079 s after 586,000 steps. Its last saved
hook-end tension was 98.803 N and payout speed -0.000516 m/s; cumulative air
heat was 0.522 J. These partial observations do not override the failed mesh
check or establish sustained hold.

## Next bounded design candidate

An optional pre-contact governor sets a payout-speed ceiling from remaining
travel: sqrt(terminal_speed^2 + 2 * deceleration * remaining_distance).
Excess payout speed requests a bounded independent drum brake torque. The
clutch remains open during flight. The initial candidate uses 0.5 m/s terminal
speed, 30 m/s2 deceleration, 200 N per m/s speed gain and a 10 Nm brake cap.
It does not impose projectile velocity or teleport the cable.

These are provisional controller settings. Remaining distance is an explicit
observation, not guaranteed sensing capability. The runner accepts a distance
error for robustness checks. Timing, unknown target position and imperfect
capture must ultimately be included. A successful ideal-distance case would
not qualify that sensing architecture or close R23.

## Restart and parameter contract

`work/material_runtime/contract.py` serializes every field of the environment,
material/drive model and controller, plus the complete mechanical/electrical
state, all heat/work ledgers, capture point/time, miss latch, brake release,
quiet timer and hold latch. Unknown or missing fields are rejected rather than
filled by defaults. The JSON envelope binds source and content hashes.
Hashes guard accidental mismatch, not adversarial authentication.

Provenance is currently a required whole-fixture declaration. This is **not**
yet R30's per-input units, uncertainty and measured/published provenance audit.
The model is still a translating supported fixture, not a harness/body model.

Tests cover exact physical continuation, missing dimensions, source/content
changes, invalid capture metadata, duplicate/nonfinite JSON, and a nonempty
source inventory. An initially incorrect source-root calculation was found
before checkpointing and fixed; the self-inventory assertion now prevents an
empty manifest from silently passing.

The source-frozen combined experimental suite passes **76/76 tests**, zero
failures/errors/skips, in `work/r14-runtime-contract-tests-v1`. This is enabling
component evidence, separate from the 1,408-test production regression and
from the still-unpassed continuous scenario gates.

The extracted controller also fixes capture-at-time-zero handling. Its quiet
test now uses the full hook velocity norm and cannot accrue a quiet timer
while still arresting the launch drum. These are stricter/clearer semantics,
not relaxed acceptance. The plotting frame now takes node positions, tension,
payout and scalar coordinates from the same post-step state. Applied commands
are explicitly the commands for the just-completed step.

## Pre-contact governor: short mesh check passed

`work/r14-approach-governor-{16,32}-v1` both complete 0.6 s without a contact
domain violation. The 16/32-cell results differ by 0.0000005995 s in capture
time, 0.0000003120 m in payout, 0.00003838 m in hook position, and 0.5463 N in
endpoint tension. Maximum energy discrepancies are 6.15e-7 and 2.08e-7 J.
The frozen-limit comparison is retained in
`work/r14-approach-governor-comparison-v1/mesh-short.json`.

At 0.6 s the arrest brake has not yet released, so these are **not retrieval
or hold passes**. The 16-cell continuation reaches 2 s with no domain exit and
incremental energy discrepancy below 5.5e-8 J, but has not yet met the quiet
hold gate. No physical ledger was reset at the continuation boundary.

`scripts/resume_material_fixture.py` loads the exact source-bound checkpoint.
Its energy reference is explicitly incremental, while every physical heat,
work and electrical store is carried forward. `scripts/test_material_restart.py`
separately passes serialized restart checks both before and after capture and
aperture-miss events; these are stronger than copying an in-memory dataclass.

## Still open after this substep

Pre-contact governor results, time/mesh and distance-error checks; general
spatial gravity/target geometry; finite receiver/keeper and mount behavior;
rotating/articulated body and harness coupling; complete useful duty and
fault campaigns. Software work remains; missing real measurements are not
being presented as the reason to stop implementation.

## Investigation budget review and next priority

The cumulative capture/contact/control investigation has exceeded the default
30-minute investigation budget across retained cases and repairs. Review:
pre-contact speed control now removes the identified overrun in both tested
meshes, and the short timestep comparison also passes. Continuing the bounded
hold/time/mesh and negative-brake checks has direct decision value. Reopening
the failed general hard-contact solver or doing indefinite drag tuning does
not. Finish these bounded checks, checkpoint, then prioritize the stiffness
and rotational/body integration gaps in r14-stiffness-and-full-duty-boundary.md.
No numerical/physical acceptance limit is changed by this cost review.

The new protocol wrapper preserves absolute electrical-isolation and weak-brake
fault schedules across restarts. A NumPy scalar output-type failure was caught
by the physical restart test; two in-flight continuations were intentionally
aborted and retained, the native-float boundary was repaired, and the affected
cases were restarted. Nine protocol/comparison/serialized-event tests now pass.
Two actual CLI continuations (r14-isolation-protocol-resume-v2/v3) retain the
4.1 s isolation schedule automatically, and hold payout at exactly zero speed.

The weak-brake counterexample (r14-weak-brake-counterexample-v1) completes with
an expected loss of load: following isolation and a 0.1 Nm brake cap at 4.1 s,
the every-step post-hold tension range reaches 3.136 N and payout speed reaches
0.305782 m/s. Energy discrepancy remains below 1.6e-8 J. This is a successful
negative test, **not** acceptable system behavior or permission to omit a
backup load path.

## Continuous bounded fixture checkpoint

All three nominal lineages reach 4 s through saved, non-reset continuations:

| Lineage | Hold time | Post-brake tension range, every integration step |
|---|---:|---:|
| 16 cells | 2.157379716 s | Earlier runner: saved-frame evidence only |
| 32 cells | 2.151664694 s | 99.3083–100.2134 N |
| 16 cells, half timestep/CFL | 2.157183581 s | 99.3206–100.2991 N |

Both refined runs have exactly zero payout speed after the hold brake ramp.
The 16/32-cell final hook-position difference is 0.00912 mm and final tension
difference 0.03581 N. Short capture, transfer and hold comparisons retain the
original 0.05 J / 2 mm / 2 N / 0.1 ms applicable limits. See all four comparison
files under work/r14-approach-governor-comparison-v1 (and the transfer check).

This verifies a continuous **bounded 100 N, EA=6000 N supported fixture** and
its tested numerical refinements. It does not close R14/R15 for the actual
projectile/keeper, the 120 kg person, full travel, realistic stiff-cable duty,
rotating body, harness, or imperfect approach-distance observations. The next
work is the stiffness/rotational coupling, not relabeling this fixture as the
complete machine.
