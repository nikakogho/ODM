# Which upper inertia belongs with the sideways balance test?

**Carry two assumptions into the spatial comparison.** The earlier planar record fixes the pitch term but cannot tell whether the other two rotations are coupled. The nine drawn masses imply an upper yz inertia entry of −0.2164 kg m² on the short drawing and −0.2774 on the tall one if the remaining intrinsic inertia is diagonal. The earlier zero yz entry is also mathematically possible.

[Paired tensors](../project/nine-upper-tensor.json) · [Calculation](../scripts/nine_upper_tensor.py) · [Independent checks](../scripts/test_nine_upper_tensor.py) · [Lower segment](nine-region-tensor.md)

## Same mass, different lateral assumptions

The [original returns](nine-region-motion.md) have upper masses of 47.009 and 74.015 kg including the wearer's upper segment. We keep the upper mass, height, depth and pitch inertia fixed. The [two electronics allowances](nine-bias-bounds.md) sit at the same height and depth in the drawing. Varying only their lateral centres or dividing the same 2 kg differently gives these comparisons.

| Case | Assumption | Moment, kg mm | Short upper centre x, mm | Tall upper centre x, mm |
| --- | --- | ---: | ---: | ---: |
| Centred | 1 kg at each drawn centre | 0 | 0 | 0 |
| Nominal | 0.8 kg left and 1.2 kg right | +65.8 | +1.400 | +0.889 |
| Reflected | Exchange the two masses | −65.8 | −1.400 | −0.889 |
| Minimum | Both nominal centres 50 mm left | −34.2 | −0.728 | −0.462 |
| Maximum | Both nominal centres 50 mm right | +165.8 | +3.527 | +2.240 |
| Cancelled | Both nominal centres 32.9 mm left | 0 | 0 | 0 |

The centred and cancelled cases have identical first moments. The cancelled case reduces both transverse diagonal entries by 0.002165 kg m². It can reuse the same static balance position but requires its own inertia for motion. The reflected case tests symmetry outside the fixed-mass electronics interval.

## Conditional bounds inside the boxes

For fixed 0.8 and 1.2 kg masses and independent lateral shifts of up to 50 mm, the following are componentwise limits in kg m². The extreme values in different columns can occur at different positions.

| Drawing | xx | yy | zz | xy | xz |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short | 2.7722 | 4.4952 to 4.5609 | 4.4768 to 4.5425 | −0.0061 to +0.0296 | −0.0037 to +0.0181 |
| Tall | 4.4264 | 7.1252 to 7.1909 | 7.1238 to 7.1896 | −0.0066 to +0.0321 | −0.0048 to +0.0233 |

The mixed x terms vary linearly with the lateral first moment. Both transverse diagonals increase as either electronics mass moves away from the combined upper centre. That centre stays between the two allowed intervals. The inward and outward corners therefore give the diagonal limits. The two side-to-side extremes give the xy and xz limits.

## What stays unresolved

Each box contributes a point mass in the revised drawing. The remaining upper mass shares the [existing 280 mm reference height](nine-lateral.md) at zero lateral offset and depth. We infer the unmodelled intrinsic diagonal by subtracting those centred point contributions from the original diagonal. This avoids adding the nine boxes twice. Keeping that residual diagonal gives `upperKgM2`. Allowing the residual to cancel the drawn yz entry instead gives `upperZeroYzKgM2`. Both residuals and all combined tensors have positive principal moments satisfying the triangle inequalities. Other intrinsic products of inertia remain possible.

Each of the 48 records includes hinge-to-centre vectors and separate local tensors about the upper and lower centres. The 881-cell lower case matches the original geometry. The 725-cell case is a separate [trim sensitivity](nine-trim-mass.md). Neither the actual installed mass distribution nor a moving spatial solution is known.

Run `python -B -m scripts.nine_upper_tensor --output tmp/upper-tensor-repeat.json` with a fresh path and `python -B -m unittest scripts.test_nine_upper_tensor`.
