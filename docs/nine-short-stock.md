# Does the 10 m case transfer to the short 60 kg model? (#608)

**Both trips completed 24 seconds.** The lighter model retained positive wall force at every solver tick from first floor contact through the end. Floor contact still broke twice, and the lowest support in the final second fell from about 97% to 93% of the starting value. The 50 m comparison already completed on this body.

| Inventory m | Step ms | Time off floor after landing, ms | First 50 ms floor impulse, N s | Lowest wall force in final second, N | Lowest floor force in final second as % of initial |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 0.25 | 34.00 | 1.612 | 21.22 | 97.20 |
| 50 | 0.50 | 33.00 | 1.614 | 21.19 | 97.15 |
| 10 | 0.25 | 34.75 | 1.575 | 16.38 | 92.62 |
| 10 | 0.50 | 33.50 | 1.577 | 16.36 | 92.59 |

The two 10 m simulations rose 506.59 mm and touched down at 21.388 s. The front sole edge carried the first 250 ms of floor reaction, including two interruptions. Integrated floor force in that window was 2.727 and 2.733 N s. The peaks were 876 and 450 N. Peak force remains sensitive to the time step.

At 22 s both readings selected one rear-edge resting target. During transfer from 22 to 23 s the lowest wall forces were 16.88 and 16.84 N. The rear sole edge carried all floor reaction during the final second. The final readings were about 100.01% of the initial floor force, masking the earlier dip within that second.

## What changed

The [tall 120 kg comparison](nine-light-landing.md) finished on both grids with minimum post-touch wall force near 0.70 N. Here the wearer is 60 kg on the short drawing with its original 155 mm rear plane. Equipment weighs 27.2315 kg in the lighter virtual case and 30.5115 kg in the original. We removed 3.28 kg at the original lower centre before frame transfer. The lower centre and diagonal inertia changed while the joint-relative geometry, upper equipment, drive and power model stayed fixed. The [independent mass calculation](nine-stock-moments.md) agrees at both time steps.

The flat standing heel margin is 4.03 mm. The static outward check at 99.5% line support slides and fails the stationary contact test despite a unique pitch reading. The reverse check stays stationary and passes. Its mass-specific reference feeds the original controller. Both simulations start attached and track a half-metre ascent. The [inventory comparison](nine-inventory-scope.md) does not establish a usable route, standing reserve, fit or physical suitability. No offset, enclosure or relocated inventory enters this comparison.

The [record](../project/nine-short-stock.json) retains the original revised layout at 50 m, both lighter returns, floor windows, wall intervals and endpoints. The archived 50 m replay summaries were reconstructed from their unchanged raw files. They have only ten wall readings at 100 ms intervals during transfer, with minima 23.82 and 23.79 N. The exact duration of any wall interruption there remains unknown. Their last-second minimum wall forces were tracked at every step. The fresh 10 m cases also retain the [high-rate checks](nine-range-landing.md) from first floor contact onward.

## Reproduce

Use the existing contact environment and the original revised 50 m files in `tmp/row-motion`. Choose fresh paths. The generator launches two workers after the reverse static check passes.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_short_stock --generate tmp/short-stock/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_short_stock --folder tmp/short-stock/repeat --output tmp/short-stock/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_short_stock
```
