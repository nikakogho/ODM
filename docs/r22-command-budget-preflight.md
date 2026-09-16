# R22 lifecycle command-budget preflight

The preserved physical checkpoint contract permits at most 10,000 commands.
The lifecycle configuration previously admitted two 0.5–0.8 s motion phases
at 0.1 ms, already requiring at least 10,000–16,000 motion commands before
handover and startup. Such a run could spend hours before a predictable
serialization refusal.

The configuration check now rejects a necessary lower bound above capacity:
`cycles * (ceil(duration / dt) + 2) > 10000`. The two additional commands are
only the minimum one command each for handover and startup. This check does
not predict their eventual adaptive durations or guarantee that arbitrarily
small phase-step scales fit. Existing runtime history bounds remain active.

Two focused tests pass: all four impossible two-cycle/fine-grid durations
are refused before calling the physics runner, while the previously verified
two-cycle 0.2 ms configuration and supported one-cycle configurations remain
accepted by this preflight. This is not a fresh full lifecycle replay and does
not extend its physical qualification.

Changing the source intentionally changes new checkpoint source identity;
historical source-bound sessions are not silently upgraded.
