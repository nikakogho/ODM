# The 5 Ah battery estimate still leaves too much weight above the waist

**The manufacturer gives about 1.45 kg for the priced pack.** Using it in place of the 2.50 kg allowance leaves the upper segment 0.21 to 0.31 kg over its allocation with the two heavier brake estimates. The whole rig could come in just under 30 kg with a reference harness if we pool the margins. That would change the distribution used in the simulation.

## Which battery does the figure cover?

On 15 December 2026 we checked the [Bicycle Motor Works article](https://www.bicyclemotorworks.com/post/the-revolutionary-juice-box-v-the-best-kept-secret-in-the-ebike-battery-industry), updated 20 February 2025. Its key features give **3.2 lb** for the 52 V, 5 Ah Juice Box V with Molicel P50B cells. It links directly to the [same $304.99 listing](https://www.bicyclemotorworks.com/product-page/juice-box-v-52v-5ah-molicel-p50b-lithium-li-ion-ebike-battery) as the [budget](../project/joint-inputs.json). The title, description and 260 Wh figure agree on 5 Ah. Several image labels say 8 Ah. We excluded those labels.

The figure describes the product. Neither page gives a shipping weight, a weight tolerance or a measured installed mass. The listing describes a little over 3 lb. It does not confirm that the pack revision is unchanged since the article. Use 3.2 lb as a sensitivity case only. The [partial subtotal](nine-ledger.md) stays at $2,485.34 including prior spending.

## What changes at 30 kg?

For each of the [nine drawings](../project/nine-weights.json), add 2.50 kg to each brake allowance, then subtract the [pack estimate](../project/nine-pack-inputs.json) of 3.2 × 0.45359237 kg and the indicated pair. The table shows the heaviest frame. The reference harness uses 1.725 kg below the waist. The upper margin stays separate from the pooled totals.

| Brake pair | Upper allocation | Total left before harness | Total left with reference |
| --- | ---: | ---: | ---: |
| 8.46 kg | 0.214 kg over | 1.896 kg | 0.171 kg |
| 8.56 kg | 0.314 kg over | 1.796 kg | 0.071 kg |

The reference harness frees 0.385 kg from the original 2.11 kg below the waist. This explains why the total can fit while the upper segment exceeds its allocation. All nine drawings give the same conclusion. The smallest upper deficits are 0.208 and 0.308 kg.

The arithmetic uses nominal drive weights and retains the full [0.80 kg for controller and cooling](nine-power.md). Its split, replacement cooling, custom harness and other omissions remain unresolved.

**Balance result.** All 27 [static comparisons with this pack estimate](nine-load.md) reached full line support. For the short 60 kg drawing the smallest margin was 2.25 mm. The simulation retains the original harness allowance and unassigned mass. The reference harness above applies only to the budget calculation. Keep the 9 Ah motion results separate. The pack estimate establishes neither electrical response nor physical suitability.
