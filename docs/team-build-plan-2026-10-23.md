# Team-built ODM: cost and execution reset

Latest user direction, 23 October: the user and friends can supply labour,
they have a CNC machinist, and can source components or fabrication from
China. They want reasonably quick progress. A paid turnkey development
company or laboratory is not the default delivery route.

The user recalls an earlier USD 2,000 end-to-end budget. Treat this as the
design-to-cost target to investigate, not an established quotation or an
approved additional spend. The original priced breakdown has not been located.
Do not assume that it excluded labour or already-owned parts. Do not replace
it with consultancy pricing, or call a smaller bench test the complete project.

## Objective and first milestone

Preserve contact-assisted climbing for a person anywhere in 60–120 kg, with
equipment mass added separately. First demonstrate the load path and powered
retrieval on an unoccupied, preattached test arrangement. Launcher, attachment,
deployment and their integration remain later work in the overall project.
Their costs and time are unresolved, not zero. A ballast test is not evidence
that a human can safely use the device.

The 66.743 kg and 73.135 kg historical candidates are not purchased equipment
or mandatory mass allocations. Choose actual components and weigh the new
assembly. Keep prior failed dynamics and numerical gates as failed evidence.

## Make, buy, borrow

| Work | Default route | Reason / boundary |
| --- | --- | --- |
| Motors, controller, remote | Reuse the two owned Flipsky 63100 140KV motors, Dual 75100 Pro and VX1 Pro | Record exact variants, shaft dimensions, firmware and original cost before procurement |
| Reduction and shaft support | Compare stock planetary reduction against a guarded belt/chain reduction on a separately supported shaft | Use price, mass, output torque, input speed, duty and failure path; neither alternative is selected yet |
| Adapters, hubs, bearing plates, spacers | Local CNC machinist; prototype one drive module | Fast corrections to interfaces; do not make custom gears by default |
| Frame/contact structure | Stock sections and simple cut plates; adjustable fit mockup first | No billet-machined whole chassis or cosmetic enclosure programme |
| Repeated machined parts | China after the local interfaces fit | Send STEP plus drawing, material, critical tolerances and inspection dimensions; avoid shipping each fit iteration |
| Battery and protection | Select from measured voltage/current/duty needs | Borrow a compatible source for initial bench work if available; final carried battery remains in the total budget |
| Load holding and independent test restraint | Select explicitly from the loads and failure modes | VESC braking, a friction limiter or an unspecified self-locking gearbox is not an assumed substitute |
| Test space, ballast, hoist and tools | Inventory what the team can borrow locally | Do not assume access or structural capacity; missing essentials have cash and schedule consequences |
| Instrumentation | Reuse a small number of calibrated channels between narrow experiments | Does not reproduce simultaneous 18-channel load sharing or coupled transient measurement |

Prefer one workshop for assembly while the user is away; keep a shared measured
parts list, drawing revisions and test videos. Ship small components to that
workshop rather than repeatedly transporting the whole prototype. The actual
workshop location and available tooling have not been confirmed.

## Shortest useful build sequence

1. **Freeze one drive module's interfaces.** Measure owned hardware; choose
   provisional retrieval speed, drum radius/rope bend geometry, reduction and
   load-holding arrangement together. Check both ordinary shared loading and
   the declared loss-of-one-line case. Do not build two unknown mechanisms.
2. **Make a passive adjustable contact mockup in parallel.** Reuse the existing
   fixed-roller/four-strap statics as a candidate. Measure geometry and load
   sharing with ballast before committing the wearable frame. The old 18-channel
   plan remains a useful detailed reference, not the mandatory first purchase.
3. **Bench-test one powered module.** Measure retrieval force/speed, current,
   heating, stopping, holding and power-loss behaviour on a restrained load.
   A failed test changes a small module rather than a complete wearable.
4. **Duplicate the successful module and integrate with the measured mockup.**
   Reuse the single-module hardware; it is not a disposable laboratory build.
   Progress to a short, low-height, unoccupied contact-assisted traverse with
   an independent restraint and explicit loads/travel limits.
5. **Address human use and deployment with the actual evidence.** Human fit,
   strength, stopping/fault performance and the support system still need
   examination. Launcher/receiver integration gets its own priced scope.

A slower first climb is a candidate tradeoff to reduce power, stopping energy
and development difficulty, not an accepted change to the ultimate performance.
No particular speed or reduction has been approved by this document.

## Cash accounting before another total is quoted

Use two totals: **remaining cash** and **end-to-end cash including money already
spent**. Record unpaid team hours separately. Include consumables, tax, shipping,
tools that cannot be borrowed and at least one replacement/iteration allowance.

| Budget line | Present evidence | Next information needed |
| --- | --- | --- |
| Owned motors/control/remote | Purchased inventory confirmed in parts.md | Original paid total and exact variants |
| Reduction, shafts, bearings, drums | No selected compatible basket | Comparable landed component prices and machinist material/time availability |
| Holding/stopping hardware | Function required; no selected low-cost assembly | Exact duty, interfaces, credible ratings and price |
| Battery/protection/wiring | Not bought in the recorded inventory | Pack/source choice and landed price |
| Frame, contact, harness, rope and terminations | Candidate geometry only | Drawing/material quantities and selected components |
| Measurements | Phidgets FRC4165_0 listed at USD 50 per bare 200 kg load cell on 23 October | Interface, mounts, calibration, range/overload selection, shipping and tax |
| Borrowed equipment/site | User confirms a CNC machinist; other resources unknown | Actual availability and replacement cash cost where absent |
| Launcher/attachment/integration | Deferred from first milestone, still part of overall goal | Architecture and priced parts |

The USD 50 sensor is an illustration of inexpensive instrumentation, not a
personnel-lifting rating or a complete measurement-system price. Source:
[Phidgets](https://www.phidgets.com/?prodid=1321).

**No new total is supported yet.** USD 2,000 remains the whole-project target;
the remaining allowance is 2,000 minus the actual already-spent amount. If the
minimum credible basket exceeds that allowance, report the specific items and
tradeoffs. Do not silently increase the budget, omit later stages or prescribe
a consultancy contract. Supplier requests should be for named components or
drawings, quantity and delivery destination, not “develop ODM gear for us”.

## Schedule and next concrete deliverable

Planning allowance, not a completion guarantee: aim for roughly 2–4 calendar
weeks to an unoccupied powered prototype once a person in the workshop owns
assembly, compatible parts are available, and the first module needs no major
redesign. A few evenings per week, unavailable holding hardware, or overseas
rework can stretch that substantially. This is not an estimate for a complete
human demonstrator or full launcher-to-climb mission.

JLCPCB currently advertises CNC build time from three days; that is not
delivery time. JLCCNC's ordering rules make final price/time subject to review,
add factory transfer and shipping, and pause production for unresolved drawing
questions. Thus local fit iteration first, overseas duplicate parts second.
Sources: [JLCPCB](https://jlcpcb.com/),
[JLCCNC ordering rules](https://jlccnc.com/help/article/cnc-machining-ordering-guidelines).

Next computer deliverable: one component/interface comparison and a priced
cash ledger against USD 2,000, identifying what exact hardware measurements
are needed to finish selection. Avoid another broad simulation programme or
an expanding series of planning documents. No supplier contact, order, physical
trial or human-use approval has occurred through this plan.
