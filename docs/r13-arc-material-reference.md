# R13.d — nonuniform material strain around the guide

This is an arc representation and kinematics checkpoint. It is **not** a
solved friction/holding campaign or the R13 supported-runtime seal.

A uniform-strain circular arc has only one tension value. That cannot express
a loaded capstan's tension difference around the wrap. Adding a torque limit
to that representation would not, by itself, resolve the missing strain field.

The reference now supports monotone Bernstein material maps of degrees
1, 2, 4 and 8 around the same physical arc. Degree one recovers the previous
linear material map. Higher degrees add internal material coordinates, not
extra rope inventory. Material derivatives remain continuous into the feed
and active spans, whose boundary tangents adapt to the local arc stretch.

The mass and elastic/gravitational energy integrals use that same map. Tests
check that refining a linear map preserves energy, momentum and the material
velocity field, rather than inventing new moving mass. Nonuniform cases check
both interfaces, fixed-material-label Jacobians, constraint acceleration and
instantaneous power. Taut/slack portions of the nonuniform arc are integrated
separately, with independently checked first derivatives.

Published ALE cable/pulley work likewise treats material coordinates as
physical generalized coordinates and can express friction through generalized
forces. That supports the modeling route, not a claim that this implementation
has been validated by that paper. [Peng, Wei and Zhou, 2017](https://pubs-en.cstam.org.cn/article/doi/10.1007/s10483-017-2284-8).

## Representation benchmark

The benchmark prescribes the analytic field `T(u) = 10 exp(0.3 * 3.14 * u)` N
with EA 100 N and a 0.1 m arc, integrates the corresponding material map, then
approximates it at increasing degree. Maximum tension representation errors
are 9.207, 1.026, 0.003775 and 2.25e-7 N for degrees 1, 2, 4 and 8. All three
declared representation gates pass. This is a deliberately soft mathematical
benchmark, not measured rope data or a solved dynamic capstan experiment.

![Arc representation refinement](../simulation/results/r13d-arc/arc-representation.png)

Evidence: `simulation/results/r13d-arc/summary.json` and `verification/`.
Thirty-nine focused dependency tests pass, with unchanged source manifests.
Static friction, elastic creep, pressure-dependent traction, loaded holding
and drive coupling still need their own evolution and convergence tests.
