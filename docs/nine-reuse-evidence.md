# Can the cheaper gearbox replace a drive in the existing drawing?

**No, under the project's rectangular box model.** The [exact EGL34-G16 listing](https://www.frankhumotor.com/egl-series-planetary-gearbox-gear-ratio-16-1-backlash-15arc-min-for-nema-34-stepper-motor) gives a 90 × 90 mm frame and 132 mm body length. Even before counting a separate motor, that box cannot fit in either [120 × 120 × 56 mm drive space](../project/nine-boxes.json). Keep reuse as a separate layout question. No existing motion or clearance result transfers to it.

## What is inside the dimensions?

The [seller's drawing](https://www.frankhumotor.com/image/catalog/demo/gearbox/86mm/EGL34-Planetary-Gearbox.png) labels the body length L with a 0.5 mm tolerance. The exact listing sets L to 132 mm. A further 40 mm output projection has its own 0.5 mm tolerance. That gives **172 mm nominal overall length for the gearbox alone**. The drawing gives no mass. We found no reliable net mass for this exact part in the public sources checked on 15 December 2026. The [input record](../project/nine-reuse-inputs.json) leaves it unknown.

Rotation cannot solve this particular box comparison. A solid 90 × 90 × 132 mm rectangular envelope contains a sphere of diameter 90 mm. No rotation of that sphere fits between faces 56 mm apart. This argument concerns the reserved box. It does not establish the exact occupied volume or rule out a different layout.

The [purchase record](../project/budget.json) specifies the 8 mm round variant. [Flipsky](https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w) lists 130 mm overall for that variant, including the shaft. Frankhumotor lists a 14 mm input. The numbers give no basis for assuming a direct match. Adding the two overall lengths would also ignore possible overlap. The assembled dimensions remain unknown.

## How much weight and cost could change the ranking?

At the Flipsky listing's 1.4 kg per motor, the pair accounts for 2.80 kg. [RobStride's table](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/README.md) gives 1,420 ± 20 g per RS04. Holding all other allowances constant leaves **40 g combined** for both gearboxes and any additional interfaces to tie the nominal integrated pair. The difference spans 0 to 80 g using only the published RS04 tolerance. The motors have no measured mass here. This is a break-even calculation, with no claim that the separate parts meet it.

The seller lists $120 per gearbox. The $240 pair costs $118.34 less than the [integrated pair comparison](nine-package.md) before any difference in controls, power, interfaces, mounting, fabrication or delivery. The prior $416.29 stays in both project totals. Neither an installed saving nor a compatible package has been demonstrated. Reopen the reuse comparison when a complete alternative has credible mass, geometry and cost evidence.
