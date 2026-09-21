# Explicit load-dependent gearbox loss candidate

The verified current/gear model already contains electrical resistance,
viscous drag and mesh damping. Those terms do not constitute a calibrated
gearbox efficiency map. In particular, elastic mesh damping does not by itself
produce a load-proportional steady-running loss at synchronous gear rates.

`gear_load_loss.py` provides a separate, explicitly assumed passive screening
law: output loss torque approaches a chosen fraction of mesh-torque magnitude
at substantial output speed and smoothly falls to zero near rest. Torque
opposes relative output-shaft motion in both directions, and its exact lost
mechanical power enters the existing gear-output heat ledger. Housing reaction
uses the full rotating mass matrix, not a scalar kick to the shaft alone.

The default fraction 0.06 and smoothing speed 0.01 rad/s are **assumptions**,
not measured performance, a purchased gearbox rating or proof of constant
94% efficiency in every operating quadrant. The law adds no static holding
ability and no temperature, wear, backlash or lubricant model.

It is deliberately a **free-port force operator**. Supplying an already
selected clutch/brake phase is rejected: losses must enter before the existing
Coulomb selector or exact-lock reaction calculation, or load reactions would
be wrong. This operator has not been enabled in the earlier lifecycle results.

Four tests pass: zero-loss exact derivative recovery; positive heat and correct
full-matrix/housing reaction for both motion directions; correct heat ownership
including appended person/receiver states; and invalid parameter/phase
rejection. A fresh trajectory/parameter screen is still required before any
claim about its effect on current, stopping or usable torque.
