# Bounded electromagnetic output-brake comparison

Question: could removing the pneumatic holding system reduce equipment mass
and integration complexity? This is an N02/N15 feedback screen, not a new
integration branch. Decision: **the three checked KEB N-family candidates do
not solve the mass problem; no replacement selected**. This is not a claim
that every electromagnetic brake is unsuitable.

This extends the [earlier Kendrion/Ogura/Miki comparison](n10-electric-brake-comparator.md)
with different primary-source candidates and exact current-inventory feedback;
it does not replace that decision or restart the architecture search.

The [manufacturer catalogue](https://www.kebamerica.com/wp-content/uploads/2020/03/Magnet-Technology-ct_mt_00000005mag_en-1.pdf)
provides torque, rotor inertia and separate flange mass. Its sizing section
uses K >= 2 and requires thermal/dynamic checks beyond static torque. That
factor is used for this comparator only. The
[2025 manual](https://www.kebamerica.com/wp-content/uploads/2021/06/COMBISTOP-Type-38-Instruction-Manual.pdf)
lists different N-model masses; the newer values are retained explicitly.
The H holding variants must not silently inherit an N-model mass or duty.

For both drives, remove the old discs, four calipers, air hardware and initial
gas once, then add two N brakes and catalogue counter-friction flanges. Keep
the disconnects, limiters and existing incomplete structural allowances.

| N size | Rated torque | Bare mass each (manual) | Revised equipment subtotal | Vertical static load torque | K=2 static screen |
|---|---:|---:|---:|---:|---|
| 07 | 100 Nm | 10.5 kg | 75.42 kg | 87.23 Nm | Fail |
| 08 | 150 Nm | 16.8 kg | 89.22 kg | 93.39 Nm | Fail |
| 09 | 250 Nm | 26.5 kg | 110.62 kg | 102.94 Nm | Pass only this coordinate |

All assume a separate 120 kg person and 45.5 mm drum radius. They are incomplete
subtotals, not ready packages. Updated weight feeds back into torque. Even
omitting the catalogue flanges, all three bare alternatives are heavier.
Size 07 reduces concurrent rotating kinetic energy relative to the old disc;
that benefit does not cure its torque screen. No price advantage is established.

The manual's release-time definition is the **start of torque decrease**, not
proof of full release. Its switching values depend on the electrical circuit;
a generic timer cannot replace clearance/state confirmation. Environmental,
dynamic friction-work, mounting and current-suppression constraints remain.

Putting a small brake upstream of the gearbox is not a like-for-like fix:
when the current disconnect opens, that brake loses the independent drum
holding path. Changing that topology requires an explicit new load-transfer
and fault analysis, not just multiplying torque by the reduction ratio.

Primary PDFs, hashes and visually inspected page numbers are retained in
`work/n10-electromagnetic-brake-sources-v1`. Script:
`work/n10_electromagnetic_brake_screen.py`. Twelve angle/size coordinates and
two focused ownership/inertia tests are recorded in
`work/n10-electromagnetic-brake-screen-v1` and
`work/n10-electromagnetic-brake-tests-v1` (0.187 s, unchanged sources).
No purchase, supplier contact or active-plant change occurred.
