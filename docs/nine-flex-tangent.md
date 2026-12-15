# Do small disturbances meet a restoring force during the hold?

**Yes, locally in all 12 static comparisons.** At the 12 second suspended pose, small changes in each combination of the nine modeled coordinates meet a restoring response. Relative forward tilt between the torso and lower body is the weakest direction under the scaling below. The tall, heavier drawing has the smaller margin. Height and wearer mass change together here, so we cannot separate their effects.

| Control | Smallest scaled curvature | Joint x stiffness with the other eight coordinates free |
|---|---:|---:|
| Short, 60 kg | 187.20 | 187.65 N m/rad |
| Tall, 120 kg | 106.90 | 107.49 N m/rad |

Both integration steps and all three assumed side biases give the same rounded values. The right column asks how much extra generalized torque opposes a small change in the x component of the joint rotation vector while the other eight forces and moments rebalance. It includes gravity and movement of the whole body. This comparison keeps the line lengths fixed and uses the [articulated hold](nine-flex-hold.md) with its original spring law.

## What was differentiated

The coordinate rates consist of eye midpoint velocity, three lower orientation rates and three rates of change of the joint rotation vector. World moments do work against angular velocities. We convert the orientation rates using the moving axes of the pitch, yaw and roll sequence. For the upper joint, the left Jacobian of its rotation vector followed by the lower body's orientation gives the relative angular velocity in world axes. Call this full rate map B.

For the nine equilibrium residuals R, virtual work uses generalized force BᵀR. We calculate K = −d(BᵀR)/dq by recomputing both factors on either side of each coordinate. The [results](../project/nine-flex-tangent.json) retain every raw matrix, including its antisymmetric component. The symmetric part controls the quadratic work along each perturbation. Only the raw matrix is used for the relaxed joint comparison, calculated as the reciprocal of the corresponding diagonal of its inverse.

Translations use 1 m as the reference distance and angles use 1 rad as the reference rotation. The left column is curvature in joules per squared unit of this scaled perturbation. A different scaling can change the size and ranking of the curvatures. Positive definiteness is preserved under an invertible change of scale at equilibrium.

## How we checked it

- We evaluated centered differences at 0.000020, 0.000005 and 0.00000125 scaled units. The largest difference from the finest matrix in spectral norm was below 0.001. The antisymmetric part and reflection discrepancies were each below 0.001 too.
- We compared the weakest direction with the change in elastic and gravitational potential energy at perturbations of 0.0002 and 0.0001. The curvatures agreed within 0.001. Forces opposed both signs of displacement.
- Every evaluated probe kept both lines taut and all four wall points loaded below their caps. The weakest measured model wall force exceeded 27 N. Both joint and pressure center limits retained positive margins.

These are numerical checks near a suspended pose. They do not test a loss of wall contact, a moving drive, a landing, controller behavior or damping. The side bias is a first moment without a corresponding verified inertia distribution. Oscillation frequencies, time stability and human suitability remain unknown.

Run `python -B -m unittest scripts.test_nine_flex_tangent` for the [independent checks](../scripts/test_nine_flex_tangent.py). The [calculation](../scripts/nine_flex_tangent.py) reads the published hold result without a new motion simulation. Calling `report()` returns a fresh comparison in memory.
