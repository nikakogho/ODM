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

## Second checkpoint: tangent corrected, support flexibility is material

The finite-tangent/COM solve removes the 57.2 Nm error without a carrier
restraint. It moves only declared swivel-owned parts, retaining their mass.
The first corrected 25 mm input hung at **64.769 deg**, but the original
minimum-energy strap allocation had one slack branch. This failed input is
retained at `work/n11-light-tangent-v1`, checkpoint `d45d55a1`.

Rest lengths are design variables, so a separately declared 25 N minimum
design preload was imposed in the static wrench allocation. This does not
add a fictitious force or a strap controller: physical spring rest lengths
are calculated once. Actual spring forces then reproduce the 25--443 N
allocation and free-carrier/person equilibrium. Runtime input validation
also exposed a NumPy-scalar/native-float mismatch; it was corrected before
the successful runtime receipt, not treated as a physical failure.

`work/n11-light-tangent-v3` adds the shifted-guide/body/strap/tube clearance
checks. It has no nominal conflicts and passes the reduced static equations.
It still **freezes swivel yaw and replaces the routed rope by an equivalent
span**. This is not the moving guide/contact integration.

The linear beam calculation changes the design assessment substantially:

| Tube section | Added mass | Whole equipment | Nominal maximum displacement | 3x displacement | Nominal / 3x stress demand |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25 x 25 x 2 mm | 1.75 kg | 68.49 kg | 102.74 mm | 308.22 mm | 328 / 984 MPa |
| 40 x 40 x 3 mm | 4.07 kg | 70.82 kg | 16.41 mm | 49.22 mm | 85.2 / 255.7 MPa |
| 50 x 50 x 3 mm | 5.15 kg | 71.89 kg | 7.96 mm | 23.87 mm | 52.3 / 156.9 MPa |
| 50 x 50 x 4 mm | 6.69 kg | 73.43 kg | Not run | Not run | Fails fixed 25 N-preload wrench allocation |

These are demands for assumed uniform elastic material and perfectly rigid
joints, not allowables. Large-deflection thin-member results are a rejection
screen, not a credible linear prediction of final shape. The four clamps in
this **substructure calculation** represent old-frame interfaces: their full
force and moment demands are explicitly reported. They are never allowed as
world restraints in the free-body model. The old frame and attachments remain
unqualified.

The 40 mm candidate is merely the lightest of these four whose 3x member
deflection is below the nominal body projection margin. That comparison has
only **0.78 mm spare margin** and is not a deflected-clearance guarantee. Even
the 50 mm candidate must not be promoted just because its margin is larger.

A one-pass sensitivity test applies calculated eye displacement while holding
the nominal body pose and strap rest lengths fixed. **All eight straps become
slack in all three evaluated sections.** This is deliberately *not* a new
equilibrium or a prediction that the person falls. The body/frame/straps would
respond together. It demonstrates that separately solving a rigid harness and
then checking beam stress is inadequate here: the deflection is larger than
the designed elastic strap extension. The next calculation must couple them.
Long rigid-frame mission testing would obscure this issue rather than fix it.

Evidence: `work/n11-light-sections-v1`, `work/n11-light-arm-beam-v1`,
`work/n11-arm-strap-sensitivity-v1`. The static 40 mm geometry is shown in
`work/n11-light-figure-v1/tilted-suspension.png`, rotated into world gravity
coordinates. Its actual inclination is about 65.2 deg. It is not a trajectory.

`work/n11-light-regression-v2` records 31 selected tests, including independent
LP/KKT controls, geometry covariance and deliberate failures, actual preload
realization, beam linearity/resultant checks, zero-deflection recovery and the
one-pass slack counterexample. It is not a full-suite or hardware receipt.

## Next computer-side gates (same N11, not new programme milestones)

1. **N11-S1: coupled static suspension.** Solve support deflection, strap
   extension, body pose and guide tangent together. Retain the one-pass
   counterexample as a regression. Compare braced load paths against the
   heavier cantilevers, using the same mass ownership and clearance gates.
2. **N11-S2: interfaces and local motion.** Specify actual root load paths and
   provisional joint stiffness, sensitivity bounds and contact geometry.
   Then run bounded free disturbances, tight comparisons and saved-state
   replay. A rigid-frame result alone cannot admit the flexible assembly.
3. **N11-S3: continuous free-body mission.** Join a passing suspension to the
   actual launch/retrieve/stop/hold sequence, retaining the prior supported
   result and free-body rejection as separate controls.
4. Complete the existing N09/N10 physical joins: moving guide/contact and cable,
   air ownership and finite clutch engagement. Do not renumber these as N12;
   N12 remains measured-signal control and fault response in the master roadmap.

Mass, 65-degree posture, harness fit, unquoted/custom joints and the equipment
budget remain design problems. There is no selected cheap/light wearable.

Nothing here yet requires a physical action from the user.
