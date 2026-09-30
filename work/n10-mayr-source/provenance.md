# Primary-source brake comparator

Downloaded 30 September 2026 from the manufacturer's product-page catalogue
link: https://www.mayr.com/produkte/dokumentationen/bremsen/roba-stop-m/k_891_v18_en_14_04_2021.pdf

File: `K_891_V18_EN.pdf`, 24 pages, catalogue version K.891.V18.EN.
SHA256: `2f934f21bd5b68949da2fddd9197dec55d028c432cc36a3c2014ca44aaeeb81f`.
Printed pages 4, 8 and 15 rendered and visually inspected. Read installation
and torque-variant notes on pages 6-7. Not a supplier quotation or current
configured drawing; the live product page may include newer sizes.

Relevant metal-rotor data:

| Size | Standard / holding torque Nm | Mass kg | Rotor + maximum-bore hub inertia kg m2 | Coil W |
|---|---:|---:|---:|---:|
| 100 | 100 / 180 | 13.6 | 0.001654 | 88 |
| 150 | 150 / 280 | 19.2 | 0.003168 | 98 |

Holding and dynamic duty are different variants. Switching-time values are
warm-brake means, not worst-case guarantees or first-order time constants.

Decision: do not model this as a cheap/light drop-in pneumatic replacement.
Two size-100 units alone weigh 27.2 kg; four present calipers total 9.96 kg,
but their discs, plumbing and air inventory must also be counted in a complete
comparison. A smaller upstream brake would leave the output disconnect as a
single load-path dependency. No architecture change or market-wide rejection.
