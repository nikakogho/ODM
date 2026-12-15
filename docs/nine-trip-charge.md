# Does the half-metre trip explain the 9 Ah assumption?

**No. Even ignoring all the charge flowing back, the largest draw was 14.18 mAh, under 0.16% of 9,000 mAh.** This single virtual trip gives no reason to treat 9 Ah as a minimum. The immediate evidence gap is how the drive and supply respond as current reverses under load.

[Four charge records](../project/nine-trip-charge.json) | [Calculation](../scripts/nine_trip_charge.py) | [Original motion](nine-region-motion.md)

## Charge and energy at both drives together

Positive current is draw. Charge and energy flowing back are shown as positive amounts to subtract. The table covers the climb, return and final hold together.

| Drawing and wearer | Step ms | Draw mAh | Back mAh | Net mAh | Net % of 9 Ah | Draw J | Back J | Net Wh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.25 | 6.475 | 0.570 | 5.905 | 0.0656 | 1,286.80 | 113.75 | 0.32585 |
| Short 60 kg | 0.50 | 6.474 | 0.570 | 5.905 | 0.0656 | 1,286.65 | 113.75 | 0.32580 |
| Tall 120 kg | 0.25 | 14.179 | 0.700 | 13.479 | 0.1498 | 2,806.84 | 139.84 | 0.74083 |
| Tall 120 kg | 0.50 | 14.179 | 0.700 | 13.479 | 0.1498 | 2,806.83 | 139.84 | 0.74083 |

Each run started near 79.90% simulated charge. All reverse flow occurred during the 12–24 second return window. That window still drew more energy than it returned. On the short drawing, current ranged from −0.67 to +3.20 A over the trip and flowed back for 4.82 seconds. On the tall drawing the range was −0.96 to +6.22 A, with 4.06 seconds of reverse flow. Peak reverse terminal power reached 37.12 W and 53.30 W respectively.

The [catalogue price comparison](nine-trim-cost.md) matched the assumed capacity. That match does not establish the [signed low-speed response](nine-package-room.md), reverse acceptance or how much energy a physical pack could store. No alternative battery was simulated. The archive leaves repeated trips, usable range, required reserve, temperature and actual minimum capacity open.

## How we checked the readings

We used both 24-second runs for each drawing, at 0.25 and 0.50 ms. These are the [881-cell planar controls](nine-region-motion.md), each carrying 28.1615 kg of equipment including 10 m of line. The [smaller 725-cell region](nine-trim-mass.md) has a different mass distribution. Neither the preliminary ascent nor a second copy of the symmetric drive is added. The recorded bus already covers both drives.

We checked the raw trip hashes against the original motion and the electrical files against the [synchronized archive](../project/nine-descent-input.json). For each of 288,000 intervals we checked terminal power against current times voltage and tracked the [model's charge update](../scripts/floor_return.py). The last update uses the final interval's current. The charge integral divided by capacity must reproduce the change in the simulated state of charge.

Terminal energy is the time integral of electrical power at the terminals. The model's internal energy draw includes resistive loss. We verified that difference against the independent sum of current squared times model resistance and interval length. We also checked cumulative internal energy at all 964 saved times and verified the separate ascent and full-trip totals. The largest discrepancies were below 0.000001 J and 0.000000001 Ah.

## Reproduce

Use the folder from the synchronized replay. The archive tests run without those raw recordings. The additional integration test runs when the files are present under `tmp/descent670`.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trip_charge --folder tmp/descent670 --output tmp/trip-charge-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_trip_charge
```
