# What if a prepared site carries unused inventory? (#621)

**All four virtual returns finished in 24 seconds.** Removing about 0.3 kg of inventory from the model increased the minimum wall force on the tall body and decreased it on the short body. Both bodies still lost floor contact twice. This comparison gives no clear evidence that moving unused stock off the wearer improves landing.

| Drawing and wearer | Step ms | Transfer wall minimum before, N | Transfer wall minimum after, N | Hold wall minimum after, N | Floor interruptions before, ms | Floor interruptions after, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.25 | 16.876 | 16.402 | 15.964 | 34.75 | 35.00 |
| Short 60 kg | 0.50 | 16.836 | 16.367 | 15.949 | 33.50 | 33.50 |
| Tall 120 kg | 0.25 | 0.698 | 0.934 | 1.901 | 54.75 | 54.50 |
| Tall 120 kg | 0.50 | 0.703 | 0.908 | 1.877 | 53.50 | 53.50 |

Every recorded solver tick from first floor contact through the final state had positive wall force. Transfer covers 22 to 23 seconds and the final hold runs from 23 to 24 seconds. The interruption totals changed by one fine time step in opposite directions. Neither change appeared on the coarser grid.

The [paired records](../project/nine-site-stock.json) include signed deployed length extrema. Both fresh runs on the short drawing used 2.701745 to 3.204607 m per side. Both tall runs used 2.515207 to 3.020759 m. Each maximum equalled the corresponding control maximum exactly. At minimum deployment the fixed mass exceeded the instantaneous deployed share by 82.47 g on the short body and 82.91 g on the tall body. The calculation leaves the location of that changing amount unresolved.

## What was assigned to the site

For each run, we took the largest recorded deployed length per side in its matched 10 m control. We doubled it for symmetry and multiplied by 0.082 kg/m. That mass stayed fixed at the original lower point throughout the new run. The remaining stock was treated as supported off the wearer. Both cases preserved 10 m of virtual inventory and the same inventory charge. The cost of preparing a site remains unknown.

| Drawing and wearer | Original gear kg | Fixed line mass kg | Removed from wearer kg | Revised gear kg |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg | 27.2315 | 0.52556 | 0.29444 | 26.9371 |
| Tall 120 kg | 27.2315 | 0.49540 | 0.32460 | 26.9069 |

The original [short control](nine-short-stock.md) and [tall control](nine-light-landing.md) have their own frame, posture and inventory records. The tall deployment extrema come from the [matching motion record](nine-stock-motion.md) with the same raw hash. We recomputed the lower mass, centre, inertia and static references for each body. Adding back the omitted stock as a point at the pre-frame lower centre reproduces the control body. Drive, power, upper assembly, virtual allowance of 5 m per side and controller remain unchanged. All four reverse checks passed. The separate outward check still slides and fails the stationary contact requirement.

This is a **mass sensitivity** for an already attached half-metre simulation. There is no exchange of mass during the trip. The model contains no site equipment dynamics, changing distribution of the deployed span, extra storage, enclosure shift or validated reserve. The off-wearer mass is the share unused even at maximum deployment. The variable remainder still matters. No result establishes real fit, usable route length or suitability for human use.

## Reproduce

Use the existing contact environment and fresh paths. Each worker owns one body and time step.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_site_stock --generate tmp/site-stock/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_site_stock --folder tmp/site-stock/repeat --output tmp/site-stock/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_site_stock
```
