# Rotating held-command restart

Status: the corrected fresh v2 campaign passes all six gates and three tests,
with unchanged sources. Both pre-arrest and post-arrest cuts have exact next
checkpoint equality locally and in fresh interpreters. Expected/actual SHA-256
digests and complete next checkpoints are retained in
`work/r13-ale-port-restart-v2`; original energy and one-event history survive.

The first campaign
`work/r13-ale-port-restart-v1` fails its fresh-process comparison because the
runner compares decoded JSON lists to in-memory tuples. That comparison is not
a numerical verdict. The source-frozen failure is retained. V2 compares
canonical representations and retains endpoint digests; a regression test
distinguishes tuple/list representation from genuine numerical corruption.

The contract owns the complete rotating/cable/electrical state, held command,
solver policy, original energy reference, physical heats, numerical defect,
projection work and event/mode history. It rejects duplicate JSON keys,
source/runtime/backend drift, inconsistent rotor inertias, malformed events,
changed held commands and unsupported solver settings. It is not an upgrade
path for the earlier translating or compiled-inventory snapshots.

This contract does not yet represent scheduled command changes, controller or
sensor memory, BMS decisions or arbitrary body/guide/attachment scenes.
