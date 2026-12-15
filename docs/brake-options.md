# Can lower listed prices also save weight?

**Neither new example does both.** At the displayed price, the Basic pair saves $344.71 against the [earlier 12N example](harness-room.md). It adds 2.40 kg using manufacturer masses. The gear would already exceed the simulated upper allocation by 1.37 kg before a harness. Even moving mass between segments leaves only 0.74 kg overall for a full-body harness and every omission.

[Compare on the desk](http://127.0.0.1:8765/#budget) · [Inputs](../project/brake-options-inputs.json) · [All rope prices](../project/brake-options.json)

## Same scope, regular rope

| Operating example | Pair USD | New costs USD | With past spending USD | Left to $3,000 | Partial gear kg | Above waist kg left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BFK458-12N | 872.77 | 2,069.05 | 2,485.34 | 514.66 | 26.86 | 1.03 |
| BFK457-12 Basic | 528.06 | 1,724.34 | 2,140.63 | 859.37 | 29.26 | −1.37 |
| BFK457-12 Compact | 598.07 | 1,794.35 | 2,210.64 | 789.36 | 31.26 | −3.37 |

The [common base](../project/harness-room.json) includes $1,196.28 of listed items plus $416.29 paid even if no owned part is reused. The preferred $2,000 leaves $387.43 for the pair and everything missing. Even sale rope leaves the Basic example $85.64 over. Prices use the same [14 December exchange rate](../project/joint-inputs.json) of 1.0754 USD per euro, rounded once per pair.

The [30 kg scenario](line-inventory.md) allows 22.99 kg above and 7.01 kg below the waist. Here the base charges 14.95934 kg above and 4.90 kg below, including 50 m of line. Both brakes count above. That leaves 8.03066 kg above before brakes, and 2.11 kg below throughout. For scale, one [TECHNIC reference](technic-budget.md) weighs 1.725 kg. The custom harness mass is unknown. The simulated split is an assumption about equipment, independent of the wearer's mass.

## Evidence checked 15 December 2026

- The [operating version](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk457-12-1) lists 32 Nm. The [46 Nm version](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk457-12) is identified as a holding brake. [Kendrion BA 14.0164, Table 1, page 16](https://www.kendrion.com/en/productfinder/group/product?cHash=5a82aba9a1d3642ab5850f344ae7763b&tx_avsite_directdownload%5Baction%5D=directDownload&tx_avsite_directdownload%5Bcontroller%5D=Download&tx_avsite_directdownload%5Bdownloadfile%5D=1163&type=1646138079#page=16) gives 4.7 kg Basic and 5.7 kg Compact at size 12, with the 32 Nm row rated at 100 rpm. This matches the rating point of the [earlier operating example](stop-room.md). It does not establish comparable thermal duty, wear or stopping performance.
- KABEA showed [Basic](https://www.becker-antriebstechnik.org/bfk457-12-basic-spring-applied-brake.html) at EUR 245.52 and [Compact](https://www.becker-antriebstechnik.org/bfk457-12-compact-spring-applied-brake.html) at EUR 278.07 each. Both displayed zero stock, multiple torque choices, shipping extra and 1 kg per item. Basic's description says size 10 despite the size 12 title and code. The prices precede configuration. Neither establishes an available matched quote. We used the manufacturer's version-specific weights and kept the seller conflict visible. The [older 12N weight conflict](harness-room.md) also remains open.
- The [Precima FDB ranges, page 2](https://www.precima.de/system/files/2025-10/fdb-english.pdf#page=2) span 8–30 Nm for size 13 and 17–60 Nm for size 15. The chart alone did not yield a matched price and mass. No claim about the whole market follows from this shortlist.

**Next decision.** Compare the split used in motion studies with the distribution implied by the actual item ledger, including a worn full-body reference. Keep the power allowance distinct from the listed battery mass. Check whether reducing or redistributing mass changes which cases deserve another simulation.

Only a virtual comparison. No hardware selected. Installed weight, custom fit, mounting, controls, cooling, protection, recovery, independent review, delivery, taxes and complete cost remain open. No human use is authorised.

## Reproduce

```sh
python -B -m scripts.brake_options --output tmp/check-brake-options.json
python -B -m unittest scripts.test_brake_options
```
