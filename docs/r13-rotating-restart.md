# Rotating held-command restart

Status: contract tests and same-process continuation pass. The first campaign
`work/r13-ale-port-restart-v1` fails its fresh-process comparison because the
runner compares decoded JSON lists to in-memory tuples. That comparison is not
a numerical verdict. The source-frozen failure is retained; a corrected fresh
campaign must compare canonical representations and retain endpoint digests.

The contract owns the complete rotating/cable/electrical state, held command,
solver policy, original energy reference, physical heats, numerical defect,
projection work and event/mode history. It rejects duplicate JSON keys,
source/runtime/backend drift, inconsistent rotor inertias, malformed events,
changed held commands and unsupported solver settings. It is not an upgrade
path for the earlier translating or compiled-inventory snapshots.

This contract does not yet represent scheduled command changes, controller or
sensor memory, BMS decisions or arbitrary body/guide/attachment scenes.
