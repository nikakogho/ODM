# N11 lightweight tilted-suspension comparison

Simulation only. This is not a build recommendation, harness approval or a
replacement for the existing N-programme gates.

## First checkpoint: balance is possible, the equivalent outlet is insufficient

The 76.61 kg overhead-cage option remains rejected as a final design. Retain
the bought motor and all existing equipment while exploring explicit person
placement and small outboard supports:

- Upper-frame eyes: 96/96 candidates failed the nonnegative strap wrench solve.
- Lower eyes with same-face straps: 288/288 failed that solve. Independent
  linear programming confirms the representative rejection; it is not merely
  the existing active-set implementation refusing a valid solution.
- Crossed straps with vertical staggering: 12/81 pass the declared nominal
  screens. Zero-stagger controls retain the intersecting-path failures.

The lightest passing sampled candidate has four 25 x 25 x 2 mm assumed
aluminium arms and four drops, plus 0.10 kg of unquoted eye/fastener allocation.
It adds **1.74678 kg**, giving **68.48978 kg equipment**. This is still far above
the provisional 40 kg goal; low added mass does not make the whole package light.
The person and their existing 2 kg harness shift 80 mm right and 100 mm aft.
Eyes are 1 m apart at assembly height -0.15 m. Body front/back strap anchors
are vertically staggered by +/-100 mm. The whole assembly hangs **61.825 deg
from upright**, not in an upright walking posture.

All eight straps carry positive load (about 8--385 N); the runtime confirms
free person/carrier static balance with only the world anchor and ideal brake
held. Brake demand is 91.5955 Nm. Two finite-difference local modal checks have
no resolved negative mode; this does not establish damping/global stability.
Body/strap/tube screens use box/capsule proxies with explicit interface
exclusions. The 30 mm body-margin and 1000 N branch limits are design screens,
not anatomical or material ratings. The allocated eyes and joints are not
complete parts.

The actual inventoried swivel was reconstructed at the same payout and cable
direction. Its tangent exit, not guide centre, is where the outgoing force
acts. Geometry gives yaw 0.92520 rad, wrap 0.86991 rad and no sampled arc/span
or guide-housing conflict. But shifting the swivel mass and using that actual
exit leaves **57.2007 Nm external torque**. Therefore the simple candidate's
equilibrium is **not** an equilibrium of the finite-guide assembly. No long
mission is credited or started on that false assumption.

Evidence: `work/n11-light-suspension-v1`, `-v2`, `-v3`; selected input under
`-v3/selected`; `work/n11-light-suspension-modes-v1`; `work/n11-light-route-v1`.
The 18 selected geometry/inventory/suspension tests pass. They include an
independent LP, a direct KKT balance, failed crossing controls and the retained
finite-guide moment counterexample, not a full repository regression.

## Next computer-side gates

1. Solve finite-guide tangent direction, swivel mass position and whole-package
   COM together, then retension the same straps and recheck all geometry.
2. Check the added support members and report actual loads into the old frame;
   do not treat clamped-root beam reactions as a qualification of that frame.
3. Only after those checks, run bounded free-disturbance comparisons with
   explicit frozen-guide/equivalent-cable limitations.
4. Join moving guide/contact, air ownership and finite clutch engagement into
   the continuous mission. The cheap/light package decision is still open.

Nothing here yet requires a physical action from the user.
