# Stage 4B — Feasible Traction Architecture

## Decision

Stage 4A was a useful failure detector, but its passing 30:1 candidate is not
the architecture to carry forward. It put the human load on a storage drum, so
the required torque rose with every layer of line. At the full drum its worst
case was already 142 N m and 83.8 A using synthetic limits.

Stage 4B replaces that arrangement with a **constant-radius traction winch**:

```text
engineered latched anchor
        |
    working line
        |
front harness redirect / measured pickup geometry
        |
constant-radius traction capstan == clutch == gearbox == motor
        |
low-tension tail
        |
freewheel + level-wind storage spool
```

The storage spool can become fuller or emptier without changing the loaded
radius. It stores line; it does not lift the person. The capstan shaft has its
own bearings, so the gearbox output shaft transmits torque rather than the full
line side-load.

This is the same broad physical principle used by real powered rope ascenders.
It does not make this custom device equivalent to a certified ascender.

## Buildable screening candidate

The replaceable scenario now includes a 120 kg person plus a deliberately
larger 40 kg system allowance. The larger allowance is important: two motors,
two industrial gearboxes, line storage, launchers, batteries, guards, frame,
harness, brakes and connectors are unlikely to fit inside the earlier 15 kg
guess.

| Item | Stage 4B screen |
| --- | ---: |
| Moving mass | 160 kg |
| Effective capstan radius | 30 mm |
| Gear ratio / efficiency | 16:1 / 92% |
| Gearbox continuous torque screen | 102 N m |
| Battery | 16S2P Molicel P45B cell basis |
| Working line screen | Marlow D12 Max 99, 5 mm, 34.3 kN minimum break |
| Stored line | 25 m per side |
| Working-line storage spool capacity | 38.5 m per side |
| Spring-applied brake screen | 9.8 N m at gearbox input shaft |
| Load-disconnecting torque limiter | 6.5 N m at gearbox input shaft |

In the worst declared active case—one line, 1 m/s2 upward acceleration, 1.5
load multiplier—the model requires about 2.594 kN line force, 77.81 N m at the
capstan, 5.29 N m motor torque, and 74.9 A motor current. The capstan radius is
constant, so there is no hidden full-spool case above this result.

The corrected 14S2P battery screen has 28 cells, 9 Ah nominal capacity, 58.8 V
maximum open-circuit voltage, and about 1.96 kg of cell mass. The earlier 16S
candidate exceeded the motor manufacturer's published 14S upper range and has
been rejected. BMS, fusing, contactors,
precharge, conductors, insulation, cooling and enclosure are not included in
that cell-only mass.

## Launch-to-retraction sequence

1. **Launch:** the capstan-to-gearbox clutch is open. The projectile pulls line
   from the low-tension spool without accelerating the planetary gearbox or
   motor.
2. **Capture unproven:** wall contact does not enable lifting.
3. **Verify and proof:** a positive latch state and an independent load check
   are required while the user remains otherwise supported.
4. **Slack pickup:** the clutch engages; closed-loop tension control takes up
   slack slowly.
5. **Traction/retraction:** the capstan carries load at constant radius. The
   storage spool receives only a controlled low-tension tail.
6. **Hold/fault:** loss of electrical power applies a spring brake. A separate
   backup rope/fall-arrester path protects against working-line, gearbox,
   clutch, shaft or brake failure.

The launcher may directly deploy the 5 mm working line: 25 m is only about
0.39 kg before the hook and fittings. Track A1 must still prove launch energy,
range, recoil, payout drag and fouling. If that fails, the architecture changes
to a light messenger line and a mechanically transferred main line; the winch
load path need not change.

## Attachment boundary

A universal “hook into any wall” is not a feasible engineering requirement.
Wall finishes, masonry, insulation, framing and hidden damage do not offer one
predictable capture or strength model.

The feasible baseline is therefore a **known engineered receiver**: for
example, a rated structural rail, bar or purpose-made socket whose geometry and
support structure are known. The launched hook must close positively around or
inside it, expose an independently sensed latch state, and pass a proof-load
sequence before powered lift. Penetrating, explosive and generic adhesive
anchors are not the baseline.

## Why the result is still gated

All active-drive development checks pass and all 60 project tests pass. Human
suspension remains explicitly rejected by the machine result. The following
are still unvalidated:

- exact gearbox order code, adapter, input-speed duty and torque map;
- capstan/line friction, wear, heat, bending fatigue and wet/dirty sensitivity;
- exact terminations, guards, clutch, brake and torque limiter;
- anchor receiver, hook latch, sensors and proof test;
- independent backup anchor, EN 1891A rope, EN 353-2 fall arrester, energy
  absorber and rescue procedure;
- exact harness, fit, routing and body pickup coordinates;
- battery pack protection, thermal behavior and regeneration;
- launcher dynamics and exclusion zone.

The next accepted simulation step is the detailed 1D traction model: capstan
slip, low-tension storage dynamics, clutch engagement, slack-to-taut events,
brake transitions and measured/swept friction. Track A1 proceeds in parallel
with launcher and payout dynamics. They first couple at I1 after attachment
state is modeled.

## Primary data anchors

- [SKYLOTEC ActSafe ACX power ascender](https://www.skylotec.com/int_en/power-ascenders): real constant-radius rope-traction equipment rated up to 220 kg; the manufacturer requires a compatible rope system and training.
- [SKYLOTEC ACX setup guide](https://www.skylotec.com/media/content/images/PDF/ACX_setup%20guide.pdf): requires primary and secondary rope systems and explicitly prohibits use without a backup.
- [Neugart PLE planetary gearbox data](https://www.neugart.com/en-us/gearboxes/economy-gearboxes/ple): real 12/15/16 ratios, 92–98% family efficiency, and published speed/torque envelopes; exact configuration remains open.
- [Molicel P45B data sheet](https://www.molicel.com/cn/wp-content/uploads/INR21700P45B_1.4_Product-Data-Sheet-of-INR-21700-P45B-80109.pdf): 4.5 Ah, 4.2 V maximum, 45 A continuous cell rating, 15 mΩ DC resistance, 70 g.
- [Marlow D12 Max 99 5 mm](https://www.shopusa.marlowropes.com/en-us/excel-d12-max-99-5mm-black-100mr-tv4004): 5 mm Dyneema SK99 line with 3500 kg minimum break; this is not treated as personnel-lifting approval.
- [HSE work-at-height guidance](https://www.hse.gov.uk/work-at-height/introduction.htm): requires planning, competent people, suitable equipment and consideration of emergency rescue.
- [OSHA anchorage interpretation](https://www.osha.gov/laws-regs/standardinterpretations/2011-02-08): supplies the conservative 22.2 kN-per-worker structural reference used by this screen; it is not a determination of which law governs the project.
