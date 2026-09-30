# N10 resistor and battery-topology comparator

No new component is selected or inserted into the running sink campaign.
The provisional one-node dump model remains a sensitivity example.

The [Vishay LPS600 datasheet](https://www.vishay.com/docs/50053/lps600.pdf)
specifies 600 W with an 85 C bottom case, 155 C maximum element temperature,
0.112 K/W element-to-case resistance and 83 g nominal mass. Its accident-pulse
curves are not a repeated-duty guarantee. The cooling interface, heatsink and
mounting conditions matter. Pages 1-3 were rendered and visually checked.
The datasheet also excludes injury/life-sustaining applications without
specific written qualification; no such qualification is claimed here.

At the model's 59 V switch-on level, 2 ohms dissipates 1740.5 W while on.
One such resistor exceeds its continuous rating. Four 2-ohm devices in a
2-series/2-parallel network preserve 2 ohms and split that into 435.125 W
each. Bare resistor mass is 0.332 kg, excluding chopper, cooling and guards.
This is a possible electrical comparator, not a finished wearable heat sink.

At the separate whole-package lossless lowering bound of 859.427 W
(175.2144758 kg, 0.5 m/s), a common sink at 25 C ambient would need thermal
resistance below 0.1233 K/W even with ideal zero-resistance interfaces to
those four parts. Actual required cooling is stricter with interfaces,
temperature margin and restricted airflow. This is not the measured or
simulated dump load from the supported 120 kg mission.

The generic model shuts its dump down at **300 C**. It therefore cannot be
presented as this 155 C component. A candidate-specific thermal network,
sensor delay/threshold, heat capacity and mounted cooling must replace that
example before hardware-duty claims. Changing a label or using only average
power would not repair the mismatch. Three focused checks and source-bound
calculations are in `work/n10-dump-hardware-tests-v1` and
`work/n10-dump-hardware-screen-v1`.

The [Trampa 18S Light BMS description](https://trampaboards.com/vesc-based-bms--balance-charges-up-to-18s-p-33374.html)
describes a charge-only design with CAN-based controller power limiting.
That architecture is not equivalent to our current latched whole-battery
disconnect. It is not selected as a solution: loss of communication,
regeneration at full charge and independent mechanical holding still need
explicit paths. No bypass of protection or bought-VESC compatibility is
inferred. The full-battery campaign will first assess the existing topology.
