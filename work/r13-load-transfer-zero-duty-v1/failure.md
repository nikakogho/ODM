# Preliminary zero-duty transfer diagnostic: fails disconnect gate

`load_transfer_reference.run()` with mesh stiffness 100000 N m/rad,
16:1 ratio and the preloaded 160 kg reference engaged a 150 N m brake,
kept the clutch connected, then commanded active zero duty.

At 0.501 s, current was 0.0545401 A, motor speed 1.35565 rad/s and
transmitted gear torque -12.4979 N m. The simultaneous limits were
1 A, 1 rad/s and 1 N m, so the clutch correctly remained connected.
Payout was zero, and maximum sampled energy error was 6.99e-10 J.

The diagnostic printed its trace but did not save a complete-state artifact.
This is retained as preliminary failed-policy evidence, not a source-bound
campaign pass. The next policy must actively unload/damp the motor, not assume
small current alone proves small stored gear energy. Future campaign runs must
save their complete result before printing summaries.
