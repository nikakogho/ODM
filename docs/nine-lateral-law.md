# Does a sideways shift alone balance the pack?

**No, for this suspended hold with equal lengths frozen.** At 12 seconds the [earlier calculation](nine-lateral-split.md) allowed the two line forces to change independently. Restoring the modeled elasticity reverses the sign of the force difference needed to balance the drawing's assumed +65.8 kg mm bias.

| Control | Required shift | Required right minus left vertical force | Calculated difference |
|---|---:|---:|---:|
| Short, 60 kg | +0.325 mm | +1.247 N | −25.354 N |
| Tall, 120 kg | +0.192 mm | +1.247 N | −16.703 N |

Both time steps agree at the precision shown. Reflecting the bias reverses all three signs. Centering it gives zero difference. These are modeled reactions at a hypothetical position, with no movement predicted.

## Why the sign is decisive

Let p be the common paid length, h the upward gap, z the depth gap, g the outward lateral gap and d the common shift to the right. Right and left spans are √(h² + z² + (g ∓ d)²). At zero speed the [series spring](../simulation/src/odm_sim/stage12a2_energy_ports.py) has stiffness k = 1 / (p/EA + 1/K). For span L its upward force is

**V(L) = k h max(0, 1 − p/L).**

This includes the vertical fraction h/L. The derivative on a taut line is k h p/L² > 0. Moving right shortens the right span compared with the left and decreases the right vertical force. Balance needs the opposite sign. Even if one side went slack, the force law remains nondecreasing. This argument holds for any common positive height and depth compatible with the assumed geometry.

## What is estimated

We took p from the first return record in each of four hash-checked archives. With speed set to zero we inferred the centered span from measured model pull T as p + T/k and depth as span times wall reaction divided by 2T. Geometry gives the remaining height. The reconstructed total upward force differs from weight by at most 0.008 N. This residual is a consistency check. The exact endpoint coordinates and damping at that instant were not reconstructed.

The comparison assumes a rigid sideways translation, unchanged orientation, and the frictionless wall from the earlier study. Roll could change both eye heights. Wall load redistribution, any coupled motion and the return to the floor remain unresolved. This screen cannot establish dynamic balance or physical fit.

[Results](../project/nine-lateral-law.json) · [Calculation](../scripts/nine_lateral_law.py) · [Offline tests](../scripts/test_nine_lateral_law.py)
