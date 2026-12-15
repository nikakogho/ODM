# Does moving stored mass to the hips change the return? (#630)

**Both drawings finished the 24-second simulation at both time steps. The short drawing lost more floor support during the final hold.** Its minimum fell from 92.6% of starting force to 88.5%. In the tall model, minimum wall reaction during transfer rose from about 0.70 N to 5.64 N. Both models still lost floor contact twice after touchdown.

The original model carries 27.2315 kg of equipment. The region case adds 0.93 kg and moves the stored portion of the same 10 m of line. Equipment now weighs 28.1615 kg. Changing mass and position together means we cannot attribute either outcome to position alone.

## Return and contact

| Drawing, step | Time off floor, ms | Floor impulse in 250 ms, N s | Minimum wall force during transfer, N | Time at zero wall force during transfer, ms | Minimum wall force during hold, N | Lowest floor force during hold, % of initial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Short 60 kg, 0.25 ms | 34.75 | 2.727 | 16.876 | 0.00 | 16.381 | 92.62 |
| Region Short 60 kg, 0.25 ms | 35.25 | 2.726 | 11.361 | 0.00 | 11.355 | 88.45 |
| Original Short 60 kg, 0.50 ms | 33.50 | 2.733 | 16.836 | 0.00 | 16.362 | 92.59 |
| Region Short 60 kg, 0.50 ms | 34.00 | 2.732 | 11.361 | 0.00 | 11.358 | 88.47 |
| Original Tall 120 kg, 0.25 ms | 54.75 | 4.479 | 0.698 | 0.00 | 1.676 | 99.66 |
| Region Tall 120 kg, 0.25 ms | 54.50 | 4.469 | 5.639 | 0.00 | 6.628 | 99.67 |
| Original Tall 120 kg, 0.50 ms | 53.50 | 4.488 | 0.703 | 0.00 | 1.652 | 99.66 |
| Region Tall 120 kg, 0.50 ms | 53.00 | 4.477 | 5.641 | 0.00 | 6.602 | 99.67 |

The simulated trip starts attached and rises about half a metre. The short model first touches down at 21.388 s and the tall one at 21.3745 s with the new distribution. We counted every interruption from first contact through the end. The impulse integrates floor force over the first 250 ms, including the interruptions. Transfer runs from 22 s up to 23 s. The final hold includes 23 s through the endpoint at 24 s. Every observed wall force was positive from touchdown through that endpoint. Discrete readings cannot establish continuous physical contact.

The tall model's largest floor reaction on return was 2,941 N at 0.25 ms and 1,679 N at 0.50 ms. The integrated force during transfer was 545.3 and 546.3 N s. The peak remains sensitive to the solver step. The [record](../project/nine-region-motion.json) keeps control identifiers, floor interruptions, peak readings, phase totals and the unchanged stopping criteria.

## Storage during these four runs

| Drawing, step | Deployed per side, m | Maximum stored across both sides, m | Volume per side, L | Remaining per side, L |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg, 0.25 ms | 2.7018 to 3.2046 | 4.5964 | 0.7661 | 1.3949 |
| Short 60 kg, 0.50 ms | 2.7018 to 3.2046 | 4.5964 | 0.7661 | 1.3949 |
| Tall 120 kg, 0.25 ms | 2.5153 to 3.0208 | 4.9695 | 0.8282 | 1.3328 |
| Tall 120 kg, 0.50 ms | 2.5153 to 3.0208 | 4.9695 | 0.8282 | 1.3328 |

The largest requirement is about 0.828 L per side on the [catalogue estimate](nine-split-budget.md). The actual usable fraction of each 2.161 L region is unknown. The run does not address how much line a longer trip needs or what reserve would be required.

## What changed

The [geometry check](nine-region.md) retained 881 cells per side after excluding the grid edge and removing one face-connected layer. Both known empty-pair masses have enough nominal volume for the earlier control runs. We selected the lighter 0.93 kg comparison in advance. The [mass check](nine-region-mass.md) needed a stationary reverse target for both bodies at each step. The same check was repeated before each fresh replay. Drive and power remain on the wearer.

We used the original [short](nine-short-stock.md) and [tall](nine-stock-motion.md) 10 m inventory cases. At the control's 22-second reading the stored portions weighed about 0.295 and 0.325 kg respectively. That share and the added pair mass were distributed uniformly over the mirrored cells for the entire trial. Deployed mass stayed at its original point. Only pitch inertia enters the sagittal comparison. The lower centre and pitch inertia changed while the geometry relative to the joint stayed fixed.

The [frozen split](nine-region-scope.md) tests one mass distribution. It cannot represent the continuous movement of contents. For capacity, we used the largest observed stored length instead. It equals 10 m minus twice the minimum recorded deployment per side. We converted it to a volume estimate using 15 L per 45 m and compared the total with the 4.322 L mirrored region, dividing both sides equally.

The region is an irregular set of cells. Nominal volume alone cannot establish access, packing, clearance under load or fit of an enclosure. The [survey](nine-region-transfer.md) found surface overlaps for this region on 26 of 128 additional drawings across ten poses. The virtual results here apply only to the two specified drawings. They cannot establish adjustment across wearers or suitability for human use.

## Reproduce

Use the existing contact environment and fresh paths. Four single-threaded workers each replay one body at one time step.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_motion --generate tmp/region-motion/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_motion --folder tmp/region-motion/repeat --output tmp/region-motion/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_region_motion
```
