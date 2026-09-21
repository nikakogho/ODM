# R31 brake mass and actuation audit

## Published evidence, not a selected assembly

The [Mayr K.891.V18.EN catalogue](https://www.mayr.com/produkte/dokumentationen/bremsen/roba-stop-m/k_891_v18_en_14_04_2021.pdf),
downloaded 21 September 2026, was visually checked on printed pages 4 and 15.
Local receipt: `work/r31-brake-catalogue-v1/catalogue.pdf`, SHA256
`2f934f21bd5b68949da2fddd9197dec55d028c432cc36a3c2014ca44aaeeb81f`.

| Configuration | Nominal torque | Catalogue mass | Coil power |
| --- | ---: | ---: | ---: |
| Size 150, standard | 150 N m | 19.2 kg | 98 W |
| Size 100, holding | 180 N m | 13.6 kg | 88 W |

For size 150 at nominal standard torque, DC-side switching lists response
delay `t11 = 40 ms`, connection time `t1 = 80 ms`, and separation `t2 = 264 ms`.
These are **mean values**, for nominal air gap/torque and a warm brake, not
guaranteed worst-case limits. Connection time includes response delay.
The stated 100% duty concerns the magnetic coil, not continuous friction work.
Exact configuration, wear, temperature and switching circuit still matter.

## Consequences for our model

The existing zero-delay 50 ms linear brake ramp is an assumed actuator, not
a reproduction of this brake. A 40 ms delay followed by a 40 ms linear ramp
would be a **catalogue-inspired sensitivity case**, not the measured torque
waveform. Do not add 80 ms after the delay: that double-counts it. Do not
promote either mean time into a certified upper bound.

The earlier market screen's two PLF120 gearboxes and two limiters total
22.56 kg. Adding two size-150 brakes gives **60.96 kg before motors, battery,
drums, structure or controls**. Even the two size-100 holding brakes give
49.76 kg. These pairings cannot fit the current 40 kg equipment scenario.
This rejects these combinations under that mass allowance, not the whole
project or every possible brake architecture. The 40 kg allowance itself is
an assumption and increasing it also increases the required load torque.

No mass or coil load has been silently inserted into an existing trajectory.
Those runs retain their original declared 40 kg plant. No configuration is
approved for purchase, and no vendor has been contacted.

## Next simulation work

1. Expose delay, rise time and duration explicitly in the finite-receiver
   application runner, retaining its unchanged default for reproducibility.
2. Validate timing conversion and pre-delay/ramp/plateau boundaries; test
   invalid and nonfinite inputs and refuse a run ending before full application.
3. Continue the actual saved 1.5 s moving state with the delayed envelope at
   both tolerances. Preserve current, heat, events and original energy reference.
4. Audit the resulting trace using its declared profile, not a hard-coded
   ten-row/50 ms assumption. Compare against the original branch honestly.
5. Separately screen lighter direct-drum brake architectures including disc,
   caliper, spring mechanism, release actuator and mount mass. Do not substitute
   a motor-side brake for the required independent drum load path.

Items 1-4 now have a [delayed transfer/refinement receipt](r06-delayed-receiver-brake.md).
Item 5 has an initial [lighter caliper screen](r31-light-caliper-screen.md),
including manufacturer pad-wear derating. R06 and R31 remain open; thermal,
mass, release-system, cyclic-use and fault qualification are separate work.
