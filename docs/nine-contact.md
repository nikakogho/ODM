# Can the return react to the first touch?

**Keep contact feedback for the next virtual comparison.** At 60 kg the feet lost contact for at most 2.25 ms after landing, down from 33–34 ms. At 120 kg the total fell from about 59 ms to about 38 ms. All eight returns finished at 24 seconds. None kept uninterrupted contact.

[Eight virtual returns](../project/nine-contact.json) | [Comparison code](../scripts/nine_contact.py) | [Previous landing problem](nine-row-motion.md)

| Wearer kg | Step ms | Approach | Time off floor after landing in ms | First 50 ms impulse in N s | First 250 ms impulse in N s | Lowest support in last second | First 50 ms peak in N |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 60 | 0.25 | Original | 34.0 | 1.612 | 2.812 | 97.20% | 1019 |
| 60 | 0.25 | Feedback | 2.25 | 1.373 | 2.342 | 96.02% | 1019 |
| 60 | 0.50 | Original | 33.0 | 1.614 | 2.819 | 97.15% | 497 |
| 60 | 0.50 | Feedback | 1.0 | 1.376 | 2.350 | 95.98% | 497 |
| 120 | 0.25 | Original | 59.0 | 2.402 | 4.397 | 99.68% | 1585 |
| 120 | 0.25 | Feedback | 38.25 | 2.081 | 3.873 | 99.68% | 1585 |
| 120 | 0.50 | Original | 58.5 | 2.392 | 4.395 | 99.68% | 727 |
| 120 | 0.50 | Feedback | 38.0 | 2.070 | 3.878 | 99.68% | 727 |

Support compares foot force with the same model's tensioned stance. The total off-floor time excludes the climb itself.

The first interruption lasted just as long with feedback in each pair. The second disappeared at 60 kg. At 120 kg the second lasted 32.5 ms instead of 53 to 53.25 ms. Both force integrals fell in all four comparisons. At 60 kg the lowest support in the last second fell from about 97.2% to 96.0%. Feedback left the initial peaks unchanged and those peaks still vary widely with the time step.

All four feedback runs stayed within their respective recorded pitch ranges. The earlier frame space estimates still apply to these rigid drawings. Next, check whether the timing benefit survives a delayed or missed signal. A simulation can read floor force directly, while an available measurement on the proposed system remains unproven.

## What changed

We repeated the [revised pack comparison](nine-row-motion.md) on the short model at two wearer weights, with 30.51 kg of equipment in both cases. The [simulation](../scripts/nine_contact_cases.py) retained each model's own return length and its position estimate at 22 seconds. Contact feedback changed only the timing of the approach after the first positive floor force. This isolates a single change while leaving the need to estimate a suitable return length open.

After first contact, a smooth change in the simulation clock reached half the normal rate at 25 ms, falling 12.5 ms behind by 50 ms. The rate then peaked at 1.1 times normal and caught up by 300 ms. We applied the clock derivative to the entire rate request. Halving the clock rate at one instant does not halve the actual descent speed.

The first changed command reached the simulated controller 2.5 ms after touchdown at 60 kg and 4.25 to 4.5 ms after touchdown at 120 kg. Both first interruptions had already begun within 1 ms. A response at the next controller sample could still affect their duration or the longer second interruption. It could not prevent their onset.

## What we checked

The four fresh controls reproduced the archived raw recordings byte for byte. Every paired run had the same ascent, the same body parameters and the same relative pitch and landing forces through the first changed controller sample. The two numerical time steps test sensitivity to integration. They do not represent additional wearers.

We summed the simulated foot force from touchdown for 50 ms and again for 250 ms. A smaller first impulse could hide a later increase. The longer interval also includes the force supporting the feet, so its total depends on how much support they regained. Neither integral describes injury risk. We measured off-floor time by adding the durations of all later interruptions, including any outside those windows.

The earlier rigid frame bounds apply only while the new pitch range stays within each matched control's range. The model still uses the earlier simulated drive and supply. Different body shapes, physical fit, sensor delay, hardware behaviour and real landing loads remain unverified.

## Reproduce

Use the contact study environment, a fresh folder and a new report path. The local solver records both the motion and the contact observations. The summary checks those records against the published controls.

```shell
python -B -m scripts.nine_contact_cases --folder tmp/contact-repeat
python -B -m scripts.nine_contact --folder tmp/contact-repeat --output tmp/contact-repeat.json
python -B -m unittest scripts.test_nine_contact
```
