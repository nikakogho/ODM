# N09.8a — finite inventory end-stop and reversal

This component case reuses N06's existing compliant end-stop force, potential
and passive heat in the N04 owned RHS and N05 event-aware interval solver.
It does not introduce another cable solver or a prescribed motion reversal.

The straight 20 m cable begins with 19.74 m deployed and 2 m/s material/endpoint
speed, with a 0.25 m stop buffer, 100,000 N/m stop stiffness and 100 N s/m
damping. Cable EA is 250,000 N and strain viscosity 20 N s, both provisional.
The carrier/person are fixed, straps removed, gravity and guide drag zero.
No launcher, receiver or routed guide is active. These explicit boundaries
make this an isolated transition test, not a wearable-machine demonstration.

All four 0.1 s cases complete: 8/16/32 elements at tolerance 1e-6 and a
16-element 1e-7 / halved-maximum-step run. They retain source identity.
Payout reaches the stop near 0.00500049 s, reverses near 0.0153298 s, and
continues without reaching the inventory guard. Peak stop force is about
1,228.6 N and compression 12.1604 mm. This does not select a real end stop or
establish its strength/heat/lifetime rating.

| Comparison | Endpoint speed difference | Stop-force history difference | Reversal-time difference |
|---|---:|---:|---:|
| 8/16 spatial | 0.0004764 m/s | 0.02602 N | 3.037e-7 s |
| 16/32 spatial | 0.0001192 m/s | 0.005595 N | 7.826e-8 s |
| 16-element time | 1.279e-6 m/s | 0.0001541 N | 3.212e-10 s |

All declared endpoint, compression, peak-force and event checks pass. Maximum
energy errors range from 7.508e-7 to 7.157e-6 J against 1.1123e-4 J. The
8/16/32 and refined-16 wall times are 66.82/76.82/38.68/19.58 s; differing cold
compilation and concurrent host work prevent interpreting these as speedups.

Two fixture/port tests check passive work in both travel directions and no
hidden support work. Three comparison tests check time/source/physics mismatch
rejection and deliberately wrong force/event histories. Receipts:
`work/n09-capacity-regression-v1`, `work/n09-capacity-compare-regression-v1`,
`work/n09-capacity8-v1`, and `work/n09-capacity-qualification-v2`.

Reproduce with `python -m work.n09_capacity_driver_v1` followed by
`python -m work.n09_capacity_driver_v2`, using fresh output destinations.
The comparison is `scripts/n09_capacity_compare.py`; it does not close old
internal cable-node gates, routed reversal, brake engagement, or continuous
launch-to-retrieval qualification. Those remain N09 obligations.
